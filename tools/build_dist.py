"""Bangun dist/ (artefak deploy): index.html, sw.js, manifest.webmanifest, icons/.

Dipanggil dari tools/build_data.py setelah index.html dibuat; bisa juga sendiri:
  python3 tools/build_dist.py   (memakai index.html di root)
Versi service worker = hash isi index.html + manifest + ikon + sw.js template.
"""
import hashlib
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(ROOT, 'dist')
ICONS = os.path.join(ROOT, 'assets', 'icons')

MANIFEST = {
    'name': 'Renshū',
    'short_name': 'Renshū',
    'description': 'Latihan membaca dan menulis kana serta kosakata JLPT N5',
    'lang': 'id',
    'dir': 'ltr',
    'start_url': './',
    'scope': './',
    'display': 'standalone',
    'orientation': 'any',
    'background_color': '#f7f4ee',
    'theme_color': '#f7f4ee',
    'icons': [
        {'src': 'icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
        {'src': 'icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
        {'src': 'icons/icon-maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
    ],
}


def build(html):
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(os.path.join(DIST, 'icons'))
    files = {'index.html': html.encode('utf-8'),
             'manifest.webmanifest': (json.dumps(MANIFEST, ensure_ascii=False, indent=2) + '\n').encode('utf-8')}
    for name in sorted(os.listdir(ICONS)):
        if name.endswith('.png'):
            with open(os.path.join(ICONS, name), 'rb') as f:
                files['icons/' + name] = f.read()
    # Safari mencari /apple-touch-icon.png di root
    files['apple-touch-icon.png'] = files['icons/apple-touch-icon-180.png']
    with open(os.path.join(ROOT, 'src', 'sw.js'), encoding='utf-8') as f:
        sw_tpl = f.read()
    h = hashlib.sha256()
    for name in sorted(files):
        h.update(name.encode() + b'\0' + files[name] + b'\0')
    h.update(sw_tpl.encode('utf-8'))
    version = h.hexdigest()[:12]
    shell = ['./index.html', './manifest.webmanifest'] + ['./' + n for n in sorted(files) if n.startswith('icons/')]
    sw = sw_tpl.replace('__VERSION__', version).replace('__SHELL__', json.dumps(shell))
    files['sw.js'] = sw.encode('utf-8')
    for name, data in files.items():
        with open(os.path.join(DIST, name), 'wb') as f:
            f.write(data)
    print(f'dist/: {len(files)} file, versi sw {version}')
    return version


if __name__ == '__main__':
    with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as f:
        build(f.read())
