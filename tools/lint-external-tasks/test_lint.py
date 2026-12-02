"""Tests für den External-Task-Linter (ECO-ARC-0006, Ergänzung ECO-OPS vom 02.12.2026)."""
import importlib.util
import pathlib
import tempfile
import unittest

MODULE_PATH = pathlib.Path(__file__).with_name("lint.py")
spec = importlib.util.spec_from_file_location("lint_external_tasks", MODULE_PATH)
lint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint)

OPS = """---
id: {id}
title: Beispiel
status: open
created: 2026-12-02
requested_by: T.P.K.
priority: low
---

# {id}

## Anlass

Beispiel.

## Gewünschte Änderung

Beispiel.
"""

EXT = """---
id: {id}
title: Beispiel
status: open
source: {source}
target: {target}
created: 2026-12-02
requested_by: T.P.K.
---

## Anlass
## Gewünschte Änderung
## Begründung
## Betroffene Repositories
## Erwartetes Ergebnis
"""


class LintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_ops_task_is_accepted(self):
        path = self.write("ECO-OPS-governance-sweep.md", OPS.format(id="ECO-OPS-governance-sweep"))
        self.assertEqual(lint.lint_file(path), [])

    def test_ops_task_id_must_match_filename(self):
        path = self.write("ECO-OPS-a.md", OPS.format(id="ECO-OPS-b"))
        self.assertTrue(any("Dateiname" in e for e in lint.lint_file(path)))

    def test_ops_task_needs_frontmatter_and_sections(self):
        path = self.write("ECO-OPS-x.md", "# ECO-OPS-x\n")
        self.assertTrue(lint.lint_file(path))
        text = OPS.format(id="ECO-OPS-y").replace("## Gewünschte Änderung", "## Sonstiges")
        path = self.write("ECO-OPS-y.md", text)
        self.assertIn("Pflicht-Sektion fehlt: ## Gewünschte Änderung", lint.lint_file(path))

    def test_ops_task_rejects_unknown_codes(self):
        text = OPS.format(id="ECO-OPS-z").replace("priority: low", "priority: low\ntarget: XYZ")
        path = self.write("ECO-OPS-z.md", text)
        self.assertIn("target ungueltig: XYZ", lint.lint_file(path))

    def test_canonical_task_still_requires_source_not_target(self):
        path = self.write("EXT-ECO-ECO-20261202-001.md",
                          EXT.format(id="EXT-ECO-ECO-20261202-001", source="ECO", target="ECO"))
        self.assertIn("source und target duerfen nicht gleich sein.", lint.lint_file(path))

    def test_canonical_task_is_accepted(self):
        path = self.write("EXT-KG-ECO-20261202-001.md",
                          EXT.format(id="EXT-KG-ECO-20261202-001", source="KG", target="ECO"))
        self.assertEqual(lint.lint_file(path), [])


if __name__ == "__main__":
    unittest.main()
