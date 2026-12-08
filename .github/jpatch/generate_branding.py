"""Generate font-free JPatch artwork. Python stdlib + Windows System.Drawing only.

Run from repository root. geometry.json is the editable master geometry; all
formats share its cubic curves, including the original Lottie animation.
"""
import hashlib
import json
import base64
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'docs/branding'
RES = ROOT / 'patches/src/main/resources'
JAVA = ROOT / 'extensions/shared/library/src/main/java/app/morphe/extension/shared/settings/preference/about'
G = json.loads((ART / 'geometry.json').read_text())
OUTPUTS = []
JOBS = []


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding='utf-8', newline='\n')
    OUTPUTS.append(path)


def segments(path, scale=1, x=0, y=0):
    result = []
    for op, values in re.findall(r'([MLCZ])([^MLCZ]*)', path):
        numbers = [float(v) for v in values.split()]
        result.append({'op': op, 'values': [round(v * scale + (x if i % 2 == 0 else y), 4) for i, v in enumerate(numbers)]})
    return result


def shape(path, color, scale=1, x=0, y=0):
    return {'color': color, 'segments': segments(path, scale, x, y)}


def rectangle(w, h, color, x=0, y=0):
    return shape(f'M0 0 L{w} 0 L{w} {h} L0 {h} Z', color, x=x, y=y)


def lettering(width, x, y, compact=False, mono=None):
    scale = width / (580 if compact else G['width'])
    return [shape(l['path'], mono or (G['red'] if i == 0 else '#FFFFFF'), scale, x, y)
            for i, l in enumerate(G['letters'][:2] if compact else G['letters'])]


def pathdata(s):
    return ' '.join(v['op'] + ' '.join(f'{n:g}' for n in v['values']) for v in s['segments'])


def svg(w, h, shapes):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="JPatch">' + ''.join(
        f'<path fill="{s["color"]}" fill-rule="evenodd" d="{pathdata(s)}"/>' for s in shapes) + '</svg>\n'


def png(path, w, h, shapes):
    path.parent.mkdir(parents=True, exist_ok=True)
    background = shapes[0]['color'] if shapes and shapes[0] == rectangle(w, h, shapes[0]['color']) else None
    JOBS.append({'path': str(path), 'width': w, 'height': h, 'shapes': shapes, 'background': background})
    OUTPUTS.append(path)


def vector(path, size, viewport, shapes, height=None):
    write(path, '<?xml version="1.0" encoding="utf-8"?>\n'
          f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="{size}dp" android:height="{height or size}dp" android:viewportWidth="{viewport}" android:viewportHeight="{height or viewport}">\n' + ''.join(
              f'    <path android:fillColor="{s["color"]}" android:fillType="evenOdd" android:pathData="{pathdata(s)}"/>\n' for s in shapes) + '</vector>\n')


def lottie_paths(s):
    paths = []
    vertices, ins, outs = [], [], []
    for seg in s['segments']:
        op, v = seg['op'], seg['values']
        if op == 'M':
            vertices, ins, outs = [v], [[0, 0]], [[0, 0]]
        elif op == 'L':
            vertices.append(v); ins.append([0, 0]); outs.append([0, 0])
        elif op == 'C':
            outs[-1] = [round(v[i] - vertices[-1][i], 4) for i in range(2)]
            vertices.append(v[4:]); ins.append([round(v[i + 2] - v[i + 4], 4) for i in range(2)]); outs.append([0, 0])
        elif op == 'Z':
            paths.append({'ty': 'sh', 'ks': {'a': 0, 'k': {'c': True, 'v': vertices, 'i': ins, 'o': outs}}})
    return paths


def animation():
    shapes = [rectangle(392, 96, '#000000', 20, 168)] + lettering(352, 40, 187.65)
    layers = []
    for i, s in enumerate(shapes):
        delay = 0 if i == 0 else 2 + i * 2
        def tween(start, end):
            return {'a': 1, 'k': [{'t': delay, 's': start, 'e': end, 'i': {'x': [0.2], 'y': [1]}, 'o': {'x': [0.2], 'y': [0]}}, {'t': delay + 24, 's': end}]}
        color = [int(s['color'][n:n+2], 16) / 255 for n in (1, 3, 5)] + [1]
        layers.append({'ddd': 0, 'ind': i + 1, 'ty': 4, 'nm': 'Black backing' if i == 0 else G['letters'][i-1]['name'], 'sr': 1, 'ip': 0, 'op': 54, 'st': 0,
                       'ks': {'o': tween([0], [100]), 'p': tween([0, 6 if i else 0, 0], [0, 0, 0]), 'a': {'a': 0, 'k': [0, 0, 0]}, 's': {'a': 0, 'k': [100, 100, 100]}, 'r': {'a': 0, 'k': 0}},
                       'shapes': lottie_paths(s) + [{'ty': 'fl', 'c': {'a': 0, 'k': color}, 'o': {'a': 0, 'k': 100}, 'r': 2}]})
    # Lottie paints earlier layers on top; the backing must be last.
    return {'v': '5.12.1', 'fr': 60, 'ip': 0, 'op': 54, 'w': 432, 'h': 432, 'nm': 'JPatch wordmark arrival', 'ddd': 0, 'assets': [], 'layers': list(reversed(layers))}


def main():
    OUTPUTS.append(ART / 'geometry.json')
    # Preserve the existing adaptive-icon wiring across upstream imports too.
    OUTPUTS.extend((RES / 'custom-branding/mipmap-anydpi').glob('*.xml'))
    word = lettering(1434, 0, 0)
    write(ART / 'jpatch-master.svg', svg(1434, 231, word))
    png(ART / 'jpatch-wordmark-transparent.png', 1434, 231, word)
    plate = [rectangle(1600, 400, '#000000')] + lettering(1434, 83, 84.5)
    write(ART / 'jpatch-wordmark.svg', svg(1600, 400, plate))
    png(ART / 'jpatch-wordmark.png', 1600, 400, plate)
    compact = lettering(384, 64, 179.5, True)
    write(ART / 'jpatch-jp-transparent.svg', svg(512, 512, compact))
    png(ART / 'jpatch-jp-transparent.png', 512, 512, compact)
    icon = [rectangle(512, 512, '#000000')] + compact
    write(ART / 'jpatch-icon.svg', svg(512, 512, icon))
    png(ROOT / 'patches-bundle.png', 512, 512, icon)
    for path in (RES / 'custom-branding/drawable').glob('*.xml'):
        if 'background' in path.name:
            write(path, '<?xml version="1.0" encoding="utf-8"?>\n<color xmlns:android="http://schemas.android.com/apk/res/android" android:color="#000000"/>\n')
        elif 'foreground' in path.name:
            vector(path, 108, 108, lettering(56, 26, 42.85, True))
        elif 'monochrome' in path.name:
            vector(path, 108, 108, lettering(56, 26, 42.85, True, '#FFFFFF'))
        elif 'notification' in path.name:
            vector(path, 24, 24, lettering(22, 1, 7.62, True, '#FFFFFF'))
    for density, size in [('mdpi', 108), ('hdpi', 162), ('xhdpi', 216), ('xxhdpi', 324), ('xxxhdpi', 432)]:
        base = RES / f'custom-branding/mipmap-{density}'
        png(base / 'morphe_adaptive_foreground_custom.png', size, size, lettering(size * 56/108, size * 26/108, size * 42.85/108, True))
        png(base / 'morphe_adaptive_background_custom.png', size, size, [rectangle(size, size, '#000000')])
    for path in (RES / 'change-header').glob('drawable-*/*.png'):
        # Keep the established resource dimensions, including their density ratios.
        import struct
        w, h = struct.unpack('>II', path.read_bytes()[16:24])
        width = min(w * .94, h * .80 * 1434/231)
        wordmark = lettering(width, (w-width)/2, (h-width*231/1434)/2)
        if '_light.png' in path.name:
            # A fine dark edge keeps the white letters legible over light headers.
            edge = []
            for letter in wordmark:
                if letter['color'].upper() == '#FFFFFF':
                    for dx, dy in ((-.55, 0), (.55, 0), (0, -.55), (0, .55)):
                        edge.append(shape(pathdata(letter), '#202020', x=dx, y=dy))
            wordmark = edge + wordmark
        png(path, w, h, wordmark)
    for theme in ('dark', 'light'):
        shapes = lettering(115, 7, 14.74)
        path = RES / f'change-header/drawable/morphe_header_{theme}.xml'
        if theme == 'light':
            # Outline only the white fills, keeping the approved red and white lettering.
            body = []
            for item in shapes:
                stroke = ' android:strokeColor="#202020" android:strokeWidth="0.7"' if item['color'].upper() == '#FFFFFF' else ''
                body.append(f'    <path android:fillColor="{item["color"]}" android:fillType="evenOdd" android:pathData="{pathdata(item)}"{stroke}/>')
            write(path, '<?xml version="1.0" encoding="utf-8"?>\n'
                  '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="129dp" android:height="48dp" android:viewportWidth="129" android:viewportHeight="48">\n'
                  + '\n'.join(body) + '\n</vector>\n')
        else:
            vector(path, 129, 129, shapes, height=48)
    for path in (RES / 'settings/drawable').glob('morphe_settings_icon*.xml'):
        if path.stem.endswith('dynamic'):
            continue
        mono = '?android:attr/textColorPrimary' if 'reddit' in path.name else ('#202020' if 'light' in path.name else '#FFFFFF')
        vector(path, 24, 24, lettering(22, 1, 7.62, True, mono))
    vector(RES / 'lyricsbrand/drawable/morphe_lyrics_brand.xml', 24, 24, lettering(22, 1, 7.62, True, '#FFFFFF'))
    reddit = ROOT / 'extensions/reddit/src/main/java/app/morphe/extension/reddit/ui/MorpheSettingsIconVectorDrawable.java'
    code = reddit.read_text(encoding='utf-8')
    code = re.sub(r'createPathFromPathData\("[^"]+"\)', 'createPathFromPathData("' + ' '.join(pathdata(s) for s in lettering(22, 1, 7.62, True)) + '")', code)
    write(reddit, code)
    for name in ['morphe_startup_animation.json', 'morphe_startup_animation_play.json']:
        write(RES / 'custom-branding/raw' / name, json.dumps(animation(), separators=(',', ':')) + '\n')
    logo_png = base64.b64encode((ART / 'jpatch-wordmark-transparent.png').read_bytes()).decode('ascii')
    logo = '<img src="data:image/png;base64,' + logo_png + '" alt="JPatch" />'
    write(JAVA / 'JPatchArtwork.java', 'package app.morphe.extension.shared.settings.preference.about;\n\n/** Generated from the approved transparent PNG wordmark. */\nfinal class JPatchArtwork {\n    private JPatchArtwork() {}\n    static final String LOGO = "' + logo.replace('"', '\\"') + '";\n}\n')
    board = [rectangle(1200, 680, '#F5F5F5'), rectangle(600, 680, '#161616', 600, 0)]
    for x in (0, 600):
        board += [rectangle(552, 150, '#000000', x+24, 24)] + lettering(510, x+45, 58)
        for offset, size in [(30, 108), (180, 72), (300, 48), (420, 24)]:
            board += [rectangle(size, size, '#000000', x+offset, 220)] + lettering(size*56/108, x+offset+size*26/108, 220+size*42.85/108, True)
        board += lettering(44, x+30, 380, True, '#202020' if x == 0 else '#FFFFFF')
        board += [rectangle(552, 135, '#000000', x+24, 470)] + lettering(500, x+50, 497)
    png(ART / 'preview.png', 1200, 680, board)
    write(ART / 'preview.html', Path(__file__).with_name('branding_preview.html').read_text(encoding='utf-8').replace('__ANIMATION__', json.dumps(animation())))
    build = ROOT / 'build/branding'
    build.mkdir(parents=True, exist_ok=True)
    jobs = build / 'render.json'
    jobs.write_text(json.dumps(JOBS))
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(Path(__file__).with_name('render_branding.ps1')), '-Jobs', str(jobs)], check=True)
    manifest = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes() if p.suffix == '.png' else p.read_bytes().replace(b'\r\n', b'\n')).hexdigest() for p in sorted(OUTPUTS)}
    write(ART / 'manifest.json', json.dumps(manifest, indent=2) + '\n')
    print(f'Generated {len(manifest)} branding assets')


if __name__ == '__main__':
    main()
