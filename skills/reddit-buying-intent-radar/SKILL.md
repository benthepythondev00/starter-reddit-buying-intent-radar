---
name: reddit-buying-intent-radar
description: Find fresh Reddit posts from buyers asking for a tool recommendation, comparing vendors or complaining about a competitor with the Reddit Buying-Intent Lead Radar Apify Actor. Returns structured JSON leads with intentType, urgencyScore, mentionedCompetitors, painPoints, budgetSignals and buyerProfile, plus a flat CSV export and hard spending cap. Use for Reddit lead generation, competitor-burn monitoring and GummySearch replacement workflows.
---

# Reddit Buying-Intent Lead Radar Starter

## What this skill does

This skill runs the public [Reddit Buying-Intent & Competitor-Burn Lead Radar Apify Actor](https://apify.com/benthepythondev/reddit-buying-intent-radar) and returns a JSON array with two row types:

- `rowType: "lead"` for posts the classifier qualified as `buying_recommendation`, `competitor_burn`, `switching_vendor` or `hiring_agency`. Each lead carries `intentType`, `urgencyScore` (1-10), `mentionedCompetitors`, `painPoints`, `budgetSignals`, `buyerProfile`, `publicBusinessDomain` (self-disclosed only), `permalink`, `subreddit`, `author`, `created_utc`, `postAgeMinutes` and `matchedPhrases`.
- `rowType: "subreddit_status"` for a free diagnostic row per subreddit with `checked`, `tooOld`, `alreadySeen`, `filteredNoise`, `filteredByLlm`, `matched`, `qualified`, `llmErrors`, `skippedChargeCap`, `chargedUsd`, `route` and `errorReason`.

Use it for Reddit buying-intent monitoring, competitor complaint tracking, agency hiring lead alerts, a GummySearch replacement workflow, n8n or Slack alert pipelines, and CSV exports for outreach review. Do not use it to find private emails or LinkedIn profiles, to post or DM on Reddit, or to scrape full comment threads.

## Setup

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations).
2. Export the token:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Run the bundled zero-dependency CLI:

```bash
python3 python/fetch_reddit_intent.py \
  --subreddits SaaS,CRM,shopify \
  --competitors HubSpot,Pipedrive,Salesforce \
  --max-charge 0.05 \
  --csv leads.csv
```

Node.js 18+ has the same flags:

```bash
node node/fetch_reddit_intent.mjs --subreddits SaaS,CRM,shopify --max-charge 0.05 --csv leads.csv
```

Inspect the exact request and worst-case cap without spending anything:

```bash
python3 python/fetch_reddit_intent.py --subreddits SaaS --max-charge 0.018 --dry-run
```

The Actor endpoint is:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~reddit-buying-intent-radar/run-sync-get-dataset-items?maxTotalChargeUsd=0.05&memory=512&timeout=240" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"subreddits":["SaaS","CRM","shopify"],"maxAgeHours":24,"minUrgencyScore":6,"onlyNew":true,"maxChargeUsd":0.05}'
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `subreddits` | string[] | Names or links such as `SaaS`, `r/CRM` or `https://www.reddit.com/r/shopify/`; up to 50; default `["SaaS","CRM","shopify"]` |
| `productDescription` | string | Short description of your offer and buyer; sharpens intent scoring |
| `competitorNames` | string[] | Brands to track for competitor burn and switching posts; up to 50 |
| `intentPhrases` | string[] | Optional replacement for the 33 default buying-intent phrases; up to 100 |
| `maxAgeHours` | integer | 1 to 168; default 24; with `onlyNew` on, hourly schedules return each post once |
| `minUrgencyScore` | integer | 1 to 10; default 6; lower scores are not saved or charged |
| `onlyNew` | boolean | Default true; remembers up to 5,000 seen post IDs per `monitorName` |
| `monitorName` | string | KV-store monitor name for deduplication; give each schedule its own name |
| `maxChargeUsd` | number | Minimum 0.018; caps the Actor run including the start event |
| `maxPostsPerSubreddit` | integer | 1 to 500; default 100 newest posts scanned per subreddit |

## Output fields added by the starter

The CLI keeps every Actor field and adds:

| Field | Rule |
| --- | --- |
| `urgencyTier` | `hot` when `urgencyScore >= 8`, `warm` when `>= 6`, otherwise `watch` |
| `competitorCount` | Length of `mentionedCompetitors` |
| `painPointCount` | Length of `painPoints` |
| `hasBudgetSignal` | `true` when `budgetSignals` is non-empty |
| `accountingOk` | On status rows: `checked` equals `tooOld + alreadySeen + filteredNoise + qualified + llmErrors + skippedChargeCap` |
| `qualifiedRatePct` | On status rows: `qualified / checked * 100` rounded to 1 decimal |

## Cost rule

Read the live pay-per-event schedule from the Actor API before a large run. On 2026-12-16 the active schedule charged `$0.00005` per run start plus `$0.003` per dataset item (leads and status rows); the scheduled schedule from `2026-12-26T14:21:34Z` charges `$0.01` per run start plus `$0.008` per qualified lead, with filtered noise, duplicates, classifier rejects and status rows free.

The starter computes `maxTotalChargeUsd` as the worst case across both schedules. A `maxChargeUsd` of `0.05` means at most 5 qualified leads under the scheduled schedule (`$0.01 + 5 * $0.008`), and the platform cap is at least that amount. Keep `--max-charge` small for exploration and pass `--dry-run` first. The CLI defaults to `memory=512`, which charges one start event.

## Files

- `python/fetch_reddit_intent.py` and `node/fetch_reddit_intent.mjs`: zero-dependency CLIs with `--dry-run`, `--output` and `--csv`
- `openapi.json`: OpenAPI 3.1 spec for the synchronous run endpoint
- `postman_collection.json`: Postman Collection v2.1 with a run request and Actor metadata request
- `examples/sample-input.json` and `examples/sample-output.json`: real rows from public run `ctv6srIw8piHO7xHg`
- `schema/`: input, dataset, output and live Actor snapshot schemas
- `context7.json`, `apis.json`, `llms.txt`: agent and directory metadata
- `docs/starter-research.md`: dated pricing, competitor and verification notes

## Boundaries

Read-only monitoring of public Reddit posts. No Reddit login, cookie or API key is used. The Actor never posts, comments or sends DMs, and it never resolves handles to emails or private profiles. `publicBusinessDomain` is filled only when the poster wrote a company website in the post or public Reddit bio. You are responsible for following Reddit's terms and applicable laws when storing or republishing post content. This project is independent and is not affiliated with or endorsed by Reddit.
