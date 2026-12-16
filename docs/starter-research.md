# Starter research and verification record

Date: 2026-12-16
Product: [Reddit Lead Scraper: Buying Intent & Competitor Burn, No Login](https://apify.com/benthepythondev/reddit-buying-intent-radar)
Public starter: https://github.com/benthepythondev00/starter-reddit-buying-intent-radar

This file records the live facts used for the starter README, metadata and tests. Prices and counts were read on 2026-12-16 from the Apify API and public Store pages. Do not treat them as permanent.

## Live product snapshot

Read from `https://api.apify.com/v2/acts/benthepythondev~reddit-buying-intent-radar` on 2026-12-16:

- Actor id: `gfIjBSabA7yJD9rub`, username `benthepythondev`, public.
- Latest build: `1.0.3`, build id `UfPdstZyv41ZrTUjW`, finished 2026-12-12T13:22:36.448Z.
- Categories: `LEAD_GENERATION`, `SOCIAL_MEDIA`, `AI`.
- Stats: 2 total users, 0 users in the last 30 days, 27 successful runs out of 27 in the last 30 days, 0 reviews.
- Default run options on the tagged latest build: `memoryMbytes: 512`, `timeoutSecs: 1800`.
- Sample run `ctv6srIw8piHO7xHg` on build 1.0.3, started 2026-12-15T20:30:10.051Z, finished 2026-12-15T20:32:00.804Z, dataset `pHePs7opfZGaI4isX`, `usageTotalUsd` about $0.00365. It returned 2 lead rows and 3 subreddit status rows.

Pricing schedules returned by `pricingInfos`:

| Event | Active schedule (started 2026-08-02T09:42:00Z) | Scheduled schedule (starts 2026-12-26T14:21:34Z) |
| --- | --- | --- |
| Run start | $0.00005 on Free ($0.000045 Bronze, $0.0000425 Silver, $0.00004 Gold, $0.0000375 Platinum, $0.000035 Diamond) | $0.01 on every plan |
| Result | $0.003 per default dataset item on Free ($0.0027 Bronze, $0.00255 Silver, $0.0024 Gold, $0.00225 Platinum, $0.0021 Diamond) | $0.008 per qualified lead on every plan |
| Status rows, filtered noise, duplicates, classifier rejects | Charged as dataset items while the active schedule applies | Free |

The Actor README and the scheduled pricing object describe the $0.008 qualified-lead price. The starter computes its platform cap as the worst case across both schedules so a run on either side of 2026-12-26 stays bounded.

## Market

Who pays: B2B SaaS founders, agencies, growth operators and automation builders who want to find Reddit threads where someone asks for a tool, compares vendors or complains about a competitor, and reply while the thread is fresh. The paid alternatives are hosted monitoring SaaS products and Apify Actors.

What changed: GummySearch, a Reddit research tool, is shutting down. Its paid access ends November 30, 2026 and user data is deleted December 1, 2026, according to a founder description of the shutdown at https://peerlist.io/raiderj77/project/audiencepain and a GummySearch alternatives guide at https://useneedle.net/blog/free-gummysearch-alternatives. Buyers leaving GummySearch are looking for Reddit monitoring and lead discovery without a Reddit login.

Platform and source risk: Reddit's User Agreement restricts automated collection and commercial reuse without a separate agreement. The live Actor reads public listings and uses an archive fallback when Reddit refuses routes; the engine records the terms review in the product repository. Any public starter or directory page must keep the attribution link to the live Apify Actor and must not promise Reddit API access or resale rights.

## Competition

Live Apify Store API read on 2026-12-16 (`https://api.apify.com/v2/store?search=reddit%20buying%20intent&limit=10`, `search=reddit%20lead`, `search=reddit%20scraper`):

| Actor | Live price on 2026-12-16 | Users in 30 days | Rating (reviews) | What it sells | What buyers might dislike |
| --- | --- | ---: | --- | --- | --- |
| [harshmaur/reddit-scraper-pro](https://apify.com/harshmaur/reddit-scraper-pro) | $0.01 run start + $0.0015 per result saved on Free (Gold $0.0006), plus $0.0005 per AI-analyzed result and $0.0001 per custom label | 289 | 4.9 (22) | Lead finder, brand monitor, mentions and alerts with AI labels, Slack or Notion delivery | Every saved raw result is charged, and AI analysis and custom labels are separate add-on events |
| [automation-lab/reddit-scraper](https://apify.com/automation-lab/reddit-scraper) | $0.003 run start + $0.00115 per post + $0.00075 per comment on Free | 8,341 | 4.7 (5) | Raw posts, comments, subreddits and search export | No buying-intent classification, so buyers filter threads themselves |
| [trudax/reddit-scraper-lite](https://apify.com/trudax/reddit-scraper-lite) | $0.0018 per result stored on Free (Gold $0.001) | 6,964 | 4.4 (40) | Cheap raw Reddit scraping | Raw volume only, no intent or competitor-burn scoring |
| [harshmaur/reddit-lead-alerts](https://apify.com/harshmaur/reddit-lead-alerts) | $0.05 per lead on Free (Gold $0.045); Store page shows from $45.00 per 1,000 leads | 4 | 5.0 (5) | Daily buying-intent leads from a one-line offer description, with reply drafts | Charged per lead at $0.05 on Free, which is 6.25 times our scheduled $0.008 lead event; description mentions daily scheduling |
| This Actor: [benthepythondev/reddit-buying-intent-radar](https://apify.com/benthepythondev/reddit-buying-intent-radar) | Scheduled from 2026-12-26: $0.01 start + $0.008 per qualified lead; active until then: $0.00005 start + $0.003 per dataset item on Free | 0 | none (0 reviews) | Subreddit buying-intent and competitor-burn leads with intentType, urgencyScore, mentionedCompetitors, painPoints, budgetSignals, buyerProfile, plus free status rows | New listing with no reviews or 30-day users; status rows are charged as dataset items until the scheduled price starts |

Weak spot: our actor did not appear in the first 10 Store search results for `reddit buying intent`, `reddit lead` or `reddit scraper` on 2026-12-16. Distribution currently depends on Apify Store search, MCP, the `reddit-buying-intent-radar-llms` repository and this starter funnel, not on existing organic visibility.

## Voice of the customer

Reviews and public complaints found on 2026-12-16:

> "I got 13 results for $1.88 and zero were of any use, most were just posting about weird stuff like \"I found My stolen charm bracelet on Ebay!\"."  
> From the public reviews page of another Apify lead-monitoring Actor, https://apify.com/lissome_dancer/dark-funnel-scraper/reviews

This is the complaint the starter addresses: raw or weakly scored leads waste money. The Actor returns only classified leads with `intentType`, `urgencyScore`, `painPoints`, `budgetSignals` and `mentionedCompetitors`, and the starter exposes `urgencyTier`, `competitorCount` and status `accountingOk` so a buyer can see quality before acting.

A Trustpilot review summary on page 4 of https://no.trustpilot.com/review/apify.com reports unexpected charges around $4.01 for short Actor runs of 9 to 25 seconds with minimal results. The starter's `--dry-run`, computed `maxTotalChargeUsd` cap and explicit active vs scheduled pricing table address that transparency gap.

Weak spot: our own actor has 0 reviews, and Apify review text is rendered client-side so it was not copied beyond the search-indexed quote above.

## Starter synthesis and economics

The starter is free and MIT licensed. It costs nothing to run locally, makes one optional paid Apify API call only when the user removes `--dry-run`, and links back to the live Actor page. It adds concrete value beyond a curl wrapper:

- Python 3.9+ and Node.js 18+ CLIs with identical flags, validation, cap math and output.
- Worst-case platform cap across the active and scheduled pay-per-event schedules.
- Six derived fields for lead triage and status-row auditing.
- Flat lead CSV export and full JSON output with status rows kept.
- OpenAPI 3.1, Postman Collection v2.1, Agent Skill, Context7 config, APIs.json and llms.txt so the same repository can be indexed by API directories and coding agents.

Expected outcome is discovery and citations, not direct checkout. Measure GitHub cloning, raw file fetches from directory indexing, Apify run starts with `User-Agent` or referrer context where available, and first external paying users on the Actor. Kill or replace the starter if it has no external downloads or citations after 60 days and the Actor still has no paid users, consistent with the portfolio kill rule.

## Distribution surfaces prepared in this repository

- GitHub public repository: source of truth, MIT license, homepage and topics pointing to the Actor.
- `openapi.json`: valid OpenAPI 3.1 spec for the synchronous endpoint, ready for APIs.guru and Postman import.
- `postman_collection.json`: Postman Collection v2.1 with run and Actor metadata requests. Imported into the public Postman workspace at https://www.postman.com/benthepythondev0/reddit-buying-intent-lead-radar-starter/overview (workspace id `a1cbf69c-ed63-4fc8-b496-635a7dbdc56a`, collection id `597a0caf-06c3-4c9f-9592-42e90e9e88a2`, both read back from the Postman API on 2026-12-16).
- `apis.json`: APIs.io style manifest pointing to the OpenAPI spec, docs, Postman collection, SKILL.md, llms.txt and context7.json.
- `context7.json`: Context7 library config with the endpoint, input bounds, output fields and cost rules.
- `SKILL.md` and `skills/reddit-buying-intent-radar/SKILL.md`: Agent Skill with valid name and description frontmatter.
- `llms.txt`: compact machine-readable map for coding agents.

Directory submission itself is a separate step where a platform requires a PR or account action. This repository does not claim an APIs.guru, Context7, Skills.sh or Postman Network listing as live until each destination is read back.

## Verification performed

- Live Actor metadata, pricing, builds and sample run read from the Apify API on 2026-12-16.
- Sample rows in `examples/sample-output.json` copied from public run `ctv6srIw8piHO7xHg` dataset `pHePs7opfZGaI4isX`, author handles replaced with `example_user`, starter-derived fields added.
- Offline unit tests cover CLI validation, cap math across both schedules, enrichment, CSV output, Python and Node.js dry-run parity, and metadata files.
- Dry-run output checked for Python and Node.js with identical request URL, input and cap.
- Postman workspace and collection created and read back through the Postman API on 2026-12-16; workspace URL answers HTTP 200.
- Python and Node.js live CLI runs on 2026-12-16 against build 1.0.3: subreddit CRM, maxAgeHours 24, maxPostsPerSubreddit 20, maxChargeUsd 0.018, timeout 240. Both exited 0, wrote one `subreddit_status` row with status ok and accountingOk true, and wrote a header-only lead CSV because that window had 0 qualified leads. Python run `IJwb5lC2Kr5xTQZ0a` (dataset `uixp8KQpfouB7bXbg`, monitor `starter-live-check-20261216b`, usage about $0.00403); Node run `UydJsXDVOumdmB1nT` (dataset `REjLp9v0zMMVYbdV8`, monitor `starter-live-check-node-20261216`, usage about $0.00044).
- A first live Python check at the older default timeout of 150s ended TIMED-OUT (run sepVFB2XXh7w2Eg9R) after an archive fetch and a Gemini HTTP 503 retry tail. The starter default timeout was raised to 240s and the HTTP client wait to 300s; both later live runs passed.
- Public repository HTTP checks recorded in the job report.
