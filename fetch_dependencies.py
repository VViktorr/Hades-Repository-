"""Populate missing dependency ZIPs from exact locked upstream versions."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

def digest(data):
    return hashlib.sha256(data).hexdigest()

def validate(data, ident, version):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None:
            raise ValueError(f'Corrupt archive: {ident}')
        for name in z.namelist():
            p = PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or '\\' in name or p.parts[0] != ident:
                raise ValueError(f'Invalid path: {name}')
        addon = ET.fromstring(z.read(f'{ident}/addon.xml'))
        if (addon.get('id'), addon.get('version')) != (ident, version):
            raise ValueError(f'Wrong manifest: {ident}')

def normalize(data, ident, timestamp):
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as dst:
        for i in src.infolist():
            if i.is_dir():
                continue
            p = PurePosixPath(i.filename)
            if p.is_absolute() or len(p.parts)<2 or '..' in p.parts or '\\' in i.filename:
                raise ValueError(f'Unsafe archive name: {i.filename}')
            entry = zipfile.ZipInfo(str(PurePosixPath(ident, *p.parts[1:])), tuple(timestamp))
            entry.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(entry, src.read(i), compresslevel=6)
    return output.getvalue()

def fetch(lock, directory):
    directory.mkdir(parents=True, exist_ok=True)
    records = dict(lock['packages'])
    records['script.hades.ppi.window'] = lock['ppi']
    for ident, record in records.items():
        p = directory / f"{ident}-{record['version']}.zip"
        if p.exists():
            data = p.read_bytes()
            if digest(data) != record['sha256']:
                raise ValueError(f'Existing ZIP hash mismatch: {p}')
        else:
            with urllib.request.urlopen(record['url'], timeout=120) as response:
                data = response.read()
            if digest(data) != record.get('repacked_from', record['sha256']):
                raise ValueError(f'Upstream ZIP hash mismatch: {ident}')
            if 'repacked_from' in record:
                data = normalize(data, ident, record['repacked_timestamp'])
                # Compression bytes can differ between zlib implementations.
                # Original SHA256 is checked above; validate the normalized ZIP below.
                if digest(data) != record['sha256']:
                    raise ValueError(f'Normalized ZIP differs from locked build: {ident}')
            validate(data, ident, record['version'])
            p.write_bytes(data)
        validate(data, ident, record['version'])
        print(p.name, 'OK')
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lock', type=Path, default=Path(__file__).with_name('dependencies.lock.json'))
    parser.add_argument('--directory', type=Path, default=Path('packages'))
    options = parser.parse_args()
    fetch(json.loads(options.lock.read_text()), options.directory)
