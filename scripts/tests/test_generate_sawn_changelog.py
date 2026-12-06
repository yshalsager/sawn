"""Exercise Sawn's localized asset generation and release guard commands."""

import importlib.util
import io
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "generate-sawn-changelog.py"
SPEC = importlib.util.spec_from_file_location("generate_sawn_changelog", SCRIPT)
CHANGELOG = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHANGELOG)

NOTES = """# Sawn release notes

## 1.62.0-sawn.1 (`106200001`) — 2026-12-06

English <fix> & more.
ar: إصلاح

## 1.60.0-sawn.2 (`106000002`) — 2026-12-05

ar: إصلاح بعض الأخطاء

## 1.60.0-sawn.1 (`106000001`) — 2026-12-04

First release.
"""


class SawnChangelogTest(unittest.TestCase):
    def test_localizes_and_falls_back_in_both_directions(self):
        releases = CHANGELOG.parse(NOTES)
        arabic = CHANGELOG.render(releases, "ar")
        english = CHANGELOG.render(releases, "en")
        self.assertIn('<html lang="ar" dir="rtl">', arabic)
        self.assertIn("تصفّح الإصدارات", arabic)
        self.assertIn("<li dir=\"auto\">إصلاح</li>", arabic)
        self.assertNotIn("English", arabic)
        self.assertIn("First release.", arabic)
        self.assertIn('<html lang="en" dir="ltr">', english)
        self.assertIn("English &lt;fix&gt; &amp; more.", english)
        self.assertIn("إصلاح بعض الأخطاء", english)
        self.assertNotIn("ar: ", english)
        self.assertIn('data-version="1.62.0-sawn.1" data-version-code="106200001"', english)
        self.assertLess(english.index('data-version="1.62'), english.index('data-version="1.60'))

    def test_rejects_bad_codes_and_empty_releases(self):
        with self.assertRaisesRegex(ValueError, "Expected version code"):
            CHANGELOG.parse(NOTES.replace("106200001", "106200000"))
        with self.assertRaisesRegex(ValueError, "Every release must have notes"):
            CHANGELOG.parse(NOTES.replace("First release.", ""))

    def test_tag_message_and_asset_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "changelog.md"
            source.write_text(NOTES, encoding="utf-8")
            with patch.multiple(CHANGELOG, ROOT=root, SOURCE=source, ASSETS=root / "assets"):
                self.assertEqual("English <fix> & more.\nar: إصلاح\n", self.run_main("--tag-message", "1.62.0-sawn.1"))
                self.assertEqual("ar: إصلاح بعض الأخطاء\n", self.run_main("--tag-message", "1.60.0-sawn.2"))
                self.assert_fails("Add release notes", "--tag-message", "1.62.0-sawn.2")
                self.run_main()
                self.run_main("--check")
                (CHANGELOG.ASSETS / "sawn-changelog-ar.html").write_text("stale", encoding="utf-8")
                self.assert_fails("sawn-changelog-ar.html is stale", "--check")

    def run_main(self, *args):
        with patch("sys.argv", [str(SCRIPT), *args]), redirect_stdout(io.StringIO()) as output:
            CHANGELOG.main()
        return output.getvalue()

    def assert_fails(self, message, *args):
        with redirect_stderr(io.StringIO()) as errors, self.assertRaises(SystemExit) as failure:
            self.run_main(*args)
        self.assertEqual(2, failure.exception.code)
        self.assertIn(message, errors.getvalue())
