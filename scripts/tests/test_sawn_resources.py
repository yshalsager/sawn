import importlib.util
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET


SCRIPT = Path(__file__).resolve().parents[1] / 'generate-sawn-res.py'
SPEC = importlib.util.spec_from_file_location('sawn_resources', SCRIPT)
RESOURCES = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RESOURCES)


class SawnResourcesTest(unittest.TestCase):
    def test_brands_visible_text_without_changing_markup_links_or_compatibility_ids(self):
        resource = ET.fromstring('''<string name="a">⁦WizeStream %1$s⁩ <b>وايز ستريم</b> @string/wizestream_title https://example.com/WizeStream</string>''')
        self.assertTrue(RESOURCES.rebrand(resource, arabic=True))
        self.assertEqual('⁨صَوْن %1$s⁩ ', resource.text)
        self.assertEqual('صَوْن', resource[0].text)
        self.assertEqual(' @string/wizestream_title https://example.com/WizeStream', resource[0].tail)
        for name in RESOURCES.EXCEPTIONS:
            self.assertFalse(RESOURCES.rebrand(ET.fromstring(f'<string name="{name}">WizeStream</string>'), False))

    def test_overlay_uses_fork_translation_and_flavor_label(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = {
                'main/values/strings.xml': '<string name="about">About WizeStream</string>',
                'main/values-ar/strings.xml': '<string name="about">WizeStream</string>',
                'fork/values-ar/extra.xml': '<string name="about">عن وايز ستريم</string>',
            }
            for path, text in sources.items():
                file = root / path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(f'<resources>{text}</resources>', encoding='utf-8')
            output = root / 'out'
            for build, label in [('debug', 'صَوْن (تصحيح)'), ('release', 'صَوْن'), ('nightly', 'صَوْن الليلي')]:
                RESOURCES.generate(root / 'main', root / 'fork', output, build)
                self.assertEqual('About Sawn', ET.parse(output / 'values/sawn_from_main_strings.xml').findtext('string'))
                self.assertEqual('عن صَوْن', ET.parse(output / 'values-ar/extra.xml').findtext('string'))
                self.assertEqual(label, ET.parse(output / 'values-ar/sawn_label.xml').findtext('string'))
                self.assertFalse((output / 'values-ar/sawn_from_main_strings.xml').exists())
