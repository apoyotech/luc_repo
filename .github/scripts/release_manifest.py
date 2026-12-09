#!/usr/bin/env python3
"""Builds luc_kodi_update.json from the zip of a luc_kodi release.

    release_manifest.py <zip> <tag> <date> <out_release.json> <out_root.json>

Two manifests with the same content and one difference, the "zip" field:
  - the release one (an asset of the release) names the zip bare; the updater of
    2.0.50 and later reads it as an asset of that same release;
  - the root one (luc_kodi_update.json on main) gives the full address of the zip,
    for the updater of 2.0.49 and older, which reads only the root.
Version, sha256 and size come from the zip itself, so they always match what
was uploaded. The changelog is the first section of its changelog.txt.
Stops with an error (and writes nothing) when the zip is not a luc_kodi build or
its version is not the one of the tag.
"""
import hashlib, json, os, re, sys, zipfile

ADDON = 'plugin.video.luc_kodi'
REPO = 'apoyotech/luc_repo'


def fail(msg):
    print('::error::' + msg)
    sys.exit(1)


def main(zip_path, tag, date, out_release, out_root):
    name = os.path.basename(zip_path)
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        tops = sorted({n.split('/', 1)[0] for n in names if '/' in n})
        top = next((t for t in tops if t + '/addon.xml' in names), None)
        if not top: fail('%s has no folder with an addon.xml' % name)
        head = z.read(top + '/addon.xml').decode('utf-8', 'replace')[:3000]
        m = re.search(r'<addon\b[^>]*?\bid="([^"]+)"[^>]*?\bversion="([^"]+)"', head)
        if not m or m.group(1) != ADDON: fail('%s is not %s' % (name, ADDON))
        version = m.group(2)
        if top + '/luc_kodi.py' not in names: fail('%s has no luc_kodi.py' % name)
        changelog = ''
        if top + '/changelog.txt' in names:
            text = z.read(top + '/changelog.txt').decode('utf-8', 'replace').replace('\r\n', '\n')
            parts = re.split(r'\n(?=\[B\]\[COLOR [0-9a-fA-F]{8}\]Version )', text, maxsplit=1)
            changelog = parts[0].strip()
    if tag.lstrip('vV') != version:
        fail('the tag %s does not match the version %s inside %s' % (tag, version, name))
    if name != '%s-%s.zip' % (ADDON, version):
        fail('the zip must be named %s-%s.zip, not %s' % (ADDON, version, name))
    digest = hashlib.sha256()
    with open(zip_path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''): digest.update(chunk)
    base = {'addon': ADDON, 'version': version, 'zip': name, 'sha256': digest.hexdigest(),
            'size': os.path.getsize(zip_path), 'published': date, 'changelog': changelog}
    root = dict(base, zip='https://github.com/%s/releases/download/%s/%s' % (REPO, tag, name))
    for path, data in ((out_release, base), (out_root, root)):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n')
    print('%s %s  sha256 %s  %d bytes' % (ADDON, version, base['sha256'], base['size']))


if __name__ == '__main__':
    if len(sys.argv) != 6: fail(__doc__.strip().splitlines()[2].strip())
    main(*sys.argv[1:])
