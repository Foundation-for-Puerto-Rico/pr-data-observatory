"""Serves the model step of "Ask the observatory" at /api/ask (docs/ask-ai.md). Off unless its settings are present."""

import json

import azure.functions as func

import ask_ai


def main(req: func.HttpRequest) -> func.HttpResponse:
    # A JSON body makes a browser on another site ask first (CORS preflight), which this function never grants.
    if not (req.headers.get("Content-Type") or "").startswith("application/json"):
        status, body = 415, {"error": "type"}
    else:
        visitor = (req.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
        status, body = ask_ai.handle(req.get_body(), visitor)
    return func.HttpResponse(json.dumps(body, ensure_ascii=False), status_code=status, mimetype="application/json",
                             headers={"Cache-Control": "no-store"})
