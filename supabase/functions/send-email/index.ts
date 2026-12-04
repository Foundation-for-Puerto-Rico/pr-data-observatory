// Server function "send-email": the sign-in service's Send Email hook (docs/accounts.md).
//
// The sign-in service makes the one-time code and decides who gets it. Instead of sending the email itself, it hands the code and the
// recipient to this function, which writes the message in the person's language and sends it from FPR's automated sender through
// Microsoft Graph. This function makes no code, checks no code and decides nothing about who may sign in.
//
// Who may call it: only the sign-in service. Every request carries a signature made with a secret that the service and this function
// share (SEND_EMAIL_HOOK_SECRET, the Standard Webhooks scheme); a request without a valid one is refused before anything is read.
//
// Settings (Supabase secrets; never in the repository or the site):
//   SEND_EMAIL_HOOK_SECRET  made in the dashboard, Authentication > Hooks; looks like v1,whsec_…
//   FPR_MAILER_TENANT       the Microsoft 365 tenant id
//   FPR_MAILER_CLIENT       the id of the app registration that may send as the sender
//   FPR_MAILER_SECRET       that app's client secret
//   OBS_MAIL_SENDER         the mailbox the messages come from, e.g. no-reply@foundationpr.org
//   OBS_MAIL_ALLOW          optional, for a development project: the only recipients allowed, comma separated; an entry that starts
//                           with @ allows a whole domain. Mail to anyone else is refused, so a test cannot write to a stranger.
import { Webhook } from "npm:standardwebhooks@1.0.0";

const env = (k: string) => Deno.env.get(k) ?? "";
const ALLOW = env("OBS_MAIL_ALLOW").split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));
const answer = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
const refuse = (status: number, message: string) => answer(status, { error: { http_code: status, message } });

interface Hook {
  user: { email?: string; new_email?: string; user_metadata?: Record<string, unknown> };
  email_data: { token?: string; token_hash?: string; token_new?: string; token_hash_new?: string; redirect_to?: string; email_action_type?: string; site_url?: string };
}
interface Mail { to: string; subject: string; html: string; text: string }

const WRAP = "font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.5;color:#1b2430;max-width:520px;margin:0 auto;padding:24px";
const CODE = "font-size:30px;letter-spacing:6px;font-weight:bold;margin:20px 0;font-family:Consolas,Menlo,monospace";
const BTN = "display:inline-block;background:#1f6f9c;color:#ffffff;text-decoration:none;font-weight:bold;padding:12px 20px;border-radius:8px";
const FOOT = "color:#5b6673;font-size:13px";
const T = {
  en: {
    code_subject: "PR Data Observatory: your sign-in code", code_h: "Your sign-in code",
    code_1: "Type this code on the PR Data Observatory page where you asked for it:", code_2: "It works once and stops working after one hour.",
    code_3: "If you did not ask for it, ignore this email. Nobody can sign in without the code.",
    inv_subject: "Invitation to the PR Data Observatory", inv_h: "You are invited to the PR Data Observatory",
    inv_1: "Foundation for Puerto Rico invited you to create an account. An account is optional: it keeps your maps private and lets you open them on another device.",
    inv_b: "Accept the invitation", inv_2: "The link works once. After that you sign in with a code sent to this address; there is no password.", inv_3: "If you were not expecting this, ignore this email.",
    chg_subject: "PR Data Observatory: confirm your new email address", chg_h: "Confirm the change of email address",
    chg_1: (a: string, b: string) => `Someone asked to change the address of a PR Data Observatory account from ${a} to ${b}.`, chg_b: "Confirm the change",
    chg_2: "The change takes effect when the links sent to both addresses have been opened. If you did not ask for it, ignore this email and nothing changes.",
    foot: "PR Data Observatory · Foundation for Puerto Rico. We never ask for this code by phone, chat or email.", link: "If the button does not work, copy this address into your browser:",
  },
  es: {
    code_subject: "PR Data Observatory: su código para iniciar sesión", code_h: "Su código para iniciar sesión",
    code_1: "Escriba este código en la página del PR Data Observatory donde lo pidió:", code_2: "Sirve una sola vez y deja de funcionar después de una hora.",
    code_3: "Si usted no lo pidió, ignore este correo. Nadie puede iniciar sesión sin el código.",
    inv_subject: "Invitación al PR Data Observatory", inv_h: "Tiene una invitación al PR Data Observatory",
    inv_1: "Foundation for Puerto Rico le invitó a crear una cuenta. La cuenta es opcional: mantiene sus mapas privados y permite abrirlos en otro dispositivo.",
    inv_b: "Aceptar la invitación", inv_2: "El enlace sirve una sola vez. Después iniciará sesión con un código enviado a esta dirección; no hay contraseña.", inv_3: "Si no esperaba este mensaje, ignore este correo.",
    chg_subject: "PR Data Observatory: confirme su nueva dirección de correo", chg_h: "Confirme el cambio de dirección de correo",
    chg_1: (a: string, b: string) => `Alguien pidió cambiar la dirección de una cuenta del PR Data Observatory de ${a} a ${b}.`, chg_b: "Confirmar el cambio",
    chg_2: "El cambio se aplica cuando se abran los enlaces enviados a las dos direcciones. Si usted no lo pidió, ignore este correo y nada cambia.",
    foot: "PR Data Observatory · Foundation for Puerto Rico. Nunca pedimos este código por teléfono, chat ni correo.", link: "Si el botón no funciona, copie esta dirección en su navegador:",
  },
};
const page = (lang: string, inner: string, foot: string) => `<div lang="${lang}" style="${WRAP}">${inner}<p style="${FOOT}">${esc(foot)}</p></div>`;

/** The address that confirms a link-type email at the sign-in service, which then returns the person to the site. */
function confirmUrl(hash: string, type: string, redirect: string): string {
  const u = new URL(env("SUPABASE_URL") + "/auth/v1/verify");
  u.searchParams.set("token", hash); u.searchParams.set("type", type); if (redirect) u.searchParams.set("redirect_to", redirect);
  return u.toString();
}

/** The messages one request asks for: one, or two when an address change is confirmed from both addresses. */
export function compose(h: Hook): Mail[] {
  const lang = h.user.user_metadata?.language === "es" ? "es" : "en", t = T[lang], d = h.email_data, to = (h.user.email ?? "").trim();
  const kind = d.email_action_type ?? "";
  const linkMail = (addr: string, subject: string, head: string, lines: string[], button: string, url: string): Mail => ({
    to: addr, subject,
    html: page(lang, `<h1 style="font-size:20px">${esc(head)}</h1><p>${esc(lines[0])}</p><p><a href="${esc(url)}" style="${BTN}">${esc(button)}</a></p>${lines.slice(1).map((l) => `<p>${esc(l)}</p>`).join("")}<p style="${FOOT}">${esc(t.link)}<br>${esc(url)}</p>`, t.foot),
    text: [head, "", lines[0], "", url, "", ...lines.slice(1), "", t.foot].join("\n"),
  });
  if (kind === "invite") return [linkMail(to, t.inv_subject, t.inv_h, [t.inv_1, t.inv_2, t.inv_3], t.inv_b, confirmUrl(d.token_hash ?? "", "invite", d.redirect_to ?? ""))];
  if (kind === "email_change") {
    const next = (h.user.new_email ?? "").trim(), lines = [t.chg_1(to, next), t.chg_2], out: Mail[] = [];
    // The service names these two the other way round from what one expects: token_hash_new belongs to the CURRENT address, and
    // token_hash to the NEW one. When only one is present, the change is confirmed from the new address alone.
    if (d.token_hash_new) out.push(linkMail(to, t.chg_subject, t.chg_h, lines, t.chg_b, confirmUrl(d.token_hash_new, "email_change", d.redirect_to ?? "")));
    if (d.token_hash && next) out.push(linkMail(next, t.chg_subject, t.chg_h, lines, t.chg_b, confirmUrl(d.token_hash, "email_change", d.redirect_to ?? "")));
    return out;
  }
  // signup, magiclink, email, reauthentication, recovery: the person types a code. A first sign-in and a later one get the same message.
  const code = d.token ?? "";
  if (!/^\d{6,10}$/.test(code)) return [];
  return [{
    to, subject: t.code_subject,
    html: page(lang, `<h1 style="font-size:20px">${esc(t.code_h)}</h1><p>${esc(t.code_1)}</p><p style="${CODE}">${esc(code)}</p><p>${esc(t.code_2)}</p><p>${esc(t.code_3)}</p>`, t.foot),
    text: [t.code_h, "", t.code_1, "", code, "", t.code_2, t.code_3, "", t.foot].join("\n"),
  }];
}

function allowed(addr: string): boolean {
  if (!ALLOW.length) return true;
  const a = addr.toLowerCase();
  return ALLOW.some((x) => (x.startsWith("@") ? a.endsWith(x) : a === x));
}

let cached: { token: string; until: number } | null = null;
async function graphToken(): Promise<string> {
  if (cached && cached.until > Date.now() + 60_000) return cached.token;
  const r = await fetch(`https://login.microsoftonline.com/${env("FPR_MAILER_TENANT")}/oauth2/v2.0/token`, {
    method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ client_id: env("FPR_MAILER_CLIENT"), client_secret: env("FPR_MAILER_SECRET"), scope: "https://graph.microsoft.com/.default", grant_type: "client_credentials" }),
  });
  if (!r.ok) throw new Error("mail service sign-in failed: " + r.status);
  const j = await r.json();
  cached = { token: j.access_token, until: Date.now() + (Number(j.expires_in) || 3000) * 1000 };
  return cached.token;
}
async function send(m: Mail): Promise<void> {
  const r = await fetch(`https://graph.microsoft.com/v1.0/users/${encodeURIComponent(env("OBS_MAIL_SENDER"))}/sendMail`, {
    method: "POST", headers: { Authorization: "Bearer " + (await graphToken()), "Content-Type": "application/json" },
    body: JSON.stringify({ message: { subject: m.subject, body: { contentType: "HTML", content: m.html }, toRecipients: [{ emailAddress: { address: m.to } }] }, saveToSentItems: false }),
  });
  if (!r.ok) throw new Error("mail service refused the message: " + r.status);
}

if (import.meta.main) {
  Deno.serve(async (req) => {
    if (req.method !== "POST") return refuse(405, "not_allowed");
    const secret = env("SEND_EMAIL_HOOK_SECRET").replace(/^v1,whsec_/, "");
    if (!secret || !env("FPR_MAILER_SECRET") || !env("OBS_MAIL_SENDER")) return refuse(500, "email_not_configured");
    const raw = await req.text();
    let h: Hook;
    try { h = new Webhook(secret).verify(raw, Object.fromEntries(req.headers)) as Hook; } catch { return refuse(401, "not_allowed"); }
    try {
      const mails = compose(h);
      if (!mails.length) return refuse(422, "email_not_sent");
      const blocked = mails.filter((m) => !allowed(m.to));
      if (blocked.length) return refuse(403, "email_recipient_not_allowed");   // a development project writes only to the addresses it was given
      for (const m of mails) await send(m);
      return answer(200, {});
    } catch (e) {
      console.error(e instanceof Error ? e.message : e);   // never the code, the address or a secret
      return refuse(502, "email_not_sent");
    }
  });
}
