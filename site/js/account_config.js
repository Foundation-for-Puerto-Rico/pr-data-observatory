/* PR Data Observatory: where the optional account service is (docs/accounts.md).

   Both values are public by design: they are sent to every browser. "key" is the service's publishable key, which can do only what the
   database's row rules allow a visitor or the signed-in person to do. The privileged key is never written here or anywhere in site/.

   With both values empty, as now, the site has no Sign in button and works exactly as it did before accounts existed.
   On a developer's computer, put local values in js/account_config.local.js (not committed): it is read only on localhost. */
window.OBS_ACCOUNT = {
  url: '',            // for example https://<project>.supabase.co
  key: '',            // the publishable key of that project
  otpLength: 6,       // the length of the sign-in code (supabase/config.toml: auth.email.otp_length)
  resendSeconds: 60,  // the wait before a new code can be asked for (auth.email.max_frequency)
};
