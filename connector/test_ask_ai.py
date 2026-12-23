"""Checks the model step (ask_ai.py) without a network, a key or a table.   python connector/test_ask_ai.py"""

import json
import logging
import os
import sys
import types
import unittest
from unittest import mock

import ask_ai

ON = {"ASK_AI_ENABLED": "1", "ANTHROPIC_FOUNDRY_RESOURCE": "example", "ANTHROPIC_FOUNDRY_API_KEY": "not-a-key", "ASK_AI_COUNTER_URL": "https://example.invalid/t"}
CLAUDE = {"ASK_AI_ENABLED": "1", "ANTHROPIC_API_KEY": "not-a-key", "ASK_AI_COUNTER_URL": "https://example.invalid/t"}
PICK = {"layers": ["lySlide"], "datasets": ["poverty_pct"], "place": None, "order": "highest", "missing": None, "options": ["unemployment_rate_pct"]}


def ask(q="where is poverty highest?", visitor="a"):
    return ask_ai.handle(json.dumps({"q": q}), visitor)


class Table:
    """Azure Table storage with one row, and a rival that counts first `rivals` times."""

    def __init__(self, count=None, rivals=0):
        self.count, self.rivals, self.etag = count, rivals, 1

    def get_entity(self, partition, row):
        from azure.core.exceptions import ResourceNotFoundError
        if self.count is None:
            raise ResourceNotFoundError()
        e = type("Entity", (dict,), {})(PartitionKey=partition, RowKey=row, count=self.count)
        e.metadata = {"etag": self.etag}
        return e

    def create_entity(self, e):
        self.count = e["count"]

    def update_entity(self, e, mode, etag, match_condition):
        from azure.core.exceptions import HttpResponseError
        if self.rivals:
            self.rivals, self.count, self.etag = self.rivals - 1, self.count + 1, self.etag + 1
        if etag != self.etag:
            err = HttpResponseError("changed")
            err.status_code = 412
            raise err
        self.count, self.etag = e["count"], self.etag + 1


class AskAi(unittest.TestCase):
    def setUp(self):
        ask_ai._recent.clear()
        ask_ai._today.update(day=None, n={})
        ask_ai._client = None

    def test_off_unless_every_setting_is_present(self):
        with mock.patch.object(ask_ai, "ask_model") as model:
            for settings in (ON, CLAUDE):
                for missing in settings:
                    with mock.patch.dict(os.environ, {k: v for k, v in settings.items() if k != missing}, clear=True):
                        self.assertEqual(ask(), (503, {"error": "off"}), missing)
            model.assert_not_called()

    @mock.patch.dict(os.environ, ON)
    def test_bad_questions_never_reach_the_model(self):
        with mock.patch.object(ask_ai, "ask_model") as model, mock.patch.object(ask_ai, "take_one") as count:
            for raw in ("", "[]", "{}", '{"q": 3}', '{"q": "  "}', json.dumps({"q": "x" * 401})):
                self.assertEqual(ask_ai.handle(raw)[0], 400, raw[:20])
            model.assert_not_called()
            count.assert_not_called()

    @mock.patch.dict(os.environ, ON)
    def test_an_answer(self):
        with mock.patch.object(ask_ai, "ask_model", return_value=PICK), mock.patch.object(ask_ai, "take_one", return_value=True):
            self.assertEqual(ask(), (200, {**PICK, "missing": False}))

    def test_only_known_ids_and_no_text_of_the_model(self):
        got = ask_ai.clean({"layers": ["lyMuni", "lySlide", "<img>"], "datasets": ["poverty_pct", "made_up", "poverty_pct"], "place": 7, "order": "best",
                            "missing": "call this number", "options": ["lySlide", "made_up", "lyFlood", "poverty_pct", "median_hh_income", "lyMuni", "lyFlood", "population", "gini"]})
        self.assertEqual(got, {"layers": ["lySlide"], "datasets": ["poverty_pct"], "place": None, "order": None, "missing": True,
                               "options": ["lyFlood", "median_hh_income", "population"]})   # never what is already shown, three at most
        self.assertEqual(ask_ai.clean({"layers": ["lyMuni"]})["layers"], ["lyMuni"])

    @mock.patch.dict(os.environ, ON)
    def test_limits(self):
        with mock.patch.object(ask_ai, "ask_model", return_value=PICK) as model:
            with mock.patch.object(ask_ai, "take_one", return_value=False):
                self.assertEqual(ask(), (429, {"error": "cap"}))
            model.assert_not_called()
            with mock.patch.object(ask_ai, "take_one", return_value=True):
                codes = [ask(visitor="b")[0] for _ in range(ask_ai.PER_MINUTE + 1)]
                self.assertEqual(codes, [200] * ask_ai.PER_MINUTE + [429])
                self.assertEqual(ask(visitor="c")[0], 200)
        self.assertFalse(ask_ai.too_fast("b", now=1e12))   # a minute later

    @mock.patch.dict(os.environ, ON)
    def test_one_visitor_cannot_use_up_the_day(self):
        with mock.patch.object(ask_ai, "ask_model", return_value=PICK), mock.patch.object(ask_ai, "take_one", return_value=True) as count, mock.patch.object(ask_ai, "too_fast", return_value=False):
            codes = [ask(visitor="b")[0] for _ in range(ask_ai.VISITOR_CAP)]
            self.assertEqual(set(codes), {200})
            self.assertEqual(ask(visitor="b"), (429, {"error": "visitor"}))
            self.assertEqual(count.call_count, ask_ai.VISITOR_CAP)
            self.assertEqual(ask(visitor="c")[0], 200)
            with mock.patch.object(ask_ai, "today", return_value="2999-01-01"):
                self.assertEqual(ask(visitor="b")[0], 200)
                self.assertEqual(list(ask_ai._today["n"]), ["b"])   # yesterday's visitors are forgotten

    def test_a_visitor_is_a_code_that_ignores_the_port(self):
        one = ask_ai.visitor_of("203.0.113.7:50123")
        self.assertEqual(one, ask_ai.visitor_of("203.0.113.7:61000, 10.0.0.1"))
        self.assertEqual(one, ask_ai.visitor_of("203.0.113.7"))
        self.assertNotEqual(one, ask_ai.visitor_of("203.0.113.8:50123"))
        self.assertEqual(ask_ai.visitor_of("[2001:db8::1]:443"), ask_ai.visitor_of("2001:db8::1"))
        self.assertNotIn("203.0.113", one)   # the code is hex from a random salt: "203" alone can turn up by chance (about 1 run in 50)

    @mock.patch.dict(os.environ, ON)
    def test_a_count_that_cannot_be_kept_stops_the_question(self):
        with mock.patch.object(ask_ai, "ask_model") as model, mock.patch.object(ask_ai, "take_one", side_effect=OSError), self.assertLogs(level="WARNING"):
            self.assertEqual(ask()[0], 502)
        model.assert_not_called()

    def test_the_daily_count(self):
        t = Table()
        self.assertEqual([ask_ai.take_one(2, t) for _ in range(3)], [True, True, False])
        self.assertFalse(ask_ai.take_one(0, Table()))
        t = Table(count=1, rivals=2)
        self.assertTrue(ask_ai.take_one(10, t))
        self.assertEqual(t.count, 4)
        self.assertFalse(ask_ai.take_one(10, Table(count=1, rivals=99)))

    @mock.patch.dict(os.environ, ON)
    def test_a_failure_logs_its_kind_and_never_the_question(self):
        with mock.patch.object(ask_ai, "take_one", return_value=True), mock.patch.object(ask_ai, "ask_model", side_effect=ValueError("my secret question")):
            with self.assertLogs(level=logging.DEBUG) as log:
                self.assertEqual(ask("my secret question"), (502, {"error": "model"}))
        self.assertNotIn("secret", " ".join(log.output))

    @mock.patch.dict(os.environ, ON)
    def test_the_request_to_the_model(self):
        block, sent = types.SimpleNamespace(type="text", text=json.dumps(PICK)), {}
        reply = types.SimpleNamespace(stop_reason="end_turn", content=[types.SimpleNamespace(type="thinking"), block])
        client = types.SimpleNamespace(messages=types.SimpleNamespace(create=lambda **k: sent.update(k) or reply))
        with mock.patch("anthropic.AnthropicFoundry", return_value=client) as make:
            self.assertEqual(ask_ai.ask_model("a question"), PICK)
            self.assertEqual(make.call_args.kwargs["resource"], "example")
            self.assertEqual(sent["messages"], [{"role": "user", "content": "a question"}])
            self.assertIn("poverty_pct | ", sent["system"][0]["text"])
            self.assertEqual(sent["system"][0]["cache_control"], {"type": "ephemeral"})
            self.assertNotIn("inference_geo", sent)
            for stop in ("refusal", "max_tokens"):
                reply.stop_reason = stop
                self.assertRaises(ValueError, ask_ai.ask_model, "a question")

    @mock.patch.dict(os.environ, CLAUDE, clear=True)
    def test_with_a_key_of_the_claude_api(self):
        reply = types.SimpleNamespace(stop_reason="end_turn", content=[types.SimpleNamespace(type="text", text=json.dumps(PICK))])
        with mock.patch("anthropic.Anthropic") as make:
            make.return_value.messages.create.return_value = reply
            self.assertEqual(ask_ai.ask_model("a question"), PICK)
            sent = make.return_value.messages.create.call_args.kwargs
        self.assertEqual((make.call_args.kwargs["max_retries"], sent["model"], sent["inference_geo"]), (0, "claude-haiku-5-5", "us"))

    def test_the_function_takes_json_only(self):
        sys.path.insert(0, str(ask_ai.HERE))
        try:
            import azure.functions as func
        except ImportError:
            self.skipTest("azure-functions is not installed")
        import importlib
        main = importlib.import_module("ask").main
        send = lambda kind: main(func.HttpRequest("POST", "/api/ask", headers={"Content-Type": kind}, body=b'{"q": "x"}'))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(send("text/plain").status_code, 415)
            r = send("application/json")
        self.assertEqual((r.status_code, r.headers["Cache-Control"]), (503, "no-store"))


if __name__ == "__main__":
    unittest.main()
