import json
import struct
import tempfile
import unittest
from pathlib import Path
from appearance import (paint_model, valid_color, banner_text_color, contrast,
                        DEFAULT_PLANE_COLOR, DEFAULT_BANNER_COLOR)

SOURCE = Path(__file__).resolve().parents[1] / 'assets/skyhydrate_plane_v13.glb'


def unpack(path):
    data = path.read_bytes()
    magic, version, total = struct.unpack_from('<4sII', data)
    assert magic == b'glTF' and version == 2 and total == len(data)
    length, kind = struct.unpack_from('<I4s', data, 12)
    assert kind == b'JSON' and length % 4 == 0
    document = json.loads(data[20:20+length])
    bin_length, kind = struct.unpack_from('<I4s', data, 20+length)
    assert kind == b'BIN\x00' and bin_length % 4 == 0
    return document, data[28+length:28+length+bin_length]


class AppearanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def test_original_red_returns_original_asset(self):
        self.assertEqual(paint_model(SOURCE, DEFAULT_PLANE_COLOR, self.temp.name), SOURCE)

    def test_repaint_changes_only_paint_rgb(self):
        old_doc, old_binary = unpack(SOURCE)
        path = paint_model(SOURCE, '#2266cc', self.temp.name)
        new_doc, new_binary = unpack(path)
        self.assertEqual(len(old_binary), len(new_binary))
        self.assertEqual(old_doc['nodes'], new_doc['nodes'])
        self.assertEqual(old_doc['meshes'], new_doc['meshes'])
        allowed = set()
        for mesh in old_doc['meshes']:
            if mesh['name'] in {'fuselage','main_wing','nose','tailplane','fin_lower','fin_upper'}:
                for primitive in mesh['primitives']:
                    accessor = old_doc['accessors'][primitive['attributes']['COLOR_0']]
                    view = old_doc['bufferViews'][accessor['bufferView']]
                    offset = view.get('byteOffset',0) + accessor.get('byteOffset',0)
                    for i in range(accessor['count']):
                        start = offset + i * view.get('byteStride',4)
                        allowed.update(range(start,start+3))
        changed = {i for i,(a,b) in enumerate(zip(old_binary,new_binary)) if a != b}
        self.assertTrue(changed)
        self.assertTrue(changed <= allowed, 'Geometry, trim and alpha must not change')
        a = new_doc['accessors'][new_doc['meshes'][0]['primitives'][0]['attributes']['COLOR_0']]
        offset = new_doc['bufferViews'][a['bufferView']]['byteOffset']
        self.assertEqual(new_binary[offset:offset+4], bytes([34,102,204,255]))
        self.assertEqual(a['min'], [34,102,204,255])
        self.assertEqual(a['max'], [34,102,204,255])

    def test_variants_cached_without_overwriting_original(self):
        original = SOURCE.read_bytes()
        first = paint_model(SOURCE, '#00cc88', self.temp.name)
        stamp = first.stat().st_mtime_ns
        self.assertEqual(paint_model(SOURCE, '#00cc88', self.temp.name), first)
        self.assertEqual(first.stat().st_mtime_ns, stamp)
        second = paint_model(SOURCE, '#8822ee', self.temp.name)
        self.assertNotEqual(first, second)
        self.assertEqual(SOURCE.read_bytes(), original)

    def test_color_validation_and_defaults(self):
        self.assertEqual(valid_color('#AABBCC', DEFAULT_PLANE_COLOR), '#aabbcc')
        for value in ('bad', '../red', '#ffffff00', None):
            self.assertEqual(valid_color(value, DEFAULT_PLANE_COLOR), DEFAULT_PLANE_COLOR)

    def test_banner_text_contrast_for_light_dark_and_midtones(self):
        colors = [DEFAULT_BANNER_COLOR, '#000000', '#ffffff', '#ffff00', '#0000ff']
        colors += [f'#{r:02x}{g:02x}{b:02x}'
                   for r in range(0,256,17) for g in range(0,256,17) for b in range(0,256,17)]
        for color in colors:
            self.assertGreaterEqual(contrast(color, banner_text_color(color)), 4.5)
        self.assertEqual(banner_text_color(DEFAULT_BANNER_COLOR), '#203044')

    def test_corrupt_custom_model_fails_without_mutating_source(self):
        bad = Path(self.temp.name) / 'bad.glb'
        bad.write_bytes(b'not-a-glb-file-at-all')
        with self.assertRaises(ValueError):
            paint_model(bad, '#112233', self.temp.name)
        self.assertEqual(bad.read_bytes(), b'not-a-glb-file-at-all')

if __name__ == '__main__':
    unittest.main()
