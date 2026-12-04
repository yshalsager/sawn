#!/usr/bin/env python3
"""Format Sawn tag notes or announce a published release to Telegram."""

import argparse
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

REPO = 'yshalsager/sawn'
ARABIC = '## العربية'
ENGLISH = '## English'
MAX_TEXT = 4096
APK_LABELS = (
    ('_arm64-v8a', 'معظم الهواتف (موصى به)'),
    ('_armeabi-v7a', 'هواتف ARM القديمة (٣٢ بت)'),
    ('', 'نسخة ARM الشاملة'),
    ('_x86_64', 'أجهزة x86_64'),
)


def format_notes(text):
    sections = {ENGLISH: [], ARABIC: []}
    for line in text.splitlines():
        if line.startswith('ar: '):
            section, line = ARABIC, line[4:]
        else:
            section = ENGLISH
        if line.strip():
            sections[section].append(f'- {line.strip()}')
    return '\n\n'.join(heading + '\n\n' + '\n'.join(lines)
                       for heading, lines in sections.items() if lines)


def changelog(body):
    sections = {ENGLISH: [], ARABIC: []}
    heading = None
    for line in body.splitlines():
        if line.startswith('## '):
            heading = line
        elif line.startswith('- ') and heading in sections:
            sections[heading].append(line[2:])
    return sections[ARABIC] or sections[ENGLISH]


def message(release, notes):
    tag = release['tagName']
    assets = {asset['name']: asset for asset in release['assets']}
    links = []
    for suffix, label in APK_LABELS:
        name = f'sawn_{tag}{suffix}.apk'
        asset = assets.get(name)
        if asset:
            url = html.escape(asset['url'])
            links.append(f'• <a href="{url}">{label}</a> · {round(asset["size"] / 1048576)} MB')
    if not links:
        sys.exit(f'{tag} has no Sawn APK assets.')
    head = f'<b>صَوْن · Sawn {html.escape(tag[1:])}</b>'
    tail = ('\n\n<b>التنزيل:</b>\n' + '\n'.join(links) +
            '\n\nيمكنك التحديث من داخل التطبيق أيضًا.\n'
            f'<a href="{html.escape(release["url"])}">صفحة الإصدار</a>')
    lines = [f'• {html.escape(note)}' for note in notes]
    while lines:
        items = lines + (['• …'] if len(lines) < len(notes) else [])
        text = head + '\n\n<b>الجديد:</b>\n' + '\n'.join(items) + tail
        if len(text) <= MAX_TEXT:
            return text
        lines.pop()
    return head + tail


def post(token, chat, text):
    data = json.dumps({'chat_id': chat, 'text': text, 'parse_mode': 'HTML',
                       'link_preview_options': {'is_disabled': True}}).encode()
    request = urllib.request.Request(f'https://api.telegram.org/bot{token}/sendMessage',
                                     data=data, headers={'Content-Type': 'application/json'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                if not json.load(response)['ok']:
                    sys.exit('Telegram rejected the message.')
                return
        except urllib.error.HTTPError as error:
            sys.exit(f'Telegram rejected the message (HTTP {error.code}: {error.read().decode(errors="replace")[:300]}).')
        except OSError as error:
            reason = getattr(error, 'reason', error)
            print(f'Could not reach Telegram (attempt {attempt + 1}): {type(reason).__name__}: {reason}', file=sys.stderr)
    sys.exit('Could not connect to Telegram.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag', nargs='?', help='Published Sawn release tag')
    parser.add_argument('--format-notes', action='store_true', help='Read tag notes from stdin')
    parser.add_argument('--dry-run', action='store_true', help='Print the announcement, without posting')
    args = parser.parse_args()
    if args.format_notes:
        print(format_notes(sys.stdin.read()))
        return
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()
    chat = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    if not args.dry_run and not (token and chat):
        print('Telegram token or chat ID missing; nothing posted.')
        return
    if not args.tag or not re.fullmatch(r'v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)-sawn\.[1-9][0-9]?', args.tag):
        parser.error('expected vX.Y.Z-sawn.N (N=1..99)')
    release = json.loads(subprocess.check_output([
        'gh', 'release', 'view', args.tag, '--repo', os.environ.get('GH_REPO', REPO),
        '--json', 'tagName,url,isDraft,isPrerelease,assets,body',
    ]))
    if release['isDraft'] or release['isPrerelease']:
        sys.exit('Only published, stable Sawn releases can be announced.')
    text = message(release, changelog(release['body']))
    if args.dry_run:
        print(text)
    else:
        post(token, chat, text)
        print(f'Announced {args.tag} on Telegram.')


if __name__ == '__main__':
    main()
