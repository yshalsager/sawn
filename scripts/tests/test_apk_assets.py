"""Exercise AGP output selection, ABI verification, and reproducibility of every split."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("apk_assets", SCRIPTS / "prepare-apk-assets.py")
ASSETS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ASSETS)


def element(abi, filename=None):
    return {
        "filters": [{"filterType": "ABI", "value": abi}] if abi else [],
        "outputFile": filename or f"app-{abi or 'universal'}.apk",
        "versionCode": 105500001,
        "versionName": "1.59.0-sawn.1",
    }


class ApkAssetsTest(unittest.TestCase):
    def test_release_workflow_accepts_only_numbered_sawn_versions(self):
        workflow = (SCRIPTS.parent / ".github/workflows/release.yml").read_text()
        validation = next(line.strip() for line in workflow.splitlines()
                          if line.strip().startswith('if [[ ! "$VERSION_NAME" =~'))
        for version, valid in [("1.59.0-sawn.1", True), ("1.59.0-sawn.99", True),
                               ("1.59.0", False), ("1.59.0-sawn.0", False),
                               ("1.59.0-sawn.100", False), ("1.59.0-musicless.1", False),
                               ("1.59.0-sawn.1-nightly.test", False)]:
            with self.subTest(version=version):
                result = subprocess.run(["bash", "-c", validation + "\nexit 1\nfi"],
                                        env={**os.environ, "VERSION_NAME": version})
                self.assertEqual(0 if valid else 1, result.returncode)

    def test_arm_metadata_selects_all_outputs_regardless_of_order(self):
        entries = [element("armeabi-v7a"), element(""), element("arm64-v8a")]
        self.assertEqual({entry["filters"][0]["value"] if entry["filters"] else "": entry["outputFile"]
                          for entry in entries}, ASSETS.select_outputs({"elements": entries}, "arm"))

    def test_x86_single_output_can_have_no_filter(self):
        self.assertEqual({"x86_64": "app-universal.apk"},
                         ASSETS.select_outputs({"elements": [element("")]}, "x86_64"))
        self.assertEqual({"x86_64": "app-x86_64.apk"},
                         ASSETS.select_outputs({"elements": [element("x86_64")]}, "x86_64"))

    def test_reject_missing_duplicate_unexpected_unsafe_or_mixed_version_outputs(self):
        valid = [element(""), element("arm64-v8a"), element("armeabi-v7a")]
        for entries in [valid[:2], valid + [element("")], valid + [element("x86_64")],
                        [element("", "../outside.apk"), *valid[1:]],
                        [{**valid[0], "versionCode": 1}, *valid[1:]]]:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                ASSETS.select_outputs({"elements": entries}, "arm")

    def test_preparation_verifies_every_output_and_rejects_non_arm_universal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            entries = [element(""), element("arm64-v8a"), element("armeabi-v7a")]
            metadata = root / "output-metadata.json"
            metadata.write_text(json.dumps({"elements": entries}))
            for entry in entries:
                abis = [entry["filters"][0]["value"]] if entry["filters"] else sorted(ASSETS.ARM_ABIS)
                with zipfile.ZipFile(root / entry["outputFile"], "w") as apk:
                    for abi in abis:
                        apk.writestr(f"lib/{abi}/fixture.so", b"fixture")
            command = ["python3", str(SCRIPTS / "prepare-apk-assets.py"), str(metadata),
                       str(root / "dist"), "sawn_v1.59.0-sawn.1", "arm"]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual({"sawn_v1.59.0-sawn.1.apk",
                              "sawn_v1.59.0-sawn.1_arm64-v8a.apk",
                              "sawn_v1.59.0-sawn.1_armeabi-v7a.apk"},
                             {path.name for path in (root / "dist").glob("*.apk")})
            with zipfile.ZipFile(root / entries[0]["outputFile"], "a") as apk:
                apk.writestr("lib/x86_64/fixture.so", b"unexpected")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(0, result.returncode)
            self.assertIn("ABIs do not match", result.stderr)

    def test_reproducibility_compares_each_split_and_preserves_failures(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "scripts").mkdir()
            for name in ("reproducible-build.sh", "prepare-apk-assets.py"):
                shutil.copyfile(SCRIPTS / name, root / "scripts" / name)
            verifier = root / "scripts/verify-apk-abis.sh"
            verifier.write_text('#!/bin/sh\ntest -s "$1"\n')
            verifier.chmod(0o755)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "-c", "user.name=Test", "-c",
                            "user.email=test@example.invalid", "commit", "--allow-empty", "-qm", "Fixture"], check=True)
            gradlew = root / "gradlew"
            gradlew.write_text('''#!/usr/bin/env python3
import json, os
from pathlib import Path
output = Path("app/build/outputs/apk/release")
output.mkdir(parents=True, exist_ok=True)
elements = []
for abi in ("", "arm64-v8a", "armeabi-v7a"):
    filename = f"app-{abi or 'universal'}.apk"
    content = abi
    if os.environ.get("CHANGE_SPLIT") and os.environ["CHANGE_SPLIT"] == abi and "hashCode=3" in os.environ["JAVA_TOOL_OPTIONS"]:
        content += "different"
    (output / filename).write_text(content or "universal")
    elements.append({"filters": [{"filterType": "ABI", "value": abi}] if abi else [],
                     "outputFile": filename, "versionCode": 1, "versionName": "1.0.0"})
(output / "output-metadata.json").write_text(json.dumps({"elements": elements}))
''')
            gradlew.chmod(0o755)
            for changed in ("", "arm64-v8a", "armeabi-v7a"):
                destination = root / f"result-{changed or 'matching'}"
                result = subprocess.run(["bash", "scripts/reproducible-build.sh", "--verify", "--output-dir", str(destination)],
                                        cwd=root, env={**os.environ, "CHANGE_SPLIT": changed}, capture_output=True, text=True)
                self.assertEqual(1 if changed else 0, result.returncode, result.stdout + result.stderr)
                if changed:
                    self.assertTrue((destination / "first/SHA256SUMS").exists())
                    self.assertIn("Non-reproducible", result.stderr)
                else:
                    self.assertEqual(3, len(list(destination.glob("*.apk"))))
                    self.assertEqual(3, len((destination / "SHA256SUMS").read_text().splitlines()))


if __name__ == "__main__":
    unittest.main()
