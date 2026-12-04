"""Build the Firefox and Chrome packages from the same source.

    python tools/build.py

Writes:
  dist/firefox.zip   the add-on exactly as it is in the repo (same files as `web-ext build`)
  dist/chrome.zip    the Chrome Web Store package
  dist/chrome/       the same Chrome files unpacked, for chrome://extensions > Load unpacked

The Chrome copy differs only in manifest.json (no Firefox-only keys, PNG icons, which Chrome
needs instead of SVG) and carries the PNG icons from icons/. The code is shared: settings.js
starts with `globalThis.browser ??= chrome`, so the same `browser.*` calls work in both.
Standard library only, no npm packages.
"""
import json
import pathlib
import shutil
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'

# Never packaged (same list as web-ext-config.mjs plus web-ext's own defaults).
SKIP_DIRS = {'.git', 'node_modules', 'web-ext-artifacts', 'dist', 'tools', 'screenshots', 'icons'}
SKIP_FILES = {'web-ext-config.mjs', '.gitignore'}
SKIP_SUFFIXES = {'.md', '.zip', '.xpi', '.diff'}

# Chrome refuses a manifest description over 132 characters; Firefox's is longer.
CHROME_DESCRIPTION = 'Fast dark mode for Google Docs, Sheets, Slides, Forms and Gmail emails, plus hiding Gemini and the side panel. Unofficial.'

PNG_ICONS = {'16': 'icons/icon-16.png', '32': 'icons/icon-32.png',
             '48': 'icons/icon-48.png', '128': 'icons/icon-128.png'}


def source_files():
    out = []
    for p in sorted(ROOT.rglob('*')):
        rel = p.relative_to(ROOT)
        if p.is_dir() or rel.parts[0] in SKIP_DIRS or any(part.startswith('.') for part in rel.parts):
            continue
        if rel.name in SKIP_FILES or p.suffix.lower() in SKIP_SUFFIXES:
            continue
        out.append(rel)
    return out


def chrome_manifest(m):
    m = json.loads(json.dumps(m))
    m.pop('browser_specific_settings', None)
    m['description'] = CHROME_DESCRIPTION
    assert len(CHROME_DESCRIPTION) <= 132, len(CHROME_DESCRIPTION)
    m['icons'] = PNG_ICONS
    if 'action' in m:
        m['action']['default_icon'] = PNG_ICONS
    bg = m.get('background')
    if bg and 'scripts' in bg:
        # Chrome MV3 runs the background as one service worker; background-sw.js loads the scripts.
        m['background'] = {'service_worker': 'background-sw.js'}
    return m


def write_zip(path, entries):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            z.writestr(name, data)


def main():
    manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
    files = source_files()
    DIST.mkdir(exist_ok=True)

    ff = [(f.as_posix(), (ROOT / f).read_bytes()) for f in files if f.as_posix() != 'background-sw.js']
    write_zip(DIST / 'firefox.zip', ff)

    cm = chrome_manifest(manifest)
    cr = [(n, d) for n, d in ff if n != 'manifest.json']
    cr.append(('manifest.json', (json.dumps(cm, indent=2) + '\n').encode()))
    for rel in PNG_ICONS.values():
        cr.append((rel, (ROOT / rel).read_bytes()))
    if 'service_worker' in cm.get('background', {}):
        cr.append(('background-sw.js', (ROOT / 'background-sw.js').read_bytes()))
    cr.sort()
    write_zip(DIST / 'chrome.zip', cr)

    unpacked = DIST / 'chrome'
    shutil.rmtree(unpacked, ignore_errors=True)
    for name, data in cr:
        (unpacked / name).parent.mkdir(parents=True, exist_ok=True)
        (unpacked / name).write_bytes(data)

    print(f"version {manifest['version']}: dist/firefox.zip ({len(ff)} files), dist/chrome.zip ({len(cr)} files)")


if __name__ == '__main__':
    main()
