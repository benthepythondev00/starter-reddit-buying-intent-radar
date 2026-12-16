# Reddit Buying-Intent Lead Radar Starter: Python and Node.js CLI

Find fresh Reddit posts from people asking for a tool recommendation, comparing vendors or complaining about a competitor with the [Reddit Buying-Intent & Competitor-Burn Lead Radar Apify Actor](https://apify.com/benthepythondev/reddit-buying-intent-radar). This starter gives you a zero-dependency Python 3.9+ CLI and a Node.js 18+ CLI with the same flags. Both call the Actor's synchronous API endpoint, add lead-priority fields, enforce a worst-case spending cap and export qualified leads to JSON or flat CSV.

No Reddit account, cookie or Reddit API key is needed. You only need a free Apify API token. The Postman collection is also available in the [Reddit Buying-Intent Lead Radar Starter Postman workspace](https://www.postman.com/benthepythondev0/reddit-buying-intent-lead-radar-starter/overview). The Actor reads public subreddit listings newest-first, filters removed posts, bots and off-topic chatter before any AI call, scores candidates with an LLM and saves only buying-intent and competitor-burn leads.

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch leads with Python:

```bash
python3 python/fetch_reddit_intent.py --subreddits SaaS,CRM,shopify --max-charge 0.05 --csv leads.csv
```

4. Or run the same query with Node.js 18+:

```bash
node node/fetch_reddit_intent.mjs --subreddits SaaS,CRM,shopify --max-charge 0.05 --csv leads.csv
```

Both commands print a JSON array with two row types: `lead` rows for qualified posts and one free `subreddit_status` row per subreddit. Add `--output leads.json` to save the full JSON array to a file. Pass `--dry-run` to print the exact request, input and computed charge caps without calling Apify.

### Example with a competitor watch

```bash
python3 python/fetch_reddit_intent.py \
  --subreddits SaaS,CRM,sales,smallbusiness \
  --product-description "Lightweight CRM for 5 to 50 person agencies" \
  --competitors HubSpot,Pipedrive,Salesforce \
  --max-age-hours 24 \
  --min-urgency 6 \
  --monitor-name agency-crm-burn \
  --max-charge 0.25 \
  --csv agency-crm-burn.csv
```

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~reddit-buying-intent-radar/run-sync-get-dataset-items?maxTotalChargeUsd=0.05&memory=512&timeout=240" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"subreddits":["SaaS","CRM","shopify"],"maxAgeHours":24,"minUrgencyScore":6,"onlyNew":true,"maxChargeUsd":0.05}'
```

## What is included

| File | Purpose |
| --- | --- |
| `python/fetch_reddit_intent.py` | Zero-dependency Python CLI for `run-sync-get-dataset-items` with JSON and CSV output |
| `node/fetch_reddit_intent.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags and output |
| `openapi.json` | OpenAPI 3.1 specification for the synchronous run endpoint |
| `postman_collection.json` | Postman Collection v2.1 with a run request and Actor metadata request, also in the [public Postman workspace](https://www.postman.com/benthepythondev0/reddit-buying-intent-lead-radar-starter/overview) |
| `examples/sample-input.json` | Ready monitor input for the default subreddits |
| `examples/sample-output.json` | Two real leads and three status rows from public run `ctv6srIw8piHO7xHg`, handles anonymized |
| `schema/input-schema.json` | Input schema copied from the live default build |
| `schema/dataset-schema.json` | Dataset view schema copied from the live default build |
| `schema/output-schema.json` | Actor output schema copied from the live default build |
| `schema/actor-snapshot.json` | Live Actor identity, build, pricing schedules and sample run metadata |
| `tests/test_starter.py` | Offline unit tests for validation, cap math, enrichment, CSV, dry-run parity and metadata |
| `docs/starter-research.md` | Dated pricing, competitor table, voice notes and verification record |
| `SKILL.md` and `skills/reddit-buying-intent-radar/SKILL.md` | Agent Skill for coding assistants |
| `context7.json`, `apis.json`, `llms.txt` | Machine-readable docs and directory metadata |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Subreddits | `--subreddits SaaS,CRM` | `--subreddits SaaS,CRM` | Comma-separated names or links, 1 to 50. Default: `SaaS,CRM,shopify` |
| Product description | `--product-description "..."` | `--product-description "..."` | Short description of your offer and buyer, used to score relevance |
| Competitors | `--competitors HubSpot,Pipedrive` | `--competitors HubSpot,Pipedrive` | Comma-separated brands to track for competitor burn and switching posts, up to 50 |
| Phrases | `--phrases "looking for,alternative to"` | `--phrases "looking for,alternative to"` | Optional replacement for the default 33 buying-intent phrases, up to 100 |
| Max age | `--max-age-hours 24` | `--max-age-hours 24` | Only consider posts newer than this many hours, 1 to 168. Default: 24 |
| Minimum urgency | `--min-urgency 6` | `--min-urgency 6` | Minimum urgency score 1 to 10. Default: 6 |
| Posts per subreddit | `--max-posts-per-subreddit 100` | `--max-posts-per-subreddit 100` | Newest posts scanned per subreddit, 1 to 500 |
| Monitor name | `--monitor-name agency-crm` | `--monitor-name agency-crm` | KV-store deduplication memory name for `onlyNew` |
| Include seen posts | `--all-posts` | `--all-posts` | Sets `onlyNew=false` and returns posts already seen by this monitor |
| Spending cap | `--max-charge 0.05` | `--max-charge 0.05` | Actor input `maxChargeUsd`, minimum 0.018. Default: 0.05 |
| Platform cap | `--max-total-charge 0.05` | `--max-total-charge 0.05` | Override the computed Apify `maxTotalChargeUsd` query cap |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 256 to 1024. Default: 512 |
| Timeout | `--timeout 240` | `--timeout 240` | Apify run timeout in seconds. Default: 240 |
| JSON output | `--output rows.json` | `--output rows.json` | Write the full enriched JSON array to a file instead of stdout |
| CSV output | `--csv leads.csv` | `--csv leads.csv` | Also write qualified `lead` rows to a flat CSV |
| Dry run | `--dry-run` | `--dry-run` | Print the planned request and worst-case caps without spending |

Python and Node.js validate the same bounds and produce the same request URL, input body and charge caps. `--dry-run` never reads `APIFY_TOKEN`.

## How it works

1. The starter normalizes subreddits and optional lists, validates bounds and builds the Actor input.
2. It computes `maxTotalChargeUsd` as the worst case across the active and scheduled pay-per-event schedules, then sends the request to `run-sync-get-dataset-items` with `memory` and `timeout`.
3. The Actor reads each subreddit newest-first, drops removed posts, bots, old posts, duplicates and phrase misses, runs the LLM classifier on remaining candidates and saves qualified leads.
4. The starter keeps every Actor field and adds six deterministic fields for sorting and auditing.
5. It prints or writes the enriched JSON array and, when `--csv` is set, writes one row per qualified lead.

## Input fields

No input is required. Calling the Actor with `{}` watches `SaaS`, `CRM` and `shopify` over the last 24 hours with `minUrgencyScore` 6 and `onlyNew` true.

| Field | Type | Default | Bounds |
| --- | --- | --- | --- |
| `subreddits` | array | `["SaaS","CRM","shopify"]` | Up to 50 names or links |
| `productDescription` | string | none | Short offer and buyer description |
| `competitorNames` | array | none | Up to 50 brands to watch |
| `intentPhrases` | array | 33 default buying-intent phrases | Up to 100 replacement phrases |
| `maxAgeHours` | integer | 24 | 1 to 168 |
| `minUrgencyScore` | integer | 6 | 1 to 10 |
| `onlyNew` | boolean | true | Up to 5,000 seen post IDs per `monitorName` |
| `monitorName` | string | hash of inputs | Give each schedule its own name |
| `maxChargeUsd` | number | none | Minimum 0.018; hard cap including the run start |
| `maxPostsPerSubreddit` | integer | 100 | 1 to 500 |

## Output fields

### Lead rows (`rowType: "lead"`)

| Field | Meaning |
| --- | --- |
| `id`, `title`, `selftext`, `subreddit`, `author`, `permalink` | The public Reddit post itself |
| `created_utc`, `postAgeMinutes`, `ageHours`, `scraped_at` | Freshness timestamps |
| `matchedPhrases` | Pre-filter phrases or competitor terms that triggered scoring |
| `intentType` | `buying_recommendation`, `competitor_burn`, `switching_vendor` or `hiring_agency` |
| `urgencyScore` | 1 to 10; only posts at or above `minUrgencyScore` are saved |
| `mentionedCompetitors` | Vendors and tools named in the post |
| `painPoints`, `budgetSignals` | Frustrations stated by the poster and any price or budget signals |
| `buyerProfile` | One-line summary of who is asking, from the post alone |
| `publicBusinessDomain` | Company website only when written in the post or public Reddit bio; otherwise `null` |
| `score`, `num_comments`, `link`, `url`, `link_flair_text` | Additional public post metadata returned by the Actor |

### Status rows (`rowType: "subreddit_status"`)

Each run writes one free status row per subreddit with `status` (`ok`, `empty`, `partial`, `error`, `charge_limit`, `skipped` or `no_results`), `checked`, `tooOld`, `alreadySeen`, `filteredNoise`, `filteredByLlm`, `matched`, `qualified`, `llmErrors`, `skippedChargeCap`, `chargedLeads`, `chargedUsd`, `route`, `errorReason` and `checkedAt`.

The documented accounting invariant is `checked = tooOld + alreadySeen + filteredNoise + qualified + llmErrors + skippedChargeCap`.

### Starter-derived fields

| Field | Row type | Rule |
| --- | --- | --- |
| `urgencyTier` | lead | `hot` when `urgencyScore >= 8`, `warm` when `>= 6`, otherwise `watch` |
| `competitorCount` | lead | Length of `mentionedCompetitors` |
| `painPointCount` | lead | Length of `painPoints` |
| `hasBudgetSignal` | lead | `true` when `budgetSignals` is non-empty |
| `accountingOk` | status | `true` when the accounting invariant holds for the status row |
| `qualifiedRatePct` | status | `qualified / checked * 100`, rounded to 1 decimal |

### CSV columns

`--csv` writes qualified leads only, in this column order: `id, rowType, subreddit, title, permalink, author, created_utc, postAgeMinutes, ageHours, score, num_comments, intentType, urgencyScore, urgencyTier, mentionedCompetitors, competitorCount, painPoints, painPointCount, budgetSignals, hasBudgetSignal, buyerProfile, publicBusinessDomain, monitorName, scraped_at`. Array cells are joined with `; `. Status rows stay in the JSON output.

## Real output

This lead row came from public run `ctv6srIw8piHO7xHg` on build 1.0.3 (dataset `pHePs7opfZGaI4isX`, started 2026-12-15T20:30:10Z). The author handle is replaced with `example_user` and the context fields are shortened. The starter adds `urgencyTier`, `competitorCount`, `painPointCount` and `hasBudgetSignal`.

```json
{
  "rowType": "lead",
  "id": "1yle752",
  "title": "Where do you deploy your apps ? Looking for render alternative",
  "subreddit": "SaaS",
  "author": "example_user",
  "permalink": "https://www.reddit.com/r/SaaS/comments/1yle752/where_do_you_deploy_your_apps_looking_for_render/",
  "created_utc": "2026-12-15T11:34:58+00:00",
  "postAgeMinutes": 535,
  "ageHours": 8.92,
  "matchedPhrases": ["looking for", "alternative", "suggestions"],
  "intentType": "switching_vendor",
  "urgencyScore": 8,
  "mentionedCompetitors": ["render", "dokploy", "hetzner"],
  "painPoints": [
    "Unexpected outbound bandwidth charges",
    "Unpredictable pricing that increases with simple usage"
  ],
  "budgetSignals": [],
  "buyerProfile": "Software developer or SaaS founder looking for a cost-effective deployment platform",
  "publicBusinessDomain": null,
  "urgencyTier": "hot",
  "competitorCount": 3,
  "painPointCount": 2,
  "hasBudgetSignal": false
}
```

The same run also returned "How to accept payments without revealing home address UK?" (r/SaaS, urgency 6, Paddle and IconOffices named) and three free status rows.

## Pricing and charge caps

Pricing was read from the live Actor API on 2026-12-16. Apify sent the 14-day price-change notice on 2026-12-12. Two schedules appear in `pricingInfos`:

| Schedule | When | Run start | Qualified lead | Status rows and noise |
| --- | --- | --- | --- | --- |
| Active | Until 2026-12-26T14:21:34Z | $0.00005 on Free ($0.000045 Bronze down to $0.000035 Diamond) | $0.003 per dataset item on Free ($0.0027 Bronze down to $0.0021 Diamond) | Charged as dataset items on the active schedule |
| Scheduled | From 2026-12-26T14:21:34Z | $0.01 on every plan | $0.008 on every plan | Free |

`maxChargeUsd` in the input caps one run including the run start. Under the scheduled schedule, `maxChargeUsd: 0.05` saves at most 5 leads: `floor((0.05 - 0.01) / 0.008) = 5`. A cap below $0.018 stops the run before fetching anything. Leads skipped by the cap are not marked as seen, so the next run can still deliver them.

The starter sends `maxTotalChargeUsd` as a platform-level cap. Its default computation is the larger of:

- active schedule: `$0.00005 + $0.003 * (maxLeads + subreddits + 1 spare status row)`
- scheduled schedule: `$0.01 + $0.008 * maxLeads`

For 3 subreddits and `maxChargeUsd: 0.05`, `maxLeads` is 5 and the cap is $0.05. Pass `--max-total-charge` to override it. The platform's tighter cap applies if both are set.

Worked monthly comparison for 5 subreddits and 150 qualified leads, using the scheduled schedule:

| Setup | Monthly cost |
| --- | --- |
| This Actor, one run a day | `30 * $0.01 + 150 * $0.008 = $1.50` |
| This Actor, one run an hour | `720 * $0.01 + 150 * $0.008 = $8.40` |
| F5Bot Gold (200 keywords, AI filtering) | $49.99 |
| Syften Standard (AI filtering, Slack) | $49.95 |
| Octolens Pro (hourly refresh, billed annually) | $159.00 |

Vendor plan prices are from each vendor's public pricing page recorded on 2026-11-26 in the Actor README. Those tools cover additional platforms and include a hosted inbox, Slack alerts and a team UI. This Actor covers Reddit and returns JSON, so you connect your own webhook, n8n, Make, Zapier or script.

## FAQ

**How do I find Reddit posts from people asking for a tool recommendation without a Reddit login?**

Run `python3 python/fetch_reddit_intent.py --subreddits SaaS,CRM,shopify --max-charge 0.05` with `APIFY_TOKEN` set. The starter calls the Reddit Buying-Intent Lead Radar Apify Actor, which reads public subreddit listings and returns qualified posts as JSON leads. No Reddit account, cookie or Reddit API key is required.

**What does each Reddit lead contain?**

Each lead carries `intentType`, `urgencyScore` from 1 to 10, `mentionedCompetitors`, `painPoints`, `budgetSignals`, `buyerProfile`, `publicBusinessDomain` (only when self-disclosed), `matchedPhrases` and the post itself: `title`, `selftext`, `permalink`, `subreddit`, `author`, `created_utc` and `postAgeMinutes`.

**How much does a run cost?**

On 2026-12-16 the active schedule charges $0.00005 per run start plus $0.003 per dataset item on Free. From 2026-12-26T14:21:34Z the scheduled schedule charges $0.01 per run start plus $0.008 per qualified lead on every plan, with filtered noise, duplicates, classifier rejects and status rows free. The CLI computes a worst-case `maxTotalChargeUsd` across both schedules. Use `--max-charge`, `--max-total-charge` and `--dry-run` to control spend before a run.

**Why did a run return no leads?**

Check the free `subreddit_status` rows in the JSON output. A high `tooOld` count means the subreddit is quiet in your window, high `filteredNoise` means nothing matched your phrases, `llmErrors` means classifier calls failed and will be retried next run at no charge, and `status: error` with `errorReason` names a private, banned or misspelled subreddit. `accountingOk` confirms the status counts add up.

**Can it monitor competitor complaints and switching posts?**

Yes. Pass competitor names with `--competitors HubSpot,Pipedrive,Salesforce` or `competitorNames` in the API body. Posts that mention a competitor and show buying, switching or complaint intent come back with `intentType`, `mentionedCompetitors`, `painPoints` and `matchedPhrases`. Schedule the Actor hourly or daily with `onlyNew: true` and a stable `monitorName`, then attach an Apify webhook or poll the dataset.

**How do I export Reddit leads to CSV?**

Pass `--csv leads.csv` to either CLI. The CSV has one row per qualified lead with flattened arrays and the derived `urgencyTier`, `competitorCount`, `painPointCount` and `hasBudgetSignal` columns. Use `--output rows.json` to save the full JSON array including status rows.

**Is this a GummySearch alternative after GummySearch shuts down?**

GummySearch announced that it shuts down on December 1, 2026 and deletes user data. This Actor covers the buying-intent monitoring slice: it watches subreddits you name and returns posts asking for tools or complaining about competitors, scored and deduplicated. It does not rebuild GummySearch's audience research or theme browsing.

**Does it find emails or LinkedIn profiles?**

No. It never resolves Reddit handles to personal profiles or emails. `publicBusinessDomain` is filled only when the poster wrote a company website in the post or public Reddit bio, and every candidate domain is checked against that text. The Actor never posts, comments or sends DMs.

**Can AI agents call it?**

Yes. Every Apify Actor is callable through the Apify MCP server at `https://mcp.apify.com/?tools=actors,docs,benthepythondev/reddit-buying-intent-radar,apify/web-fetch,apify/web-search` on the caller's own Apify account. This repository also ships `SKILL.md`, `llms.txt`, `context7.json`, `openapi.json` and `apis.json` for coding assistants and directory indexing.

**Is scraping Reddit allowed?**

The Actor reads public Reddit listings. You are responsible for following Reddit's terms, applicable laws and data rules when you store or republish post content. This project is independent and is not affiliated with or endorsed by Reddit.

## Related links

- [Reddit Buying-Intent & Competitor-Burn Lead Radar on Apify Store](https://apify.com/benthepythondev/reddit-buying-intent-radar)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/reddit-buying-intent-radar/api/openapi)
- [Actor Markdown documentation](https://apify.com/benthepythondev/reddit-buying-intent-radar.md)
- [Postman workspace](https://www.postman.com/benthepythondev0/reddit-buying-intent-lead-radar-starter/overview)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2)
- [Machine-readable llms.txt docs for this Actor](https://github.com/benthepythondev00/reddit-buying-intent-radar-llms)
- [Reddit Scraper on Apify](https://apify.com/benthepythondev/reddit-scraper)
- [Reddit Archive Scraper on Apify](https://apify.com/benthepythondev/reddit-archive-scraper)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
node node/fetch_reddit_intent.mjs --subreddits SaaS --max-charge 0.018 --dry-run
```

The tests call no external API. Live checks use `APIFY_TOKEN`; `--dry-run` never reads it. MIT licensed.
