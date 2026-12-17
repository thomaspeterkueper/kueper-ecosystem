#!/usr/bin/env python3
from __future__ import annotations
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import merge_gate  # noqa: E402
HEAD="ee23d493a818214e4e534729da589c7b0b4b66a4"
POLICY={"mode":"fail-closed","required":[
 {"id":"vercel","source":"commit_status","context":"Vercel"},
 {"id":"supabase-preview","source":"check_run","name":"Supabase Preview"},
 {"id":"supabase-migrations","source":"check_run","name":"Supabase Preview","reject_output_patterns":["❌","error:","failure","failed"]},
]}
def status(state="success",sha=HEAD): return {"sha":sha,"statuses":[{"context":"Vercel","state":state}]}
def checks(conclusion="success",sha=HEAD,include=True,run_status="completed",summary=""):
 runs=[]
 if include: runs.append({"name":"Supabase Preview","head_sha":sha,"status":run_status,"conclusion":conclusion,"output":{"summary":summary}})
 return {"check_runs":runs}
class MergeGateTests(unittest.TestCase):
 def test_regression_vercel_green_supabase_migration_failure_blocks(self):
  r=merge_gate.evaluate(POLICY,HEAD,status(),checks("failure")); self.assertFalse(r["allowed"]); self.assertIn("supabase-preview-failure",r["reason"])
 def test_explicit_error_output_blocks_even_if_conclusion_says_success(self):
  r=merge_gate.evaluate(POLICY,HEAD,status(),checks("success",summary="ERROR: migration failed")); self.assertFalse(r["allowed"]); self.assertIn("supabase-migrations-output-error",r["reason"])
 def test_missing_required_check_blocks(self):
  r=merge_gate.evaluate(POLICY,HEAD,status(),checks(include=False)); self.assertFalse(r["allowed"]); self.assertIn("missing-or-ambiguous",r["reason"])
 def test_check_from_old_head_blocks(self):
  r=merge_gate.evaluate(POLICY,HEAD,status(),checks(sha="old-head")); self.assertFalse(r["allowed"]); self.assertIn("stale-head",r["reason"])
 def test_incomplete_check_blocks(self):
  r=merge_gate.evaluate(POLICY,HEAD,status(),checks(conclusion="",run_status="in_progress")); self.assertFalse(r["allowed"]); self.assertIn("incomplete",r["reason"])
 def test_failed_vercel_blocks(self):
  r=merge_gate.evaluate(POLICY,HEAD,status("failure"),checks()); self.assertFalse(r["allowed"]); self.assertIn("vercel-failure",r["reason"])
 def test_all_required_current_head_green_allows_review_to_continue(self):
  r=merge_gate.evaluate(POLICY,HEAD,status(),checks()); self.assertTrue(r["allowed"]); self.assertEqual(r["reason"],"all-required-checks-green"); self.assertEqual([x["id"] for x in r["details"]],["vercel","supabase-preview","supabase-migrations"])
 def test_status_payload_for_old_head_blocks(self):
  r=merge_gate.evaluate(POLICY,HEAD,status(sha="old-head"),checks()); self.assertFalse(r["allowed"]); self.assertEqual(r["reason"],"stale-status-head")
 def _patched_run_json(self, check_error):
  calls=[]
  def fake(args):
   calls.append(args)
   if args[:3]==["gh","pr","view"]: return {"headRefOid":HEAD,"state":"OPEN"}
   if args[-1].endswith("/status"): return status()
   raise merge_gate.MergeGateError(check_error)
  return fake
 def test_check_runs_permission_denied_blocks_without_raising(self):
  original=merge_gate._run_json
  merge_gate._run_json=self._patched_run_json('command failed (1): {"message":"Resource not accessible by personal access token","status":"403"}gh: Resource not accessible by personal access token (HTTP 403)')
  try: r=merge_gate.evaluate_pr("thomaspeterkueper/noxiagame","https://github.com/thomaspeterkueper/noxiagame/pull/1")
  finally: merge_gate._run_json=original
  self.assertFalse(r["allowed"]); self.assertEqual(r["reason"],"unreadable-check-payload"); self.assertEqual(r["head_sha"],HEAD)
 def test_other_check_runs_errors_still_raise(self):
  original=merge_gate._run_json
  merge_gate._run_json=self._patched_run_json("command failed (1): HTTP 502 Bad Gateway")
  try:
   with self.assertRaises(merge_gate.MergeGateError): merge_gate.evaluate_pr("thomaspeterkueper/noxiagame","https://github.com/thomaspeterkueper/noxiagame/pull/1")
  finally: merge_gate._run_json=original


SKIP_POLICY = {"mode": "fail-closed", "required": [
    POLICY["required"][0],
    {**POLICY["required"][1], "skipped_fallback": "schema-compat"},
    {**POLICY["required"][2], "skipped_fallback": "schema-compat"},
]}


class SkippedFallbackTests(unittest.TestCase):
    def run_gate(self, conclusion, problems, policy=SKIP_POLICY, summary=""):
        calls = []
        fallback = None if problems is None else lambda: calls.append(1) or problems
        result = merge_gate.evaluate(policy, HEAD, status(), checks(conclusion, summary=summary), fallback)
        return result, len(calls)

    def test_skipped_passes_only_with_clean_fallback_run_once(self):
        result, calls = self.run_gate("skipped", [])
        self.assertTrue(result["allowed"])
        self.assertEqual(calls, 1)

    def test_skipped_blocks_with_findings_or_without_fallback(self):
        self.assertFalse(self.run_gate("skipped", ["Tabelle fehlt: x"])[0]["allowed"])
        self.assertFalse(self.run_gate("skipped", None)[0]["allowed"])
        self.assertFalse(self.run_gate("skipped", [], policy=POLICY)[0]["allowed"])

    def test_fallback_never_replaces_failure_or_neutral(self):
        for conclusion in ("failure", "neutral", "cancelled", "timed_out"):
            result, calls = self.run_gate(conclusion, [])
            self.assertFalse(result["allowed"])
            self.assertEqual(calls, 0)

    def test_error_output_still_blocks_a_skipped_check(self):
        self.assertFalse(self.run_gate("skipped", [], summary="error: migration")[0]["allowed"])

    def test_unreadable_repository_is_a_finding(self):
        original = merge_gate._git
        merge_gate._git = lambda *a: (_ for _ in ()).throw(merge_gate.MergeGateError("git fetch failed (128)"))
        try:
            problems = merge_gate.schema_compat_problems("o/r", HEAD, "main", {"blocked_paths": ["supabase/"], "migrations_dir": "m"})
        finally:
            merge_gate._git = original
        self.assertEqual(len(problems), 1)
        self.assertTrue(merge_gate.schema_compat_problems("o/r", HEAD, "main", {}))


SQL = ["""
CREATE TABLE IF NOT EXISTS "public"."people" ("id" "uuid" NOT NULL, "name" "text" DEFAULT 'a;b, c', home uuid, old_col int, check(id is not null));
create table public.places (id uuid primary key, label text, meta jsonb);
ALTER TABLE ONLY "public"."people" ADD CONSTRAINT "people_home_fkey" FOREIGN KEY ("home") REFERENCES "public"."places"("id");
create table other.secret (id uuid);
create view public.v_people as select id from public.people;
CREATE OR REPLACE FUNCTION public.pay(p_id uuid, p_amount numeric(10,2), p_note text DEFAULT NULL) RETURNS void LANGUAGE sql AS $$ create table public.fake (id int); $$;
create function public.gone(a int) returns int language sql as $f$ select 1 $f$;
""", """
alter table people add column if not exists age int, drop column old_col; -- drop table people;
alter table public.places rename column label to title;
drop function if exists public.gone(int);
do $$ begin alter table public.places drop column meta; create table public.maybe (id int); end $$;
"""]


class SchemaCompatTests(unittest.TestCase):
    schema = merge_gate.schema_compat.parse_schema(SQL)

    def problems(self, new, old="", path="lib/a.ts"):
        return merge_gate.schema_compat.check_changes(self.schema, [(path, old, new)], ["supabase/", ".github/"])

    def test_schema_follows_migrations(self):
        self.assertEqual(self.schema.tables["people"], {"id", "name", "home", "age"})
        self.assertEqual(self.schema.tables["places"], {"id", "title"})
        self.assertIsNone(self.schema.tables["v_people"])
        for name in ("secret", "fake", "maybe"):
            self.assertNotIn(name, self.schema.tables)
        self.assertFalse(self.schema.functions["gone"])

    def test_known_reads_and_calls_pass(self):
        for code in (
            "const x = await db.from('people').select('id, n:name, places(title)').eq('age', 3).order('name', { ascending: true }).limit(1).maybeSingle()",
            "db\n  .from('people') // Kommentar mit 'Zeichen\n  .select('id, home:places!people_home_fkey(id)')",
            "db.rpc('pay', { p_id: id, p_amount })",
            "Array.from('abc'); Buffer.from('x'); el.classList.contains('open')",
        ):
            self.assertEqual(self.problems(code), [], code)

    def test_missing_or_unclear_access_blocks(self):
        for code in (
            "db.from('nope').select('id')", "db.from('people').select('old_col')", "db.from('people').select('*').eq('nope', 1)",
            "db.from('places').select('id, people!wrong(id)')", "db.from('v_people').select('id')", "db.from(table).select('*')",
            "db.from('people').select(COLUMNS)", "db.from('people').select(`id, ${extra}`)", "db.from('people').or('age.eq.1')",
            "db.rpc('gone', { a: 1 })", "db.rpc('pay', { p_id: 1 })", "db.rpc('pay', { p_id: 1, p_amount: 2, nope: 3 })", "db.rpc('pay', args)",
            "db.from('people').insert({ name })", "db.from('people').delete().eq('id', 1)", "query = query.eq('age', 1)",
            "db.schema('other').from('secret').select('*')", "db.storage.from('people').list()", "fetch(url + '/rest/v1/people')",
        ):
            self.assertTrue(self.problems(code), code)

    def test_existing_access_is_not_reported_but_changed_inputs_are(self):
        old = "const row = { name }\nconst COLS = 'id'\ndb.from('people').insert(row)\ndb.from('people').select(COLS)"
        self.assertEqual(self.problems("// neu\n" + old, old), [])
        self.assertTrue(self.problems(old.replace("{ name }", "{ name, nope: 1 }"), old))
        self.assertTrue(self.problems(old.replace("'id'", "'id, nope'"), old))

    def test_protected_paths_and_scripts_block_docs_and_tests_do_not(self):
        for path in ("supabase/tests/a.txt", ".github/workflows/a.yml", "docs/x.sql"):
            self.assertTrue(self.problems("", path=path), path)
        self.assertTrue(self.problems("SUPABASE_URL", path="scripts/a.py"))
        for path in ("docs/a.md", "lib/a.test.ts"):
            self.assertEqual(self.problems("db.from('nope')", path=path), [])


class CiWorkflowExemptionTests(unittest.TestCase):
    """Thomas, 13.12.2026: reine CI-Workflow-Änderungen ohne Produktionsbezug."""
    import json as _json
    policy = _json.loads((merge_gate.DEFAULT_POLICY_PATH).read_text(encoding="utf-8"))["policies"][0]["schema_compat"]
    exemption = policy["ci_workflow_exemption"]
    schema = merge_gate.schema_compat.parse_schema(SQL)
    PLAIN = "name: x\non:\n  pull_request:\npermissions:\n  contents: read\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: pnpm exec vitest run lib/a.test.ts\n"

    def problems(self, path, old, new, exemption="default"):
        ex = self.exemption if exemption == "default" else exemption
        return merge_gate.schema_compat.check_changes(self.schema, [(path, old, new)], ["supabase/", ".github/"], ex)

    def test_plain_workflow_change_passes(self):
        new = self.PLAIN.replace("ubuntu-latest", "ubuntu-slim")
        self.assertEqual(self.problems(".github/workflows/a.yml", self.PLAIN, new), [])
        self.assertEqual(self.problems(".github/workflows/new.yaml", "", self.PLAIN), [])

    def test_without_exemption_workflows_stay_protected(self):
        self.assertTrue(self.problems(".github/workflows/a.yml", self.PLAIN, self.PLAIN + "#", exemption=None))

    def test_other_github_paths_stay_protected(self):
        for path in (".github/actions/x/action.yml", ".github/CODEOWNERS", ".github/workflows/sub/a.yml", ".github/dependabot.yml"):
            self.assertTrue(self.problems(path, "", "a: b\n"), path)

    def test_deletion_blocks(self):
        self.assertTrue(self.problems(".github/workflows/a.yml", self.PLAIN, ""))

    def test_production_relevance_blocks_old_or_new(self):
        bad = [
            "        env:\n          KEY: ${{ secrets.SUPABASE_SERVICE_ROLE_KEY }}\n",
            "  pull_request_target:\n",
            "permissions:\n  contents: write\n",
            "      - run: npx vercel deploy --prod\n",
            "      - run: supabase db push\n",
            "      - run: git push origin main\n",
            "      - run: gh pr merge 1\n",
            "    environment: production\n",
            "    runs-on: self-hosted\n",
        ]
        for snippet in bad:
            self.assertTrue(self.problems(".github/workflows/a.yml", self.PLAIN, self.PLAIN + snippet), snippet)
            self.assertTrue(self.problems(".github/workflows/a.yml", self.PLAIN + snippet, self.PLAIN.replace("latest", "slim") + snippet), "bisher: " + snippet)

    def test_local_test_database_is_not_production(self):
        local = self.PLAIN + "    services:\n      postgres:\n        image: postgres:17\n        env:\n          POSTGRES_PASSWORD: local_test_only\n      - run: supabase start\n"
        self.assertEqual(self.problems(".github/workflows/a.yml", self.PLAIN, local), [])

    def test_build_placeholders_are_not_production(self):
        env = "    env:\n      NEXT_PUBLIC_SUPABASE_URL: https://example.supabase.co\n      SUPABASE_SERVICE_ROLE_KEY: build-only-service-role-key\n      DB: postgresql://postgres:local@localhost:5432/t\n"
        self.assertEqual(self.problems(".github/workflows/a.yml", self.PLAIN, self.PLAIN + env), [])
        real = env.replace("example", "abcdefghijklmnopqrst")
        self.assertTrue(self.problems(".github/workflows/a.yml", self.PLAIN, self.PLAIN + real))
        remote = "      DB: postgresql://u:p@db.abcdefghijklmnopqrst.supabase.co:5432/postgres\n"
        self.assertTrue(self.problems(".github/workflows/a.yml", self.PLAIN, self.PLAIN + remote))

    def test_sql_and_supabase_paths_still_block(self):
        self.assertTrue(self.problems("supabase/migrations/1.sql", "", "create table x(id int);"))


class VercelNotNeededTests(unittest.TestCase):
    """Thomas, 13.12.2026: kein Vercel-Status nötig, wenn nichts zu bauen ist."""
    import json as _json
    rule = [r for r in _json.loads(merge_gate.DEFAULT_POLICY_PATH.read_text(encoding="utf-8"))["policies"][0]["required"] if r["id"] == "vercel"][0]["not_needed_if_only"]
    policy = {"mode": "fail-closed", "required": [{"id": "vercel", "source": "commit_status", "context": "Vercel", "not_needed_if_only": rule}]}

    def run_gate(self, files, statuses=()):
        return merge_gate.evaluate(self.policy, HEAD, {"sha": HEAD, "statuses": list(statuses)}, {"check_runs": []}, None, files)

    def test_ci_and_test_only_pr_passes_without_status(self):
        r = self.run_gate([".github/workflows/a.yml", "lib/x/a.test.ts", "docs/a.md", "vitest.config.mts"])
        self.assertTrue(r["allowed"]); self.assertEqual(r["details"][0]["state"], "not-needed")

    def test_code_or_config_needs_status(self):
        for f in ("lib/a.ts", "app/page.tsx", "package.json", "vercel.json", "next.config.ts", "lib/vitest.ts"):
            self.assertFalse(self.run_gate([".github/workflows/a.yml", f])["allowed"], f)

    def test_unknown_or_empty_file_list_needs_status(self):
        self.assertFalse(self.run_gate(None)["allowed"])
        self.assertFalse(self.run_gate([])["allowed"])

    def test_present_status_must_still_be_success(self):
        self.assertFalse(self.run_gate(["docs/a.md"], [{"context": "Vercel", "state": "failure"}])["allowed"])
        self.assertFalse(self.run_gate(["docs/a.md"], [{"context": "Vercel", "state": "pending"}])["allowed"])


class RepositoryArgumentTests(unittest.TestCase):
    """EXT-KRES-ECO-20261211-006: ungenaue Repo-Argumente dürfen das Gate nicht aufheben."""

    def test_full_name_resolves_and_keeps_policy(self):
        self.assertEqual(merge_gate.resolve_repository("thomaspeterkueper/noxiagame"), "thomaspeterkueper/noxiagame")
        self.assertIsNotNone(merge_gate.load_policy("thomaspeterkueper/noxiagame"))

    def test_short_name_resolves_to_registered_repository_with_policy(self):
        repo = merge_gate.resolve_repository("noxiagame")
        self.assertEqual(repo, "thomaspeterkueper/noxiagame")
        self.assertIsNotNone(merge_gate.load_policy(repo))

    def test_case_differences_do_not_drop_the_policy(self):
        self.assertEqual(merge_gate.resolve_repository("ThomasPeterKueper/NoxiaGame"), "thomaspeterkueper/noxiagame")
        self.assertIsNotNone(merge_gate.load_policy("ThomasPeterKueper/NoxiaGame"))

    def test_unknown_or_malformed_repository_is_not_resolved(self):
        for arg in ("noxia-game", "someone/noxiagame", "thomaspeterkueper/", "/noxiagame", "a/b/c", "", "  "):
            self.assertIsNone(merge_gate.resolve_repository(arg), arg)

    def test_unknown_repository_blocks_evaluate_pr_without_github_calls(self):
        original = merge_gate._run_json
        def fail(args):
            raise AssertionError("no GitHub call expected")
        merge_gate._run_json = fail
        try:
            r = merge_gate.evaluate_pr("noxia-game", "https://github.com/thomaspeterkueper/noxiagame/pull/1")
        finally:
            merge_gate._run_json = original
        self.assertFalse(r["allowed"]); self.assertEqual(r["reason"], "unknown-repository")

    def test_cli_short_name_is_gated_like_full_name(self):
        import io, contextlib
        calls = []
        original = merge_gate._run_json
        def fake(args):
            calls.append(args)
            raise merge_gate.MergeGateError("stop after resolution")
        merge_gate._run_json = fake
        argv = sys.argv
        try:
            sys.argv = ["merge_gate.py", "noxiagame", "1485"]
            with self.assertRaises(merge_gate.MergeGateError): merge_gate.main()
        finally:
            merge_gate._run_json = original; sys.argv = argv
        self.assertEqual(calls[0][:3], ["gh", "api", "repos/thomaspeterkueper/noxiagame/pulls/1485"])

    def test_cli_unknown_repository_returns_not_allowed(self):
        import io, contextlib
        argv = sys.argv; out = io.StringIO()
        try:
            sys.argv = ["merge_gate.py", "unbekannt", "1"]
            with contextlib.redirect_stdout(out): code = merge_gate.main()
        finally:
            sys.argv = argv
        self.assertEqual(code, 1)
        self.assertIn('"allowed": false', out.getvalue())
        self.assertIn("unknown-repository", out.getvalue())

    def test_registered_repository_without_policy_still_allowed_by_policy_lookup(self):
        repo = merge_gate.resolve_repository("kueper-ecosystem")
        self.assertEqual(repo, "thomaspeterkueper/kueper-ecosystem")
        self.assertIsNone(merge_gate.load_policy(repo))



class RequestOnlyPrTests(unittest.TestCase):
    """EXT-KRES-ECO-20261211-003: reine Request-PRs (neue Datei unter external-tasks/open/) in noxiagame
    passieren das Gate seit den Regeln vom 13.12.2026 ohne eigene Ausnahme: Vercel nicht nötig
    (Pfad external-tasks/), Supabase Preview skipped mit sauberer Ersatzprüfung. Regressionstest mit der
    echten noxiagame-Policy; jede Abweichung (Code, Migration, roter Check) blockiert weiter."""
    import schema_compat as _sc
    policy = merge_gate.load_policy("thomaspeterkueper/noxiagame")
    request = "external-tasks/open/EXT-KRES-NOXIA-20261211-001.md"

    def run_gate(self, files, conclusion="skipped", statuses=()):
        cfg = self.policy["schema_compat"]
        problems = self._sc.check_changes(self._sc.parse_schema([]), [(f, "", "# Request\n") for f in files], cfg["blocked_paths"], cfg.get("ci_workflow_exemption"))
        return merge_gate.evaluate(self.policy, HEAD, {"sha": HEAD, "statuses": list(statuses)}, checks(conclusion), lambda: problems, files)

    def test_request_only_pr_passes_without_vercel_status(self):
        r = self.run_gate([self.request])
        self.assertTrue(r["allowed"], r)
        self.assertEqual(r["details"][0]["state"], "not-needed")

    def test_mixed_or_protected_changes_still_block(self):
        for extra in ("lib/a.ts", "supabase/migrations/1_x.sql", ".github/CODEOWNERS", "package.json"):
            self.assertFalse(self.run_gate([self.request, extra])["allowed"], extra)

    def test_failed_supabase_check_or_vercel_status_still_blocks(self):
        self.assertFalse(self.run_gate([self.request], conclusion="failure")["allowed"])
        self.assertFalse(self.run_gate([self.request], statuses=[{"context": "Vercel", "state": "failure"}])["allowed"])


if __name__ == "__main__":
    unittest.main()
