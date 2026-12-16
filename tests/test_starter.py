"""Offline unit, CLI, parity and metadata tests for the Reddit Buying-Intent starter."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_reddit_intent as cli  # noqa: E402

PY_SCRIPT = ROOT / "python" / "fetch_reddit_intent.py"
NODE_SCRIPT = ROOT / "node" / "fetch_reddit_intent.mjs"
PRODUCT_URL = "https://apify.com/benthepythondev/reddit-buying-intent-radar"
REPO_URL = "https://github.com/benthepythondev00/starter-reddit-buying-intent-radar"


def clean_env() -> dict[str, str]:
    env = dict(os.environ)
    env.pop("APIFY_TOKEN", None)
    env.pop("APIFY_API_TOKEN", None)
    return env


def run_cli(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    if script.suffix == ".py":
        command = [sys.executable, str(script), *args]
    else:
        command = [shutil.which("node") or "node", str(script), *args]
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=30, env=clean_env())


def run_py_args(args: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(args)
    return code, out.getvalue(), err.getvalue()


def build_plan(*args: str) -> dict:
    parser = cli.build_parser()
    parsed = parser.parse_args([*args, "--dry-run"])
    return cli.build_request(parsed)


class CapMathTests(unittest.TestCase):
    def test_scheduled_lead_count_for_default_budget(self):
        self.assertEqual(cli.max_leads_for_budget(0.05), 5)
        self.assertEqual(cli.max_leads_for_budget(0.018), 1)
        self.assertEqual(cli.max_leads_for_budget(0.049), 4)

    def test_low_budget_has_no_leads(self):
        self.assertEqual(cli.max_leads_for_budget(0.017), 0)

    def test_platform_cap_uses_larger_of_both_schedules(self):
        self.assertEqual(float(cli.worst_case_platform_cap(0.05, 3)), 0.05)
        self.assertEqual(float(cli.worst_case_platform_cap(0.018, 1)), 0.018)
        self.assertEqual(float(cli.worst_case_platform_cap(0.05, 50)), 0.16805)
        self.assertEqual(float(cli.worst_case_platform_cap(0.1, 3)), 0.1)


class ValidationTests(unittest.TestCase):
    def test_defaults_match_actor_defaults(self):
        plan = build_plan()
        self.assertEqual(plan["method"], "POST")
        self.assertIn("benthepythondev~reddit-buying-intent-radar/run-sync-get-dataset-items", plan["url"])
        self.assertEqual(plan["input"], {
            "subreddits": ["SaaS", "CRM", "shopify"],
            "maxAgeHours": 24,
            "minUrgencyScore": 6,
            "onlyNew": True,
            "maxChargeUsd": 0.05,
        })
        self.assertEqual(plan["worstCaseLeads"], 5)
        self.assertEqual(plan["maxTotalChargeUsd"], 0.05)
        self.assertEqual(plan["headers"]["Authorization"], "Bearer $APIFY_TOKEN")

    def test_custom_flags_build_expected_input(self):
        plan = build_plan(
            "--subreddits", "SaaS, r/CRM ,SaaS",
            "--product-description", "Lightweight CRM for agencies",
            "--competitors", "HubSpot,Pipedrive",
            "--phrases", "alternative to,switching from",
            "--max-age-hours", "48",
            "--min-urgency", "7",
            "--max-posts-per-subreddit", "50",
            "--monitor-name", "agency-crm",
            "--all-posts",
            "--max-charge", "0.1",
            "--memory", "256",
            "--timeout", "120",
        )
        body = plan["input"]
        self.assertEqual(body["subreddits"], ["SaaS", "r/CRM"])
        self.assertEqual(body["productDescription"], "Lightweight CRM for agencies")
        self.assertEqual(body["competitorNames"], ["HubSpot", "Pipedrive"])
        self.assertEqual(body["intentPhrases"], ["alternative to", "switching from"])
        self.assertEqual(body["maxAgeHours"], 48)
        self.assertEqual(body["minUrgencyScore"], 7)
        self.assertEqual(body["maxPostsPerSubreddit"], 50)
        self.assertEqual(body["monitorName"], "agency-crm")
        self.assertFalse(body["onlyNew"])
        self.assertEqual(body["maxChargeUsd"], 0.1)
        self.assertIn("memory=256", plan["url"])
        self.assertIn("timeout=120", plan["url"])
        self.assertEqual(plan["worstCaseLeads"], 11)

    def test_max_total_charge_override(self):
        plan = build_plan("--max-charge", "0.05", "--max-total-charge", "0.07")
        self.assertEqual(plan["maxTotalChargeUsd"], 0.07)
        self.assertIn("maxTotalChargeUsd=0.07", plan["url"])
        self.assertEqual(plan["worstCaseLeads"], 5)

    def test_out_of_range_inputs_exit_two(self):
        for args in (
            ["--max-charge", "0.017"],
            ["--max-age-hours", "0"],
            ["--max-age-hours", "169"],
            ["--min-urgency", "11"],
            ["--memory", "128"],
            ["--subreddits", ",".join(f"sub{i}" for i in range(51))],
        ):
            with self.subTest(args=args):
                code, out, err = run_py_args(args + ["--dry-run"])
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("error:", err)

    def test_missing_token_returns_two_without_network(self):
        code, out, err = run_py_args(["--subreddits", "SaaS", "--max-charge", "0.018"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("APIFY_TOKEN", err)

    def test_dry_run_does_not_require_token(self):
        result = run_cli(PY_SCRIPT, "--subreddits", "SaaS", "--max-charge", "0.018", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["dryRun"])
        self.assertEqual(payload["maxTotalChargeUsd"], 0.018)


class EnrichmentAndCsvTests(unittest.TestCase):
    def test_lead_enrichment_tiers_and_counts(self):
        base = {
            "rowType": "lead",
            "urgencyScore": 8,
            "mentionedCompetitors": ["Stripe", "Paddle"],
            "painPoints": ["Fees", "Slow support"],
            "budgetSignals": ["$200 per month"],
        }
        hot = cli.enrich_row(base)
        self.assertEqual(hot["urgencyTier"], "hot")
        self.assertEqual(hot["competitorCount"], 2)
        self.assertEqual(hot["painPointCount"], 2)
        self.assertTrue(hot["hasBudgetSignal"])
        warm = cli.enrich_row({**base, "urgencyScore": 6, "mentionedCompetitors": [], "budgetSignals": []})
        self.assertEqual(warm["urgencyTier"], "warm")
        self.assertEqual(warm["competitorCount"], 0)
        self.assertFalse(warm["hasBudgetSignal"])
        watch = cli.enrich_row({**base, "urgencyScore": 5})
        self.assertEqual(watch["urgencyTier"], "watch")
        empty = cli.enrich_row({"rowType": "lead"})
        self.assertIsNone(empty["urgencyTier"])
        self.assertEqual(empty["painPointCount"], 0)

    def test_status_enrichment_accounting(self):
        ok = cli.enrich_row({
            "rowType": "subreddit_status", "checked": 100, "tooOld": 93, "alreadySeen": 0,
            "filteredNoise": 7, "qualified": 0, "llmErrors": 0, "skippedChargeCap": 0,
        })
        self.assertTrue(ok["accountingOk"])
        self.assertEqual(ok["qualifiedRatePct"], 0.0)
        bad = cli.enrich_row({
            "rowType": "subreddit_status", "checked": 99, "tooOld": 0, "alreadySeen": 0,
            "filteredNoise": 96, "qualified": 2, "llmErrors": 2, "skippedChargeCap": 0,
        })
        self.assertFalse(bad["accountingOk"])
        self.assertEqual(bad["qualifiedRatePct"], 2.0)
        missing = cli.enrich_row({"rowType": "subreddit_status"})
        self.assertIsNone(missing["accountingOk"])

    def test_sample_output_rows_are_enriched_real_rows(self):
        rows = json.loads((ROOT / "examples" / "sample-output.json").read_text())
        self.assertEqual(len(rows), 5)
        leads = [row for row in rows if row["rowType"] == "lead"]
        statuses = [row for row in rows if row["rowType"] == "subreddit_status"]
        self.assertEqual(len(leads), 2)
        self.assertEqual(len(statuses), 3)
        for row in leads:
            self.assertEqual(row["author"], "example_user")
            for field in ("urgencyTier", "competitorCount", "painPointCount", "hasBudgetSignal"):
                self.assertIn(field, row)
        for row in statuses:
            self.assertIn("accountingOk", row)
            self.assertIn("qualifiedRatePct", row)

    def test_csv_writes_lead_rows_only(self):
        rows = json.loads((ROOT / "examples" / "sample-output.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "leads.csv"
            count = cli.write_lead_csv(path, rows)
            self.assertEqual(count, 2)
            with path.open(newline="", encoding="utf-8") as handle:
                reader = list(csv.DictReader(handle))
            self.assertEqual(len(reader), 2)
            self.assertEqual(reader[0]["rowType"], "lead")
            self.assertEqual(reader[0]["mentionedCompetitors"], "IconOffices; Paddle")
            self.assertEqual(reader[0]["hasBudgetSignal"], "false")
            self.assertEqual(reader[1]["urgencyTier"], "hot")


class CliParityTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node is required for parity tests")
    def test_python_and_node_dry_run_match(self):
        cases = [
            ["--subreddits", "SaaS", "--max-charge", "0.018", "--dry-run"],
            [
                "--subreddits", "SaaS,CRM,sales",
                "--product-description", "Lightweight CRM for agencies",
                "--competitors", "HubSpot,Pipedrive,Salesforce",
                "--phrases", "alternative to,switching from",
                "--max-age-hours", "48",
                "--min-urgency", "7",
                "--max-posts-per-subreddit", "50",
                "--monitor-name", "agency-crm",
                "--all-posts",
                "--max-charge", "0.05",
                "--memory", "256",
                "--timeout", "120",
                "--dry-run",
            ],
            ["--subreddits", ",".join(f"sub{i}" for i in range(50)), "--max-charge", "0.05", "--dry-run"],
            ["--subreddits", "SaaS", "--max-charge", "0.05", "--max-total-charge", "0.07", "--dry-run"],
        ]
        for args in cases:
            with self.subTest(args=args):
                py = run_cli(PY_SCRIPT, *args)
                node = run_cli(NODE_SCRIPT, *args)
                self.assertEqual(py.returncode, 0, py.stderr)
                self.assertEqual(node.returncode, 0, node.stderr)
                self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))

    @unittest.skipUnless(shutil.which("node"), "node is required for parity tests")
    def test_node_rejects_bad_input_and_missing_token(self):
        bad = run_cli(NODE_SCRIPT, "--max-charge", "0.017", "--dry-run")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("error:", bad.stderr)
        missing = run_cli(NODE_SCRIPT, "--subreddits", "SaaS", "--max-charge", "0.018")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("APIFY_TOKEN", missing.stderr)

    @unittest.skipUnless(shutil.which("node"), "node is required for parity tests")
    def test_node_dry_run_has_expected_cap(self):
        result = run_cli(NODE_SCRIPT, "--subreddits", "SaaS", "--max-charge", "0.018", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["worstCaseLeads"], 1)
        self.assertEqual(payload["maxTotalChargeUsd"], 0.018)
        self.assertIn("maxTotalChargeUsd=0.018", payload["url"])


class MetadataAndSchemaTests(unittest.TestCase):
    def test_readme_and_llms_link_product_and_examples(self):
        readme = (ROOT / "README.md").read_text()
        llms = (ROOT / "llms.txt").read_text()
        for text in (readme, llms):
            self.assertIn(PRODUCT_URL, text)
            self.assertIn("run-sync-get-dataset-items", text)
        self.assertIn("$0.008", readme)
        self.assertIn("--csv", readme)
        self.assertIn("python3 python/fetch_reddit_intent.py --subreddits SaaS,CRM,shopify", llms)

    def test_skill_frontmatter_and_copies(self):
        root_skill = (ROOT / "SKILL.md").read_text()
        copy_skill = (ROOT / "skills" / "reddit-buying-intent-radar" / "SKILL.md").read_text()
        self.assertEqual(root_skill, copy_skill)
        match = re.match(r"^---\nname: ([a-z0-9-]+)\ndescription: (.+)\n---\n", root_skill)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), "reddit-buying-intent-radar")
        self.assertGreater(len(match.group(2)), 80)
        self.assertLessEqual(len(match.group(1)), 64)
        self.assertIn(PRODUCT_URL, root_skill)

    def test_context7_apis_and_schemas_are_consistent(self):
        context7 = json.loads((ROOT / "context7.json").read_text())
        self.assertEqual(context7["$schema"], "https://context7.com/schema/context7.json")
        self.assertIn("Starter", context7["projectTitle"])
        self.assertGreaterEqual(len(context7["rules"]), 5)
        apis = json.loads((ROOT / "apis.json").read_text())
        self.assertEqual(apis["specificationVersion"], "0.19")
        self.assertEqual(apis["url"], f"{REPO_URL.replace('github.com', 'raw.githubusercontent.com')}/main/apis.json")
        api = apis["apis"][0]
        self.assertEqual(api["humanURL"], PRODUCT_URL)
        props = {prop["type"]: prop["url"] for prop in api["properties"]}
        for key in ("OpenAPI", "Documentation", "GitHub", "Postman", "AI Skill", "llms.txt", "Context7"):
            self.assertIn(key, props)
            self.assertTrue(props[key].startswith("https://"))
        for name in ("input-schema.json", "dataset-schema.json", "output-schema.json", "actor-snapshot.json"):
            json.loads((ROOT / "schema" / name).read_text())
        snapshot = json.loads((ROOT / "schema" / "actor-snapshot.json").read_text())
        self.assertEqual(snapshot["actor"]["name"], "reddit-buying-intent-radar")
        self.assertEqual(snapshot["actor"]["taggedBuilds"]["latest"]["buildNumber"], "1.0.3")
        self.assertEqual(len(snapshot["pricing"]), 2)

    def test_openapi_is_31_and_references_resolve(self):
        spec = json.loads((ROOT / "openapi.json").read_text())
        self.assertTrue(spec["openapi"].startswith("3.1"))
        self.assertEqual(spec["info"]["license"]["identifier"], "MIT")
        self.assertIn("bearerAuth", spec["components"]["securitySchemes"])
        path = "/acts/benthepythondev~reddit-buying-intent-radar/run-sync-get-dataset-items"
        self.assertIn(path, spec["paths"])
        self.assertIn("post", spec["paths"][path])

        def walk(node):
            if isinstance(node, dict):
                if "$ref" in node:
                    target = node["$ref"]
                    self.assertTrue(target.startswith("#/"), target)
                    current = spec
                    for part in target[2:].split("/"):
                        self.assertIn(part, current, target)
                        current = current[part]
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        walk(spec)
        example = spec["paths"][path]["post"]["responses"]["200"]["content"]["application/json"]["example"]
        self.assertEqual(len(example), 5)

    def test_postman_collection_v21(self):
        collection = json.loads((ROOT / "postman_collection.json").read_text())
        self.assertEqual(collection["info"]["schema"], "https://schema.getpostman.com/json/collection/v2.1.0/collection.json")
        self.assertEqual(len(collection["item"]), 2)
        run_request = collection["item"][0]["request"]
        self.assertEqual(run_request["method"], "POST")
        self.assertIn("run-sync-get-dataset-items", run_request["url"]["raw"])
        headers = {header["key"]: header["value"] for header in run_request["header"]}
        self.assertEqual(headers["Authorization"], "Bearer {{apifyToken}}")
        body = json.loads(run_request["body"]["raw"])
        self.assertIn("subreddits", body)
        variable_names = {var["key"] for var in collection["variable"]}
        self.assertTrue({"baseUrl", "apifyToken", "maxTotalChargeUsd", "memory", "timeout"} <= variable_names)

    @unittest.skipUnless(os.environ.get("RUN_LIVE_STARTER") == "1" and os.environ.get("APIFY_TOKEN"), "live run not requested")
    def test_live_actor_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "rows.json"
            result = subprocess.run(
                [
                    sys.executable, str(PY_SCRIPT),
                    "--subreddits", "SaaS",
                    "--max-charge", "0.018",
                    "--max-posts-per-subreddit", "20",
                    "--monitor-name", "starter-ci-live-check",
                    "--output", str(output),
                ],
                cwd=ROOT, capture_output=True, text=True, timeout=240,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = json.loads(output.read_text())
            self.assertIsInstance(rows, list)
            self.assertTrue(rows)
            self.assertTrue(all(row.get("rowType") in ("lead", "subreddit_status") for row in rows))


if __name__ == "__main__":
    unittest.main()
