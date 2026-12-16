#!/usr/bin/env node
// Zero-dependency Node.js 18+ CLI for the Reddit Buying-Intent Lead Radar Apify Actor.
// Same flags, charge-cap math, derived fields and CSV columns as python/fetch_reddit_intent.py.

import { mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

const ACTOR_ID = "benthepythondev~reddit-buying-intent-radar";
const API_BASE = "https://api.apify.com/v2";
const DEFAULT_SUBREDDITS = ["SaaS", "CRM", "shopify"];

// Live pay-per-event schedule read from the Actor on 2026-12-16.
const START_ACTIVE_USD = 0.00005;
const ITEM_ACTIVE_USD = 0.003;
const START_SCHEDULED_USD = 0.01;
const LEAD_SCHEDULED_USD = 0.008;
const MIN_ACTOR_BUDGET_USD = 0.018;
const DEFAULT_MAX_CHARGE_USD = 0.05;

const LEAD_CSV_COLUMNS = [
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
];

class InputError extends Error {}

function parseList(raw) {
  if (!raw) return [];
  const seen = new Set();
  const out = [];
  for (const part of String(raw).split(",")) {
    const value = part.trim();
    if (value && !seen.has(value)) {
      seen.add(value);
      out.push(value);
    }
  }
  return out;
}

function validateNumber(value, name, minimum, maximum) {
  const number = Number(value);
  if (!Number.isFinite(number)) throw new InputError(`${name} must be a number`);
  if (number < minimum || number > maximum) throw new InputError(`${name} must be between ${minimum} and ${maximum}`);
  return number;
}

function maxLeadsForBudget(maxChargeUsd) {
  if (maxChargeUsd < MIN_ACTOR_BUDGET_USD) return 0;
  return Math.floor((maxChargeUsd - START_SCHEDULED_USD) / LEAD_SCHEDULED_USD + 1e-9);
}

function worstCasePlatformCap(maxChargeUsd, subredditCount) {
  const leads = maxLeadsForBudget(maxChargeUsd);
  const statusRows = Math.max(1, subredditCount) + 1;
  const active = START_ACTIVE_USD + ITEM_ACTIVE_USD * (leads + statusRows);
  const scheduled = START_SCHEDULED_USD + LEAD_SCHEDULED_USD * leads;
  const cap = Math.max(active, scheduled, maxChargeUsd);
  return Math.ceil(cap * 1e5 - 1e-9) / 1e5;
}

function parseArgs(argv) {
  const args = {
    subreddits: DEFAULT_SUBREDDITS.join(","),
    productDescription: null,
    competitors: null,
    phrases: null,
    maxAgeHours: 24,
    minUrgency: 6,
    maxPostsPerSubreddit: null,
    monitorName: null,
    allPosts: false,
    maxCharge: DEFAULT_MAX_CHARGE_USD,
    maxTotalCharge: null,
    memory: 512,
    timeout: 240,
    output: null,
    csv: null,
    dryRun: false,
  };
  const valueFlags = {
    "--subreddits": "subreddits",
    "--product-description": "productDescription",
    "--competitors": "competitors",
    "--phrases": "phrases",
    "--max-age-hours": "maxAgeHours",
    "--min-urgency": "minUrgency",
    "--max-posts-per-subreddit": "maxPostsPerSubreddit",
    "--monitor-name": "monitorName",
    "--max-charge": "maxCharge",
    "--max-total-charge": "maxTotalCharge",
    "--memory": "memory",
    "--timeout": "timeout",
    "--output": "output",
    "--csv": "csv",
  };
  for (let i = 0; i < argv.length; i += 1) {
    let token = argv[i];
    let inlineValue = null;
    const eq = token.indexOf("=");
    if (token.startsWith("--") && eq > 0) {
      inlineValue = token.slice(eq + 1);
      token = token.slice(0, eq);
    }
    if (token === "--help" || token === "-h") {
      console.log("Usage: node node/fetch_reddit_intent.mjs [options]");
      console.log("Options: --subreddits SaaS,CRM --product-description TEXT --competitors A,B --phrases A,B");
      console.log("         --max-age-hours 24 --min-urgency 6 --max-posts-per-subreddit 100 --monitor-name NAME");
      console.log("         --all-posts --max-charge 0.05 --max-total-charge USD --memory 512 --timeout 240");
      console.log("         --output rows.json --csv leads.csv --dry-run");
      process.exit(0);
    }
    if (token === "--all-posts") {
      args.allPosts = true;
      continue;
    }
    if (token === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    const key = valueFlags[token];
    if (!key) throw new InputError(`unknown option: ${token}`);
    const value = inlineValue !== null ? inlineValue : argv[++i];
    if (value === undefined) throw new InputError(`${token} needs a value`);
    args[key] = value;
  }
  return args;
}

function buildRequest(args) {
  const subreddits = parseList(args.subreddits);
  const normalizedSubreddits = subreddits.length ? subreddits : [...DEFAULT_SUBREDDITS];
  if (normalizedSubreddits.length > 50) throw new InputError("subreddits accepts at most 50 entries");
  const maxAgeHours = Math.trunc(validateNumber(args.maxAgeHours, "max-age-hours", 1, 168));
  const minUrgency = Math.trunc(validateNumber(args.minUrgency, "min-urgency", 1, 10));
  const maxCharge = validateNumber(args.maxCharge, "max-charge", 0.018, 100.0);
  const memory = Math.trunc(validateNumber(args.memory, "memory", 256, 1024));
  const timeout = Math.trunc(validateNumber(args.timeout, "timeout", 1, 1800));

  const actorInput = {
    subreddits: normalizedSubreddits,
    maxAgeHours,
    minUrgencyScore: minUrgency,
    onlyNew: !args.allPosts,
    maxChargeUsd: Math.round(maxCharge * 1e4) / 1e4,
  };
  if (args.productDescription) actorInput.productDescription = String(args.productDescription);
  const competitors = parseList(args.competitors);
  if (competitors.length) {
    if (competitors.length > 50) throw new InputError("competitors accepts at most 50 entries");
    actorInput.competitorNames = competitors;
  }
  const phrases = parseList(args.phrases);
  if (phrases.length) {
    if (phrases.length > 100) throw new InputError("phrases accepts at most 100 entries");
    actorInput.intentPhrases = phrases;
  }
  if (args.monitorName) actorInput.monitorName = String(args.monitorName);
  if (args.maxPostsPerSubreddit !== null && args.maxPostsPerSubreddit !== undefined) {
    actorInput.maxPostsPerSubreddit = Math.trunc(
      validateNumber(args.maxPostsPerSubreddit, "max-posts-per-subreddit", 1, 500),
    );
  }

  const computedCap = worstCasePlatformCap(maxCharge, normalizedSubreddits.length);
  let platformCap = computedCap;
  if (args.maxTotalCharge !== null && args.maxTotalCharge !== undefined) {
    const override = validateNumber(args.maxTotalCharge, "max-total-charge", 0.00001, 100.0);
    platformCap = Math.ceil(override * 1e5 - 1e-9) / 1e5;
  }
  const url =
    `${API_BASE}/acts/${ACTOR_ID}/run-sync-get-dataset-items` +
    `?maxTotalChargeUsd=${platformCap}&memory=${memory}&timeout=${timeout}`;
  return {
    dryRun: true,
    method: "POST",
    url,
    headers: {
      Authorization: "Bearer $APIFY_TOKEN",
      "Content-Type": "application/json",
    },
    input: actorInput,
    maxChargeUsd: actorInput.maxChargeUsd,
    worstCaseLeads: maxLeadsForBudget(maxCharge),
    maxTotalChargeUsd: platformCap,
    pricingNote:
      "Worst case across the active schedule ($0.00005 start + $0.003 per dataset item, " +
      "through 2026-12-26) and the scheduled schedule ($0.01 start + $0.008 per qualified lead).",
  };
}

function enrichRow(row) {
  const out = { ...row };
  if (row.rowType === "lead") {
    const score = row.urgencyScore;
    out.urgencyTier = typeof score === "number" ? (score >= 8 ? "hot" : score >= 6 ? "warm" : "watch") : null;
    out.competitorCount = Array.isArray(row.mentionedCompetitors) ? row.mentionedCompetitors.length : 0;
    out.painPointCount = Array.isArray(row.painPoints) ? row.painPoints.length : 0;
    out.hasBudgetSignal = Array.isArray(row.budgetSignals) ? row.budgetSignals.length > 0 : false;
  } else if (row.rowType === "subreddit_status") {
    const fields = ["tooOld", "alreadySeen", "filteredNoise", "qualified", "llmErrors", "skippedChargeCap"];
    const values = [row.checked, ...fields.map((name) => row[name])];
    if (values.every((value) => typeof value === "number" && Number.isFinite(value))) {
      const checked = row.checked;
      const total = fields.reduce((sum, name) => sum + row[name], 0);
      out.accountingOk = checked === total;
      out.qualifiedRatePct = checked ? Math.round((row.qualified / checked) * 1000) / 10 : 0.0;
    } else {
      out.accountingOk = null;
      out.qualifiedRatePct = null;
    }
  }
  return out;
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.map((item) => String(item)).join("; ");
  if (typeof value === "boolean") return value ? "true" : "false";
  return String(value);
}

function csvField(value) {
  const text = csvCell(value);
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

function writeLeadCsv(path, rows) {
  const leads = rows.filter((row) => row.rowType === "lead");
  const lines = [LEAD_CSV_COLUMNS.join(",")];
  for (const lead of leads) {
    lines.push(LEAD_CSV_COLUMNS.map((column) => csvField(lead[column])).join(","));
  }
  const parent = dirname(path);
  if (parent && parent !== ".") mkdirSync(parent, { recursive: true });
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
  return leads.length;
}

async function callActor(plan, token) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 300_000);
  let response;
  try {
    response = await fetch(plan.url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        Accept: "application/json",
        "User-Agent": "reddit-buying-intent-radar-starter/1.0",
      },
      body: JSON.stringify(plan.input),
      signal: controller.signal,
    });
  } catch (error) {
    throw new InputError(`Apify request failed: ${error.message}`);
  } finally {
    clearTimeout(timer);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new InputError(`Apify returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    throw new InputError("Apify returned a non-JSON response");
  }
  if (!Array.isArray(data)) {
    throw new InputError("Apify returned an unexpected response shape (expected a JSON array of dataset items)");
  }
  return data.filter((row) => row && typeof row === "object" && !Array.isArray(row));
}

async function main(argv) {
  let args;
  let plan;
  try {
    args = parseArgs(argv);
    plan = buildRequest(args);
  } catch (error) {
    if (error instanceof InputError) {
      console.error(`error: ${error.message}`);
      return 2;
    }
    throw error;
  }
  if (args.dryRun) {
    console.log(JSON.stringify(plan, null, 2));
    return 0;
  }
  const token = process.env.APIFY_TOKEN || process.env.APIFY_API_TOKEN;
  if (!token) {
    console.error("error: set APIFY_TOKEN to an Apify API token from https://console.apify.com/settings/integrations");
    return 2;
  }
  let rows;
  try {
    rows = (await callActor(plan, token)).map(enrichRow);
  } catch (error) {
    if (error instanceof InputError) {
      console.error(`error: ${error.message}`);
      return 1;
    }
    throw error;
  }
  const payload = `${JSON.stringify(rows, null, 2)}\n`;
  if (args.output) {
    const parent = dirname(args.output);
    if (parent && parent !== ".") mkdirSync(parent, { recursive: true });
    writeFileSync(args.output, payload, "utf8");
  } else {
    process.stdout.write(payload);
  }
  if (args.csv) {
    const leads = writeLeadCsv(args.csv, rows);
    console.error(`Wrote ${leads} lead row(s) to ${args.csv}`);
  }
  if (args.output) {
    const leadsTotal = rows.filter((row) => row.rowType === "lead").length;
    console.error(`Wrote ${rows.length} row(s) (${leadsTotal} lead(s)) to ${args.output}`);
  }
  return 0;
}

main(process.argv.slice(2))
  .then((code) => process.exit(code))
  .catch((error) => {
    console.error(`error: ${error.message}`);
    process.exit(1);
  });
