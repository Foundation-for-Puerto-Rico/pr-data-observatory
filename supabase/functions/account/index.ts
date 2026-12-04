// Server function "account" (docs/accounts.md).
//   delete   finish the deletion a signed-in person asked for. The request itself is made in the database
//            (request_account_deletion), as that person and with their second step when they are an administrator; this function
//            deletes nothing unless that request is on record for the caller.
//   cleanup  housekeeping, run on a schedule with the secret OBS_CRON_SECRET and never by a browser: finish deletions that
//            failed part-way, remove stored files whose records are gone, and empty trash older than the retention setting.
import { audit, caller, carryOutDeletion, drainCleanup, Refusal, serve, service } from "../_shared/common.ts";

const CRON = Deno.env.get("OBS_CRON_SECRET") ?? "";
/** Compares two secrets without stopping at the first different character. */
function same(a: string, b: string): boolean {
  if (!a || a.length !== b.length) return false;
  let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

serve(async (req, body) => {
  const action = String(body.action ?? "");

  if (action === "cleanup") {
    if (!same(CRON, req.headers.get("x-obs-cron") ?? "")) throw new Refusal("not_allowed", 403);
    const svc = service();
    const { data: waiting } = await svc.rpc("service_pending_deletions");
    let finished = 0;
    for (const d of (waiting ?? []) as { user_id: string }[]) if ((await carryOutDeletion(svc, d.user_id)) === "done") finished++;
    const files = await drainCleanup(svc);
    const { data: purged } = await svc.rpc("service_purge_trash");
    const files2 = await drainCleanup(svc);
    await audit(svc, null, "system.cleanup", "system", null, null, "ok", null, { deletions_finished: finished, files_removed: files + files2, maps_purged: purged ?? 0 });
    return { deletions_finished: finished, files_removed: files + files2, maps_purged: purged ?? 0 };
  }

  if (action === "delete") {
    const me = await caller(req);
    const svc = service();
    const { data: state } = await svc.rpc("service_deletion_state", { p_user: me.id });
    if (!state) throw new Refusal("not_allowed", 403);   // no request on record: the database step was skipped or refused
    const status = await carryOutDeletion(svc, me.id);
    await audit(svc, null, "account.deleted", "user", me.id, null, status === "done" ? "ok" : "failed", "requested by the account holder", { status });
    return { status: status === "done" ? "done" : "pending" };
  }

  throw new Refusal("unknown_action", 422);
});
