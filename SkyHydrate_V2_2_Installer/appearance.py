"""Local paint variants for the bundled GLB; geometry and trim stay unchanged."""
import json
import os
import re
import struct
from pathlib import Path

DEFAULT_PLANE_COLOR = '#cd1c26'
DEFAULT_BANNER_COLOR = '#fbf8ee'  # Fixed banner body.
DEFAULT_BANNER_ACCENT_COLOR = '#2b7cc5'


def valid_color(value, default):
    text = str(value).lower()
    return text if re.fullmatch(r'#[0-9a-f]{6}', text) else default


def rgb(color):
    return [int(color[i:i+2], 16) for i in (1, 3, 5)]


def luminance(color):
    channels = [v / 255 for v in rgb(color)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
    return sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high + .05) / (low + .05)


def banner_text_color(background):
    for foreground in ('#203044', '#ffffff', '#000000'):
        if contrast(background, foreground) >= 4.5:
            return foreground
    return '#000000'


def paint_model(source, color, cache_dir):
    """Change only named paint COLOR_0 accessors in this project's GLB asset."""
    source = Path(source)
    color = valid_color(color, DEFAULT_PLANE_COLOR)
    if color == DEFAULT_PLANE_COLOR:
        return source
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    # Cache names include source content so updated models never use stale variants.
    import hashlib
    data = source.read_bytes()
    stamp = hashlib.sha256(data).hexdigest()[:12]
    output = cache_dir / f'plane_{stamp}_{color[1:]}.glb'
    if output.exists():
        return output
    magic, version, length = struct.unpack_from('<4sII', data)
    if magic != b'glTF' or version != 2 or length != len(data):
        raise ValueError('Invalid bundled airplane GLB')
    json_length, json_type = struct.unpack_from('<I4s', data, 12)
    if json_type != b'JSON':
        raise ValueError('Airplane GLB has no JSON chunk')
    document = json.loads(data[20:20 + json_length])
    bin_header = 20 + json_length
    bin_length, bin_type = struct.unpack_from('<I4s', data, bin_header)
    if bin_type != b'BIN\x00':
        raise ValueError('Airplane GLB has no binary chunk')
    binary = bytearray(data[bin_header + 8:bin_header + 8 + bin_length])
    body = rgb(color)
    shades = {
        'fuselage': body, 'main_wing': body,
        'nose': [round(v + (255 - v) * .12) for v in body],
        'tailplane': [round(v * .65) for v in body],
        'fin_lower': [round(v * .65) for v in body],
        'fin_upper': [round(v * .65) for v in body],
    }
    updated = set()
    for mesh in document['meshes']:
        if mesh.get('name') not in shades:
            continue
        for primitive in mesh['primitives']:
            index = primitive['attributes']['COLOR_0']
            if index in updated:
                continue
            accessor = document['accessors'][index]
            if accessor['componentType'] != 5121 or accessor['type'] != 'VEC4':
                raise ValueError('Unsupported airplane paint format')
            view = document['bufferViews'][accessor['bufferView']]
            offset = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
            stride = view.get('byteStride', 4)
            shade = shades[mesh['name']]
            alpha = []
            for i in range(accessor['count']):
                start = offset + i * stride
                alpha.append(binary[start + 3])
                binary[start:start+3] = bytes(shade)
            accessor['min'] = shade + [min(alpha)]
            accessor['max'] = shade + [max(alpha)]
            updated.add(index)
    if not updated:
        raise ValueError('No paintable airplane surfaces found')
    encoded = json.dumps(document, separators=(',', ':')).encode('utf-8')
    encoded += b' ' * (-len(encoded) % 4)
    binary += b'\x00' * (-len(binary) % 4)
    result = (struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(encoded) + 8 + len(binary))
              + struct.pack('<I4s', len(encoded), b'JSON') + encoded
              + struct.pack('<I4s', len(binary), b'BIN\x00') + binary)
    temporary = output.with_suffix('.tmp')
    temporary.write_bytes(result)
    os.replace(temporary, output)
    return output
