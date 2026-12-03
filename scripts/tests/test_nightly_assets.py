"""Keep all split download counts and never apply nightly retention to stable releases."""

import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(shutil.which("jq"), "jq is required by the nightly scripts")
class NightlyAssetsTest(unittest.TestCase):
    def releases(self):
        names = ["sawn_v1.59.0-sawn.1-nightly.test.apk",
                 "sawn_v1.59.0-sawn.1-nightly.test_arm64-v8a.apk",
                 "sawn_v1.59.0-sawn.1-nightly.test_armeabi-v7a.apk",
                 "sawn_v1.59.0-sawn.1-nightly.test_x86_64.apk"]
        return [{"id": 99, "tag_name": "v1.59.0-sawn.1", "published_at": "2026-01-01", "assets": [
                    {"id": 99, "name": "stable.apk", "download_count": 99}]},
                {"id": 1, "tag_name": "nightly-old", "published_at": "2026-01-02", "assets": [
                    {"id": i + 1, "name": name, "download_count": 10 + i}
                    for i, name in enumerate(names)]},
                {"id": 2, "tag_name": "nightly-current", "published_at": "2026-01-03", "assets": []}]

    def test_retention_leaves_stable_releases_alone(self):
        workflow = (ROOT / ".github/workflows/nightly.yml").read_text()
        expression = workflow.split("'add\n", 1)[1].split("' \\", 1)[0]
        result = subprocess.run(["jq", "-s", "-r", "--arg", "current_tag", "nightly-current",
                                 "--argjson", "keep", "1", "add\n" + expression],
                                input=json.dumps(self.releases()), text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("1\tnightly-old\n", result.stdout)

    def test_archive_keeps_every_split_and_previous_counts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = {"schemaVersion": 1, "assets": {"50": {"name": "legacy.apk", "downloads": 5}}}
            (root / "response.json").write_text(json.dumps({
                "sha": "saved-sha", "content": base64.b64encode(json.dumps(archive).encode()).decode()}))
            gh = root / "gh"
            gh.write_text('''#!/usr/bin/env python3
import os, shutil, sys
from pathlib import Path
root = Path(os.environ["FIXTURE_ROOT"])
if "--input" in sys.argv:
    shutil.copyfile(sys.argv[sys.argv.index("--input") + 1], root / "request.json")
else:
    print((root / "response.json").read_text())
''')
            gh.chmod(0o755)
            releases = root / "releases.json"
            releases.write_text(json.dumps(self.releases()))
            result = subprocess.run(["bash", str(ROOT / "scripts/archive-nightly-downloads.sh"), str(releases)],
                                    env={**os.environ, "PATH": f"{root}:{os.environ['PATH']}",
                                         "FIXTURE_ROOT": str(root), "NIGHTLY_REPOSITORY": "test/fixture"},
                                    text=True, capture_output=True)
            self.assertEqual(0, result.returncode, result.stderr)
            request = json.loads((root / "request.json").read_text())
            self.assertEqual("saved-sha", request["sha"])
            saved = json.loads(base64.b64decode(request["content"]))["assets"]
            self.assertEqual({"1", "2", "3", "4", "50"}, saved.keys())
            self.assertEqual(13, saved["4"]["downloads"])
            self.assertEqual(5, saved["50"]["downloads"])


if __name__ == "__main__":
    unittest.main()
