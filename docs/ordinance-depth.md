# Ordinance depth and change tracking

Direction 3 of the [plan](plans/03-ordinance-depth-and-change-tracking.md). The ordinance table answers "what does
this jurisdiction's data center rule say". This layer adds where coverage is measured, which edition a rule
comes from, how moratoria start and end, and what happens when a pinned source changes.

## Coverage denominator

[`data/ordinance/targets.csv`](../data/ordinance/targets.csv) is frozen with a cutoff date (2026-11-29) by
[`ordinance_targets.py --freeze`](../scripts/pipeline/ordinance_targets.py); the build never rewrites it.

- Per layer (county, incorporated place, governing township), the smallest set of jurisdictions holding 80
  percent of that layer's PNNL facility markers, plus every locality in the
  [local follow-up queue](../output/priority_local_backlog.csv): 272 targets.
- Statistical places are excluded because they do not legislate. Their markers are still in the county layer.
- A new denominator needs a new cutoff and a reviewed diff; `--freeze` refuses to overwrite.

[`output/ordinance/target_coverage.csv`](../output/ordinance/target_coverage.csv) gives every target one status:

| Status | Meaning |
|---|---|
| `pathway_table` | At least one published data-center rule with coded zoning pathways |
| `partial` | Published data-center rules, but no coded pathway |
| `no_dc_provision_found` | The code was read and has no provision naming data centers. Not a finding that data centers are allowed or banned |
| `no_zoning_authority` | The government has no general zoning power (most Texas counties) |
| `blocked` | The code publisher refused retrieval |
| `pending_only` | Only drafts or hearings were found |
| `not_reviewed` | No recorded review |

Coverage is always stated as "N of M target jurisdictions" ([summary](../output/ordinance/summary.json)), never as
a row count. Only rules labeled data-center specific or high-energy facility count; a general stormwater or
building rule does not make a jurisdiction covered.

## Data-center specificity

[`scope_audit.py`](../scripts/pipeline/scope_audit.py) checks every published row labeled data-center specific
against its archived source. It looks for the defining term (data center, data processing or storage facility,
server farm, hyperscale and similar) in the quote, then within 1,500 characters of any occurrence of the quote,
then on the cited page of a scanned document. A specific label whose archived instrument never names the use
fails the build. A general row that quotes a data-center term is reported for review. Results:
[`output/scope_audit.json`](../output/scope_audit.json).

Some codes regulate data centers under a defined term (the DC Zoning Regulations' "Electronic Equipment
Facility" includes Data Center). `DEFINED_TERMS` in the audit maps such a term to its published definition rule;
a row that quotes the term passes only if that definition rule's own quote names data centers.

Short quotes such as a table heading can occur many times in a code. `repeated_quotes` lists them: for those
rows the locator, not the quote alone, identifies the passage.

## Pathways

[`data/pathways.csv`](../data/pathways.csv) has a `trigger` column: the size, load or area threshold that sends
an application down that path. Fifteen rows were backfilled from the same rule's reviewed trigger or threshold
fields; the rest are blank (not recorded). The path vocabulary is checked, and adds `silent`: the full use table
and legend were read and the district does not list the use. `silent` is never inferred from a search miss.

The [pathway drift check](../scripts/pipeline/check_pathway_links.py) still fails on any unreviewed change. A
reviewed change is accepted with `--accept RULE_ID ... --reason "..."`, which writes
[`data/pathway_review_log.json`](../data/pathway_review_log.json). An empty trigger is not fingerprinted, so
adding the column did not reopen rows that have none.

## Editions

[`output/ordinance/editions.csv`](../output/ordinance/editions.csv) has, for every rule: `adopted`, `effective`,
`expires`, `ordinance_no` and `supersedes`, each with a `_basis` column. A value comes from the reviewed research
row, the moratorium register (expiry), the locator (ordinance number only, labeled "parsed from locator"), or the
edition register [`data/ordinance/editions.json`](../data/ordinance/editions.json). Anything else is the literal
`unknown`; no blank is exported. Research rows themselves are not edited, so their review pins stay valid.

## Moratorium register

[`data/ordinance/moratoria.json`](../data/ordinance/moratoria.json) holds one measure per moratorium and one
action per adoption, extension, amendment, expiry, repeal or replacement. Each action carries a 25-word-or-less
quote that must match the archived text of its source; an action whose quote does not match is kept and marked
held. Each action also states `instrument_status`: `signed or recorded`, `adoption reported by issuer` (a
government news page or staff report), or `proposed or unsigned`. A matched quote from a draft is held too: it
shows what was proposed, not what was adopted. A measure's start is its verified adoption date, its end the latest verified stated end, or
`open as of <date>`. `dc_specific` records whether the instrument names data centers, or covers them within a
broader class (`broader`), for example a pause on all telecommunications and data storage facilities.

## Resident status review, December 27, 2026

The published atlas header and footer open `moratoria.html` with the selected jurisdiction or state.
The [review notes](../data/ordinance/siting_review.json) join by existing rule or pending ID.
They do not add instruments, change pins or promote pending items. The lookup combines the target frame,
mapped data-center and high-energy records and the register. Baltimore city’s place and county-equivalent
IDs lead to one result. Santa Fe County’s related provisions and two copies of its ordinance lead to one
measure. Keep both source rows and the original target denominator.

The December 27 edition retains November 29 status dates except for the December 2 Sedgwick update. The December review checks nine selected jurisdictions.
The timeline compares matched dates with the review day. An elapsed term warrants checking for a successor.
A future end or a dated issuer report cannot establish current enforcement. The policy tracker is a lead.
All 20 existing deep-link IDs plus the Fort Worth proposal matched the companion seed during this review.

| Evidence reviewed | Finding and limit |
|---|---|
| [Seattle 127447](https://seattle.legistar.com/View.ashx?M=F&ID=15591933&GUID=FF4AF581-2436-47CB-82BA-B0AC4D72590F), §§2–5, 9, 12, signature page and Attachment A | The archived signed copy for `wa-seattle-moratorium` supports the existing action. Page 6 visually confirms June 9 passage and June 11 approval. The nominal June 11, 2027 end uses 365 days. Earlier termination and renewal remain possible. The locator retains the original unarchived attachment and API reference. |
| [Rochester Hills minutes](https://roch.legistar.com/View.ashx?M=M&ID=1366719&GUID=0DDEAE98-042C-40EA-A2EA-F419D043DB06), August 24 p. 6, RES0224-2026 | Verified the cached council minutes against [the source manifest](../data/national/rules_terra_sources.json), SHA-256 `8cddab889780c78331acad3d3f0433be3d0fba058d8f4b812f6e9face225fb75`. The vote supports adoption. The [unsigned attachment](https://roch.legistar.com/View.ashx?M=F&ID=15739548&GUID=873D08AA-CA67-4E57-BC29-E41CDCF6C26D) stays held. The tracker’s [Ordinance 203 link](https://mcclibraryfunctions.azurewebsites.us/api/ordinanceDownload/13170/1441445/pdf) was inaccessible. Its effective date remains unverified here. |
| [Charlotte extension](https://charlottenc.legistar1.com/charlottenc/attachments/2e870f5c-3d79-40ac-8e73-4cc9e7e25900.pdf), §§1–3, 6 | The archived text separates October 26 adoption and effectiveness from the November 6 start. The [city FAQ](https://www.charlottenc.gov/City-News/Data-Centers-Moratorium-FAQs) mentions both October 1 and October 18, 2027. Use the instrument’s October 18 outside date and earlier-action condition. |
| [Sedgwick County board update](https://www.sedgwickcounty.org/communications/news-releases/this-week-in-sedgwick-county-sept-2-2026/), September 2 | The [December 2 update](https://www.sedgwickcounty.org/communications/news-releases/this-week-in-sedgwick-county-dec-2-2026/) reports a fourth extension through April 22, 2027. December 24 was the prior end. Only the data center item was captured (UTF-8 plus LF, SHA-256 `ca03c061337ea779afec838748f3a584c9805141d9216f0d4a6c927cffdf4cd9`). The separate solar action is excluded. Check the resolution for scope and effective date. |
| [Fort Worth schedule and recommendations](https://www.fortworthtexas.gov/departments/city-manager/datacenters) | The city lists tentative 2027 dates. The original pending ID and URL remain intact. The longer city URL supplies the schedule and pillars 2–3. No adoption inferred. |
| [Chesapeake timeline](https://www.cityofchesapeake.net/3783/Data-Center-Ordinance-and-Policy) and [signed ordinance](https://www.cityofchesapeake.net/DocumentCenter/View/33223/Data-Center-Ordinance-081826) | Checked the July hearing pause separately from August adoption. Read §13-3400 on pp. 4–6, including visual inspection of pp. 5–6 for sound, water and signature. |
| [Fairfax County](https://www.fairfaxcounty.gov/planning-development/sites/planning-development/files/Assets/Documents/zoning%20ordinance/adopted%20amendments/ZO_112_1-2024-9.pdf) and [Henrico County](https://henrico.gov/pdfs/planning/Ord-1343-6-10-2025.pdf) | Fairfax §4102.6.A and transition text distinguish separation, study stages and effectiveness. Henrico Table 4205, §24-4328(B) and clause 11 distinguish permit type, equipment controls, cooling exception and effectiveness on passage. |

Read the [Virginia assessment statute](https://law.lis.virginia.gov/vacode/title15.2/chapter22/section15.2-2209.5/)
A–F, [North Carolina moratorium statute](https://www.ncleg.gov/EnactedLegislation/Statutes/HTML/BySection/Chapter_160D/GS_160D-107.html)
(a)–(e) and [Washington renewal statute](https://app.leg.wa.gov/RCW/default.aspx?cite=36.70A.390)
for the jurisdiction-specific options. Those online readings, the FAQ and city schedule are selected-section
checks without new full-document captures. Archived rule hashes and retrieval dates remain in
[the research export](../output/rules.json). [Action receipts](../output/ordinance/moratorium_actions.csv)
retain the passage, locator, check and available archive hash. These reviews do not resolve parcel rights.

## Source changes

When a rule's archived source bytes differ from the pinned bytes, the build holds the row as
`changed_since_review`, or as `passage_not_matched` when the refresh removed the quoted passage. [`output/ordinance/review_queue.json`](../output/ordinance/review_queue.json) now adds a
review item with both hashes, whether the quote survives, and a sentence-level diff of the passage around it.
Reviewing that diff and re-pinning is a separate, logged decision.

## Pending changes and manual capture

- [`data/ordinance/pending.json`](../data/ordinance/pending.json): drafts, hearings and agenda items that could
  change a provision. Each needs a source and an unadopted stage; the build rejects one marked adopted. Pending
  items never enter the rule table.
- [`manual_capture.py`](../scripts/ordinances/discovery/manual_capture.py) registers a page a person saved by
  hand (publishers that return 403 to scripts). The file is hashed and cached like any fetch, and the index records
  `capture_method` and `captured_by`. A capture shows what the page said when saved, not that it is in force.

## Cross-reference: Data Center Policy Tracker

Each register measure may list `tracker_ids`: record ids in the companion
[Data Center Policy Tracker](https://pranava0x0.github.io/datacenterpolicy/#moratoriums). The build turns
them into deep links such as `https://pranava0x0.github.io/datacenterpolicy/#moratorium/<id>`, shown on rule
cards and the moratorium page. The tracker is a quick reference, not evidence: no copy of it is kept in this repo,
and the register's dates come only from the archived government sources.

## Viewing changes

- The ordinance view has an "Adopted or effective since" filter. Most rules have neither date recorded, so the
  filter shows only rules that do.
- The static moratorium page (`moratoria.html` in the published site) has the dated timeline, the policy-tracker
  column, source changes awaiting review (both retrieval dates and the passage diff), and the most recently
  adopted or effective rules.

## Research cost

[`data/research_ledger.json`](../data/research_ledger.json) records each research batch's agent tokens, tool calls
and minutes, and the targets, authorities or measures it dispositioned. Reaching a disposition took about 0.3 to 1.0
agent-minutes and 6,000 to 12,000 tokens per unit, before integrating review. Most of the remaining cost is
publisher blocking, not reading.
