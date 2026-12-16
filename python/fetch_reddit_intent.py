#!/usr/bin/env python3
"""Zero-dependency Python CLI for the Reddit Buying-Intent Lead Radar Apify Actor.

Calls the Actor's synchronous run-sync-get-dataset-items endpoint, adds a few
deterministic lead-priority fields, and writes JSON or a flat lead CSV.
Python 3.9+ standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path
from typing import Any

ACTOR_ID = "benthepythondev~reddit-buying-intent-radar"
ACTOR_PAGE = "https://apify.com/benthepythondev/reddit-buying-intent-radar"
API_BASE = "https://api.apify.com/v2"
DEFAULT_SUBREDDITS = ["SaaS", "CRM", "shopify"]

# Apify pay-per-event schedule read from the live Actor on 2026-12-16.
# Active until 2026-12-26T14:21:34Z, then the scheduled qualified-lead schedule.
START_ACTIVE_USD = Decimal("0.00005")
ITEM_ACTIVE_USD = Decimal("0.003")
START_SCHEDULED_USD = Decimal("0.01")
LEAD_SCHEDULED_USD = Decimal("0.008")
MIN_ACTOR_BUDGET_USD = Decimal("0.018")
DEFAULT_MAX_CHARGE_USD = 0.05

LEAD_CSV_COLUMNS = [
    "id",
    "rowType",
    "subreddit",
    "title",
    "permalink",
    "author",
    "created_utc",
    "postAgeMinutes",
    "ageHours",
    "score",
    "num_comments",
    "intentType",
    "urgencyScore",
    "urgencyTier",
    "mentionedCompetitors",
    "competitorCount",
    "painPoints",
    "painPointCount",
    "budgetSignals",
    "hasBudgetSignal",
    "buyerProfile",
    "publicBusinessDomain",
    "monitorName",
    "scraped_at",
]


class InputError(ValueError):
    """Invalid CLI input or Actor response."""


def parse_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    return list(dict.fromkeys(part.strip() for part in raw.split(",") if part.strip()))


def validate_number(value: float, name: str, minimum: float, maximum: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise InputError(f"{name} must be a number") from exc
    if number < minimum or number > maximum:
        raise InputError(f"{name} must be between {minimum} and {maximum}")
    return number


def max_leads_for_budget(max_charge_usd: float) -> int:
    budget = Decimal(str(max_charge_usd))
    if budget < MIN_ACTOR_BUDGET_USD:
        return 0
    return int(((budget - START_SCHEDULED_USD) / LEAD_SCHEDULED_USD).to_integral_value(rounding=ROUND_FLOOR))


def worst_case_platform_cap(max_charge_usd: float, subreddit_count: int) -> Decimal:
    """Worst-case Apify platform charge across the active and scheduled PPE schedules.

    Active schedule (until 2026-12-26): start 0.00005 plus 0.003 per dataset item
    (qualified leads and status rows). Scheduled schedule: 0.01 plus 0.008 per
    qualified lead, status rows free. One spare status row covers a no_results row.
    """
    leads = max_leads_for_budget(max_charge_usd)
    status_rows = max(1, subreddit_count) + 1
    active = START_ACTIVE_USD + ITEM_ACTIVE_USD * (leads + status_rows)
    scheduled = START_SCHEDULED_USD + LEAD_SCHEDULED_USD * leads
    cap = max(active, scheduled, Decimal(str(max_charge_usd)))
    return cap.quantize(Decimal("0.00001"), rounding=ROUND_CEILING)


def build_request(args: argparse.Namespace) -> dict[str, Any]:
    subreddits = parse_list(args.subreddits) or list(DEFAULT_SUBREDDITS)
    if len(subreddits) > 50:
        raise InputError("subreddits accepts at most 50 entries")
    max_age = int(validate_number(args.max_age_hours, "max-age-hours", 1, 168))
    min_urgency = int(validate_number(args.min_urgency, "min-urgency", 1, 10))
    max_charge = validate_number(args.max_charge, "max-charge", 0.018, 100.0)
    memory = int(validate_number(args.memory, "memory", 256, 1024))
    timeout = int(validate_number(args.timeout, "timeout", 1, 1800))

    actor_input: dict[str, Any] = {
        "subreddits": subreddits,
        "maxAgeHours": max_age,
        "minUrgencyScore": min_urgency,
        "onlyNew": not args.all_posts,
        "maxChargeUsd": round(max_charge, 4),
    }
    if args.product_description:
        actor_input["productDescription"] = args.product_description
    competitors = parse_list(args.competitors)
    if competitors:
        if len(competitors) > 50:
            raise InputError("competitors accepts at most 50 entries")
        actor_input["competitorNames"] = competitors
    phrases = parse_list(args.phrases)
    if phrases:
        if len(phrases) > 100:
            raise InputError("phrases accepts at most 100 entries")
        actor_input["intentPhrases"] = phrases
    if args.monitor_name:
        actor_input["monitorName"] = args.monitor_name
    if args.max_posts_per_subreddit is not None:
        actor_input["maxPostsPerSubreddit"] = int(
            validate_number(args.max_posts_per_subreddit, "max-posts-per-subreddit", 1, 500)
        )

    computed_cap = worst_case_platform_cap(max_charge, len(subreddits))
    if args.max_total_charge is not None:
        override = Decimal(str(validate_number(args.max_total_charge, "max-total-charge", 0.00001, 100.0)))
        platform_cap = override.quantize(Decimal("0.00001"), rounding=ROUND_CEILING)
    else:
        platform_cap = computed_cap

    cap_text = format(platform_cap.normalize(), "f")
    url = (
        f"{API_BASE}/acts/{ACTOR_ID}/run-sync-get-dataset-items"
        f"?maxTotalChargeUsd={cap_text}&memory={memory}&timeout={timeout}"
    )
    return {
        "dryRun": True,
        "method": "POST",
        "url": url,
        "headers": {
            "Authorization": "Bearer $APIFY_TOKEN",
            "Content-Type": "application/json",
        },
        "input": actor_input,
        "maxChargeUsd": actor_input["maxChargeUsd"],
        "worstCaseLeads": max_leads_for_budget(max_charge),
        "maxTotalChargeUsd": float(platform_cap),
        "pricingNote": (
            "Worst case across the active schedule ($0.00005 start + $0.003 per dataset item, "
            "through 2026-12-26) and the scheduled schedule ($0.01 start + $0.008 per qualified lead)."
        ),
    }


def enrich_row(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    row_type = row.get("rowType")
    if row_type == "lead":
        score = row.get("urgencyScore")
        if isinstance(score, (int, float)):
            out["urgencyTier"] = "hot" if score >= 8 else ("warm" if score >= 6 else "watch")
        else:
            out["urgencyTier"] = None
        competitors = row.get("mentionedCompetitors")
        out["competitorCount"] = len(competitors) if isinstance(competitors, list) else 0
        pain_points = row.get("painPoints")
        out["painPointCount"] = len(pain_points) if isinstance(pain_points, list) else 0
        budget_signals = row.get("budgetSignals")
        out["hasBudgetSignal"] = bool(budget_signals) if isinstance(budget_signals, list) else False
    elif row_type == "subreddit_status":
        fields = ("tooOld", "alreadySeen", "filteredNoise", "qualified", "llmErrors", "skippedChargeCap")
        values = [row.get("checked")] + [row.get(name) for name in fields]
        if all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in values):
            checked = int(row["checked"])
            total = sum(int(row[name]) for name in fields)
            out["accountingOk"] = checked == total
            out["qualifiedRatePct"] = round((int(row["qualified"]) / checked) * 100.0, 1) if checked else 0.0
        else:
            out["accountingOk"] = None
            out["qualifiedRatePct"] = None
    return out


def enrich_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [enrich_row(row) for row in rows if isinstance(row, dict)]


def csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "; ".join(str(item) for item in value)
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def write_lead_csv(path: Path, rows: list[dict[str, Any]]) -> int:
    leads = [row for row in rows if row.get("rowType") == "lead"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(LEAD_CSV_COLUMNS)
        for lead in leads:
            writer.writerow([csv_cell(lead.get(column)) for column in LEAD_CSV_COLUMNS])
    return len(leads)


def call_actor(plan: dict[str, Any], token: str) -> list[dict[str, Any]]:
    request = urllib.request.Request(
        plan["url"],
        data=json.dumps(plan["input"]).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "reddit-buying-intent-radar-starter/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            payload = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        raise InputError(f"Apify returned HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise InputError(f"Apify request failed: {exc.reason}") from exc
    try:
        data = json.loads(payload)
    except ValueError as exc:
        raise InputError("Apify returned a non-JSON response") from exc
    if not isinstance(data, list):
        raise InputError("Apify returned an unexpected response shape (expected a JSON array of dataset items)")
    return [row for row in data if isinstance(row, dict)]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Find fresh Reddit buying-intent and competitor-burn leads with the Reddit Buying-Intent Lead Radar Apify Actor."
    )
    parser.add_argument("--subreddits", default=",".join(DEFAULT_SUBREDDITS), help="Comma-separated subreddit names or links (1-50). Default: SaaS,CRM,shopify")
    parser.add_argument("--product-description", help="Short description of your product and buyer; sharpens intent scoring")
    parser.add_argument("--competitors", help="Comma-separated competitor names to track for switching and complaint posts")
    parser.add_argument("--phrases", help="Optional comma-separated replacement for the default buying-intent phrase list")
    parser.add_argument("--max-age-hours", type=int, default=24, help="Only consider posts newer than this many hours (1-168). Default: 24")
    parser.add_argument("--min-urgency", type=int, default=6, help="Minimum urgency score 1-10. Default: 6")
    parser.add_argument("--max-posts-per-subreddit", type=int, default=None, help="Newest posts scanned per subreddit (1-500)")
    parser.add_argument("--monitor-name", help="KV-store monitor name used by onlyNew deduplication")
    parser.add_argument("--all-posts", action="store_true", help="Set onlyNew=false and return posts already seen by this monitor")
    parser.add_argument("--max-charge", type=float, default=DEFAULT_MAX_CHARGE_USD, help="Actor input maxChargeUsd in USD, minimum 0.018. Default: 0.05")
    parser.add_argument("--max-total-charge", type=float, default=None, help="Override the computed Apify maxTotalChargeUsd platform cap")
    parser.add_argument("--memory", type=int, default=512, help="Apify run memory in MB (256-1024). Default: 512")
    parser.add_argument("--timeout", type=int, default=240, help="Apify run timeout in seconds. Default: 240")
    parser.add_argument("--output", help="Write the full enriched JSON array to this file instead of stdout")
    parser.add_argument("--csv", help="Also write qualified lead rows to this CSV file")
    parser.add_argument("--dry-run", action="store_true", help="Print the planned request and charge caps without calling Apify")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        plan = build_request(args)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0
    token = os.environ.get("APIFY_TOKEN") or os.environ.get("APIFY_API_TOKEN")
    if not token:
        print("error: set APIFY_TOKEN to an Apify API token from https://console.apify.com/settings/integrations", file=sys.stderr)
        return 2
    try:
        rows = enrich_rows(call_actor(plan, token))
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    payload = json.dumps(rows, indent=2)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    if args.csv:
        leads = write_lead_csv(Path(args.csv), rows)
        print(f"Wrote {leads} lead row(s) to {args.csv}", file=sys.stderr)
    if args.output:
        leads_total = sum(1 for row in rows if row.get("rowType") == "lead")
        print(f"Wrote {len(rows)} row(s) ({leads_total} lead(s)) to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
