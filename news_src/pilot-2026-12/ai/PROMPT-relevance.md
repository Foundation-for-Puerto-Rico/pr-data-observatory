# Theme pass, municipal news pilot (generation version 2026-12-22.1)

Added on 2026-12-22 after a colleague's review of the first preview: a festival's dedication and a lawsuit over a building were shown, and neither is something the Observatory maps or measures. This pass keeps only the stories that tie to an Observatory theme. It replaces the collector's own topic tags, which are word rules and were often wrong.

The decisions are in `relevance.json`, one per story that passed the place review. Claude made them in one Claude Code session, from the headline alone, with the rules below. No person has checked them. Edit `relevance.json` by hand to change one, then run `python municipal_news.py`.

---

For each headline, list the Observatory themes it ties to, or none.

| Theme | The headline is about |
|---|---|
| `utilities` | Water, sewer, power or gas service: outages, repairs, rationing, a utility's debt or plan |
| `mobility` | Roads, closures and reopenings, bridges, ferries, flights, transit |
| `infrastructure` | Public works and public buildings: a station, a library, a coliseum, a school building, a reconstruction project |
| `environment` | Beaches, coasts, wildlife, protected land, air quality, cleanups, pollution, debris |
| `hazards` | Earthquakes, heat, storms, floods, spills, climate adaptation |
| `economy` | Investment, jobs, pay, a plant or store opening with an amount or a count, farming, programs for businesses |
| `visitor_economy` | Hotels, visitor counts and spending, air service for visitors, a tourist site's management |
| `housing` | Homes built, delivered or repaired; property titles; housing for older adults |
| `health` | Health facilities and services |
| `education` | Schools: buildings, services, aid to students |
| `public_money` | Audits, municipal debt, public funds assigned or questioned, contracts |

Give no theme, and so leave the story out, when the headline is about:

- a festival, a celebration, a concert, a holiday activity, a dedication or a tribute (unless the headline itself reports a visitor count or spending);
- a person: a visit, an award, a wedding, a pageant, a statement about a candidacy;
- a court case or a lawsuit between parties, an immigration case, a police or fire incident at a private home or vehicle;
- an election, party politics or a dispute between politicians, unless it is about public money;
- a giveaway, a vaccination fair for pets, a lottery prize, a human-interest story;
- a small business opening with no amount or count.

When in doubt, leave it out. A story may have more than one theme. Use only the headline; do not open the link.
