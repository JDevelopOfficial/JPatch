"""Contract tests for shipped branding, Android resources and animation."""
import json
from pathlib import Path
import struct
import unittest
import zlib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / 'patches/src/main/resources'
ANDROID = '{http://schemas.android.com/apk/res/android}'


def corner_alpha(data):
    """First RGBA pixel has zero predictors for every PNG filter method."""
    offset, compressed = 8, bytearray()
    while offset < len(data):
        length = struct.unpack('>I', data[offset:offset+4])[0]
        if data[offset+4:offset+8] == b'IDAT':
            compressed.extend(data[offset+8:offset+8+length])
        offset += length + 12
    return zlib.decompress(compressed)[4]


class BrandingTests(unittest.TestCase):
    def test_vectors_are_font_free_and_adaptive_safe(self):
        for name in ('jpatch-master.svg', 'jpatch-jp-transparent.svg'):
            root = ET.parse(ROOT / 'docs/branding' / name).getroot()
            self.assertTrue(root.findall('{http://www.w3.org/2000/svg}path'))
            self.assertFalse(root.findall('.//{http://www.w3.org/2000/svg}text'))
            self.assertFalse(root.findall('.//{http://www.w3.org/2000/svg}image'))
        for file in (RES / 'custom-branding/drawable').glob('*foreground*.xml'):
            root = ET.parse(file).getroot()
            self.assertEqual(root.get(ANDROID + 'viewportWidth'), '108')
            # All control points stay inside the centered adaptive safe circle.
            import re
            for path in root.findall('path'):
                values = list(map(float, re.findall(r'-?\d+(?:\.\d+)?', path.get(ANDROID + 'pathData'))))
                for x, y in zip(values[::2], values[1::2]):
                    self.assertLessEqual((x-54)**2 + (y-54)**2, 33**2)

    def test_png_density_dimensions_and_alpha_channel(self):
        for density, size in [('mdpi', 108), ('hdpi', 162), ('xhdpi', 216), ('xxhdpi', 324), ('xxxhdpi', 432)]:
            for kind in ('foreground', 'background'):
                data = (RES / f'custom-branding/mipmap-{density}/morphe_adaptive_{kind}_custom.png').read_bytes()
                self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
                self.assertEqual(struct.unpack('>II', data[16:24]), (size, size))
                self.assertEqual(data[25], 6, 'PNG must preserve RGBA')
                self.assertEqual(corner_alpha(data), 0 if kind == 'foreground' else 255)
        for name, size in [('jpatch-wordmark-transparent.png', (1434, 231)), ('jpatch-jp-transparent.png', (512, 512))]:
            data = (ROOT / 'docs/branding' / name).read_bytes()
            self.assertEqual(struct.unpack('>II', data[16:24]), size)
            self.assertEqual(data[25], 6)
            self.assertEqual(corner_alpha(data), 0)

    def test_launcher_references_resolve(self):
        base = RES / 'custom-branding'
        for file in (base / 'mipmap-anydpi').glob('*.xml'):
            root = ET.parse(file).getroot()
            self.assertEqual(root.tag, 'adaptive-icon')
            for layer in root:
                kind, name = layer.get(ANDROID + 'drawable')[1:].split('/')
                self.assertTrue(list(base.glob(f'{kind}*/{name}.*')), name)

    def test_splash_is_bounded_vector_animation_with_matching_runtime_colors(self):
        runtime = (ROOT / 'extensions/shared-youtube/library/src/main/java/app/morphe/extension/shared/patches/SplashAnimationPatch.java').read_text()
        for file in (RES / 'custom-branding/raw').glob('*.json'):
            self.assertLess(file.stat().st_size, 12000)
            animation = json.loads(file.read_text())
            self.assertEqual(animation['assets'], [])
            self.assertEqual((animation['w'], animation['h']), (432, 432))
            self.assertEqual(animation['op'] / animation['fr'], .9)
            self.assertEqual(len(animation['layers']), 7)
            self.assertEqual(animation['layers'][-1]['nm'], 'Black backing')
            for layer in animation['layers']:
                self.assertEqual(layer['ty'], 4)
                self.assertLess(layer['ks']['o']['k'][-1]['t'], animation['op'])
                for s in layer['shapes']:
                    if s['ty'] == 'sh':
                        p = s['ks']['k']
                        self.assertEqual(len(p['v']), len(p['i']))
                        self.assertEqual(len(p['v']), len(p['o']))
                        self.assertTrue(p['c'])
                    elif s['ty'] == 'fl' and layer['nm'] != 'Black backing':
                        color = json.dumps(s['c']['k'], separators=(',', ':'))
                        self.assertIn('"' + color + '"', runtime)


if __name__ == '__main__':
    unittest.main()
