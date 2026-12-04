// Server function "admin": the four administrator actions that need the privileged key (docs/accounts.md).
//   invite            send an invitation email
//   revoke_sessions   sign a person out everywhere
//   delete_user       delete a person's account, maps and files
//   reset_second_step remove a person's authenticator app so they can set it up again (owners only)
//
// Every action is first authorized by the database AS THE CALLER (admin_begin_invite / admin_authorize): an active account, the
// administrator or owner role read from the database, a second step in this session, a recent second step for the destructive
// ones, and the rules on who may manage whom. This function adds no rule of its own and trusts nothing the browser says about roles.
// Every outcome, also a failure, is written to the activity log.
import { audit, caller, carryOutDeletion, fromDb, Refusal, serve, service } from "../_shared/common.ts";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const SITE = (Deno.env.get("OBS_SITE_URL") ?? "").replace(/\/$/, "");
const ACTIONS: Record<string, string> = { revoke_sessions: "user.sessions_revoked", delete_user: "user.deleted", reset_second_step: "user.second_step_reset" };

function reasonOf(body: Record<string, unknown>): string {
  const r = typeof body.reason === "string" ? body.reason.trim().slice(0, 500) : "";
  if (r.length < 3) throw new Refusal("reason_required", 422);
  return r;
}

serve(async (req, body) => {
  const me = await caller(req);
  const action = String(body.action ?? "");

  if (action === "invite") {
    const { data, error } = await me.as.rpc("admin_begin_invite", { p_email: String(body.email ?? "") });
    if (error) throw fromDb(error);
    const svc = service(), inv = data as { id: string; email: string };
    const lang = body.language === "es" ? "es" : "en";
    const { error: bad } = await svc.auth.admin.inviteUserByEmail(inv.email, { data: { language: lang }, ...(SITE ? { redirectTo: SITE + "/my-maps.html" } : {}) });
    await svc.rpc("service_invitation_result", { p_id: inv.id, p_sent: !bad });
    await audit(svc, me.id, "user.invited", "invitation", inv.id, inv.email, bad ? "failed" : "ok", null, bad ? { error: bad.message.slice(0, 200) } : {});
    if (bad) throw new Refusal(/rate limit/i.test(bad.message) ? "email_rate_limit" : "invite_failed", /rate limit/i.test(bad.message) ? 429 : 502);
    return { status: "sent", email: inv.email };
  }

  const name = ACTIONS[action];
  if (!name) throw new Refusal("unknown_action", 422);
  const target = String(body.user ?? "");
  if (!UUID.test(target)) throw new Refusal("bad_value", 422);
  const reason = reasonOf(body);
  const { data: okd, error } = await me.as.rpc("admin_authorize", { p_action: name, p_target: target });
  if (error) {
    // the refusal is recorded too, by the privileged client, since the caller may write nothing to the log
    await audit(service(), me.id, name, "user", target, null, "denied", reason, { error: error.message });
    throw fromDb(error);
  }
  const svc = service(), label = (okd as { target_label: string | null }).target_label;

  if (action === "revoke_sessions") {
    // Supabase has no "sign out this user id" call. Removing the person's sessions through the database function ends every refresh,
    // and a token already issued stops working within its lifetime (an hour at most). A suspension is checked on every request and is immediate.
    const { error: bad } = await svc.rpc("service_end_sessions", { p_user: target });
    await audit(svc, me.id, name, "user", target, label, bad ? "failed" : "ok", reason, bad ? { error: bad.message.slice(0, 200) } : {});
    if (bad) throw new Refusal("unexpected", 500);
    return { status: "done" };
  }

  if (action === "reset_second_step") {
    const { data: f, error: e1 } = await svc.auth.admin.mfa.listFactors({ userId: target });
    let bad = e1?.message ?? null, n = 0;
    for (const factor of f?.factors ?? []) {
      const { error: e2 } = await svc.auth.admin.mfa.deleteFactor({ id: factor.id, userId: target });
      if (e2) bad = e2.message; else n++;
    }
    await audit(svc, me.id, name, "user", target, label, bad ? "failed" : "ok", reason, { factors_removed: n, ...(bad ? { error: bad.slice(0, 200) } : {}) });
    if (bad) throw new Refusal("unexpected", 500);
    return { status: "done", removed: n };
  }

  // delete_user
  const { error: e3 } = await svc.rpc("service_mark_deleting", { p_user: target, p_by: me.id });
  if (e3) { await audit(svc, me.id, name, "user", target, label, "failed", reason, { error: e3.message }); throw fromDb(e3); }
  const status = await carryOutDeletion(svc, target);
  await audit(svc, me.id, name, "user", target, label, status === "done" ? "ok" : "failed", reason, { status });
  return { status: status === "done" ? "done" : "pending" };
});
