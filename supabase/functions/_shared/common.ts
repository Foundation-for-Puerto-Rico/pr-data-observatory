// Shared by the server functions "admin" and "account" (docs/accounts.md).
//
// The rule both follow: the privileged key (service role) lives only here, on the server, and is never used on the word of the browser.
// Each request is first checked as the person who sent it, with their own sign-in token, by a database function that applies the same
// rules as everything else (role, second step, account status). Only when that check passes does the function use the privileged key.
import { createClient, type SupabaseClient } from "npm:@supabase/supabase-js@2";

const URL_ = Deno.env.get("SUPABASE_URL")!;
const ANON = Deno.env.get("SUPABASE_ANON_KEY")!;
const SERVICE = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
export const BUCKET = "map-files";

/** The addresses of the site that may call these functions: OBS_SITE_ORIGINS, comma separated. With none set, only a local preview. */
const ORIGINS = (Deno.env.get("OBS_SITE_ORIGINS") ?? "").split(",").map((s) => s.trim().replace(/\/$/, "")).filter(Boolean);
const LOCAL = /^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/;
export function allowedOrigin(req: Request): string | null {
  const o = req.headers.get("origin");
  if (!o) return null;
  return ORIGINS.includes(o) || (ORIGINS.length === 0 && LOCAL.test(o)) ? o : null;
}
export function cors(req: Request): Record<string, string> {
  const o = allowedOrigin(req);
  return {
    ...(o ? { "Access-Control-Allow-Origin": o, "Vary": "Origin" } : {}),
    "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Cache-Control": "no-store",
  };
}
export const json = (req: Request, status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors(req), "Content-Type": "application/json" } });

/** An error the browser can show: a short key (site/js/account.js turns it into words) and the status to answer with. */
export class Refusal extends Error {
  constructor(public key: string, public status = 400, public hint?: string) { super(key); }
}
/** Turns a database error raised with errcode PTxyz into a Refusal with status xyz; anything else is an unexpected failure. */
export function fromDb(e: { code?: string; message?: string; hint?: string } | null): Refusal {
  const m = /^PT(\d{3})$/.exec(e?.code ?? "");
  return m ? new Refusal(e!.message ?? "not_allowed", Number(m[1]), e!.hint ?? undefined) : new Refusal("unexpected", 500);
}

export interface Caller { id: string; email: string; token: string; as: SupabaseClient }
/** Who is calling, proved by their sign-in token, and a database client that acts as them (so every rule applies to them). */
export async function caller(req: Request): Promise<Caller> {
  const token = (req.headers.get("authorization") ?? "").replace(/^Bearer\s+/i, "");
  if (!token) throw new Refusal("not_signed_in", 401);
  const as = createClient(URL_, ANON, { global: { headers: { Authorization: `Bearer ${token}` } }, auth: { persistSession: false, autoRefreshToken: false } });
  const { data, error } = await as.auth.getUser(token);
  if (error || !data.user) throw new Refusal("not_signed_in", 401);
  return { id: data.user.id, email: data.user.email ?? "", token, as };
}
/** The privileged client. Call it only after the caller's own check has passed. */
export const service = (): SupabaseClient => createClient(URL_, SERVICE, { auth: { persistSession: false, autoRefreshToken: false } });

export async function audit(svc: SupabaseClient, actor: string | null, action: string, targetType: string, targetId: string | null, label: string | null, outcome: "ok" | "denied" | "failed", reason: string | null, detail: Record<string, unknown> = {}) {
  const { error } = await svc.rpc("service_audit", { p_actor: actor, p_action: action, p_target_type: targetType, p_target_id: targetId, p_target_label: label, p_outcome: outcome, p_reason: reason, p_detail: detail });
  if (error) console.error("audit failed", action, error.message);
}

/** Removes stored files in batches. Returns the first error, or null. */
async function removeFiles(svc: SupabaseClient, paths: string[]): Promise<string | null> {
  for (let i = 0; i < paths.length; i += 100) {
    const { error } = await svc.storage.from(BUCKET).remove(paths.slice(i, i + 100));
    if (error) return error.message;
  }
  return null;
}

/**
 * Carries out one account deletion that the database has already recorded (account_deletions): files first, then the sign-in record,
 * whose removal takes the profile, maps and file records with it. Each step is recorded, so a failure can be finished later by
 * the "account" function's clean-up run. Never call it for an account with no recorded request.
 */
export async function carryOutDeletion(svc: SupabaseClient, user: string): Promise<"done" | "failed"> {
  const { data: state } = await svc.rpc("service_deletion_state", { p_user: user });
  if (!state || state === "done") return state === "done" ? "done" : "failed";
  if (state !== "files_removed") {
    const { data: paths, error } = await svc.rpc("service_user_file_paths", { p_user: user });
    const bad = error ? error.message : await removeFiles(svc, (paths ?? []) as string[]);
    if (bad) { await svc.rpc("service_deletion_step", { p_user: user, p_status: "failed", p_error: "files: " + bad }); return "failed"; }
    await svc.rpc("service_deletion_step", { p_user: user, p_status: "files_removed" });
  }
  const { error } = await svc.auth.admin.deleteUser(user, false);
  if (error && !/not found/i.test(error.message)) {
    await svc.rpc("service_deletion_step", { p_user: user, p_status: "failed", p_error: "sign-in record: " + error.message });
    return "failed";
  }
  await svc.rpc("service_deletion_step", { p_user: user, p_status: "done" });
  await drainCleanup(svc);
  return "done";
}

/** Removes the stored files whose records are gone (a map deleted for good, an account deleted). */
export async function drainCleanup(svc: SupabaseClient): Promise<number> {
  const { data } = await svc.rpc("service_cleanup_queue", { p_limit: 500 });
  const paths = (data ?? []) as string[];
  if (!paths.length) return 0;
  const bad = await removeFiles(svc, paths);
  await svc.rpc("service_cleanup_done", { p_paths: paths, p_error: bad });
  return bad ? 0 : paths.length;
}

/** Wraps a handler: answers the browser's permission question, refuses other sites, and turns failures into a plain answer. */
export function serve(handler: (req: Request, body: Record<string, unknown>) => Promise<unknown>) {
  Deno.serve(async (req) => {
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(req) });
    if (req.method !== "POST") return json(req, 405, { error: "not_allowed", status: 405 });
    if (req.headers.get("origin") && !allowedOrigin(req)) return json(req, 403, { error: "not_allowed", status: 403 });
    try {
      let body: Record<string, unknown> = {};
      try { body = await req.json(); } catch { /* an empty body is an empty request */ }
      return json(req, 200, await handler(req, body ?? {}));
    } catch (e) {
      if (e instanceof Refusal) return json(req, e.status, { error: e.key, status: e.status, hint: e.hint });
      console.error(e);
      return json(req, 500, { error: "unexpected", status: 500 });
    }
  });
}
