import unittest
from unittest.mock import patch

import sawn_telegram as sawn


class ReleaseNotesTest(unittest.TestCase):
    def test_bilingual_notes_and_abi_links(self):
        tag = 'v1.60.0-sawn.2'
        prefix = f'sawn_{tag}'
        base_url = f'https://github.com/yshalsager/sawn/releases/download/{tag}'
        release = {
            'tagName': tag,
            'url': 'https://github.com/yshalsager/sawn/releases/tag/' + tag,
            'assets': [
                {'name': name, 'url': f'{base_url}/{name}', 'size': 1048576}
                for name in (prefix + '.apk', prefix + '_arm64-v8a.apk',
                             prefix + '_armeabi-v7a.apk', prefix + '_x86_64.apk',
                             'SHA256SUMS', 'unrelated_arm64-v8a.apk')
            ],
        }
        body = sawn.format_notes('Improve coverage\n\nar: إصلاح < &\nar: تحسين آخر\n')
        self.assertIn('## English\n\n- Improve coverage', body)
        self.assertIn('## العربية\n\n- إصلاح < &\n- تحسين آخر', body)
        text = sawn.message(release, sawn.changelog(body))
        self.assertIn('إصلاح &lt; &amp;', text)
        self.assertNotIn('Improve coverage', text)
        for suffix in ('', '_arm64-v8a', '_armeabi-v7a', '_x86_64'):
            self.assertIn(f'{base_url}/{prefix}{suffix}.apk', text)
        self.assertNotIn('unrelated', text)
        self.assertNotIn('SHA256SUMS', text)
        self.assertEqual(sawn.changelog(sawn.format_notes('English only')), ['English only'])
        truncated = sawn.message(release, ['إصلاح'] + ['x' * 4096])
        self.assertIn('• …', truncated)
        self.assertLessEqual(len(truncated), 4096)

    def test_no_tokens_is_offline(self):
        with patch.dict('os.environ', {}, clear=True), patch('sys.argv', ['tool', 'v1.60.0-sawn.2']), \
             patch.object(sawn.subprocess, 'check_output') as gh, patch('builtins.print'):
            sawn.main()
        gh.assert_not_called()


if __name__ == '__main__':
    unittest.main()
