# Review of candidate investment announcements

Input: one record of the news project's investment ledger: its headline, outlet, date, and what keyword rules read from the headline (amount, jobs, municipio). No article is opened.

Decide, from the headline alone:

1. **keep**: true when the headline reports one investment, expansion, construction, opening or public works project in Puerto Rico, with or without an amount. false, with a reason, when it is:
   - `aggregate`: a total over many unrelated projects, or a statistic (an agency's yearly results, jobs created in the economy, a study of economic impact);
   - `not_an_investment`: a donation, a marketing campaign, a job fair, a yearly service budget, an estimate of money that is needed, a project reported as stalled;
   - `not_puerto_rico`: the money goes somewhere else (a Puerto Rico company investing abroad, the town of Puerto Rico in Gran Canaria).
2. **same_as**: the id of another record when both headlines name the same company or project and the same amount. Two different amounts for one company stay two records: the review cannot tell which is right.
3. **kind**: `public_funds` when the headline says a government, a municipio, a public corporation or a federal agency pays. Otherwise the ledger's value stays.
4. **outside**: true when the amount in the headline covers places outside Puerto Rico and the ledger did not flag it.

Never write an amount, a company or a job count that the headline does not state. Crime, deaths and injuries of private individuals stay out, as in the rest of the pilot.
