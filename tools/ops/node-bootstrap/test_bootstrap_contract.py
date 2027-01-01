import json
import pathlib
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent

class BootstrapContract(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))

    def test_no_package_or_enrollment_ready(self):
        self.assertTrue(all(item["ready"] is False for item in self.manifest["packages"]))
        self.assertFalse(self.manifest["enrollment"]["network_provisioning"])
        self.assertFalse(self.manifest["enrollment"]["production_worker"])
        self.assertFalse(self.manifest["enrollment"]["include_credentials"])

    def test_manual_disk_and_no_autologon(self):
        self.assertEqual(self.manifest["os"]["disk_selection"], "manual")
        self.assertFalse(self.manifest["os"]["auto_logon"])
        self.assertRegex(self.manifest["os"]["source_sha256"], r"^[a-f0-9]{64}$")
        evidence = self.manifest["os"]["media_evidence"]
        self.assertEqual(evidence["verified_base_files"], 1064)
        self.assertEqual(evidence["verified_split_files"], 3)
        self.assertEqual(evidence["edition_id"], "Professional")
        self.assertFalse(evidence["boot_test_passed"])
        self.assertFalse(evidence["answer_file_present"])

    def test_roles_and_artifact_checksums(self):
        roles = self.manifest["roles"]
        for item in self.manifest["packages"]:
            self.assertTrue(set(item["roles"]) <= set(roles))
            if item["artifact_sha256"] is not None:
                self.assertRegex(item["artifact_sha256"], r"^[a-f0-9]{64}$")
        self.assertEqual(len({item["id"] for item in self.manifest["packages"]}), len(self.manifest["packages"]))

    def test_xml_only_allows_locale_settings(self):
        root = ET.parse(ROOT / "Autounattend.de-DE.template.xml").getroot()
        tags = {node.tag.rsplit("}", 1)[-1] for node in root.iter()}
        self.assertEqual(tags, {"unattend", "settings", "component", "SetupUILanguage", "UILanguage", "InputLocale", "SystemLocale", "UserLocale"})
        self.assertEqual([x.attrib["pass"] for x in root], ["windowsPE"])

    def test_preflight_has_no_production_ready_path(self):
        script = (ROOT / "Invoke-NodePreflight.ps1").read_text(encoding="utf-8")
        self.assertIn("production_ready = $false", script)
        self.assertIn("quarantine-review-required", script)
        for word in ("Invoke-WebRequest", "Install-Package", "New-Item", "Set-Item", "Set-ExecutionPolicy", "Restart-Computer", "Register-ScheduledTask", "Clear-Disk"):
            self.assertNotIn(word, script)

if __name__ == "__main__":
    unittest.main()
