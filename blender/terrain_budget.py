"""Share exactly matching decoded terrain corners without changing the mesh."""

import os
import subprocess
import tempfile
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

import numpy as np

from campus_draco import decode

DRACO = 'KHR_draco_mesh_compression'


def corner_rows(attributes):
    # Compare the bits of every float32 component, including signed zero.
    if attributes.keys() == {'POSITION'}:
        return attributes['POSITION'].view(np.uint32)
    columns = [attributes['POSITION'], attributes['NORMAL']]
    if 'TEXCOORD_0' in attributes:
        columns.append(attributes['TEXCOORD_0'])
    return np.column_stack(columns).view(np.uint32)


def triangle_digest(attributes, faces):
    # Keep winding, multiplicity, UV seams and hard normals, independent of Draco's
    # vertex numbering, triangle order and cyclic choice of first corner.
    rows, inverse = np.unique(corner_rows(attributes), axis=0, return_inverse=True)
    triples = inverse.ravel()[faces]
    a, b, c = triples.T
    first = np.where((a <= b) & (a <= c), 0, np.where(b <= c, 1, 2))
    # Where the minimum occurs twice, choose the rotation starting with both minima.
    first[(c == a) & (a < b)] = 2
    rotated = np.take_along_axis(triples, (first[:, None] + np.arange(3)) % 3, axis=1)
    ordered = rotated[np.lexsort(rotated.T[::-1])]
    digest = sha256(rows.astype('<u4').tobytes())
    digest.update(ordered.astype('<u4').tobytes())
    return digest.hexdigest()


def _draco_prefix():
    # A standard Draco installation or the intact header/archive pair from a
    # pinned wheel. uv caches this environment across independent build trees.
    if prefix := os.environ.get('GXU_DRACO_PREFIX'):
        return Path(prefix)
    query = (
        'from importlib.metadata import distribution; '
        'print(next(f.locate().resolve().parents[1] for f in '
        "distribution('DracoPy').files if f.name == 'libdraco.a').resolve())"
    )
    return Path(
        subprocess.check_output(
            [
                'uv',
                'run',
                '--no-project',
                '--python',
                '3.12',
                '--with',
                'DracoPy==1.7.0',
                'python',
                '-c',
                query,
            ],
            text=True,
        ).strip()
    )


@contextmanager
def connectivity_encoder():
    """Compile once for a batch of independent Draco primitives."""
    with tempfile.TemporaryDirectory(prefix='gxu-terrain-codec-') as tmp:
        folder = Path(tmp)
        exe = folder / 'terrain-connectivity'
        prefix = _draco_prefix()
        subprocess.run(
            [
                os.environ.get('CXX', 'c++'),
                '-std=c++17',
                '-O2',
                '-I' + str(prefix / 'include'),
                str(Path(__file__).with_name('terrain_connectivity.cpp')),
                str(prefix / 'lib' / 'libdraco.a'),
                '-o',
                str(exe),
            ],
            check=True,
        )
        src, dst = folder / 'input.drc', folder / 'output.drc'

        def encode(payload, *, lossless_positions=False):
            src.write_bytes(payload)
            command = [str(exe), str(src), str(dst)]
            if lossless_positions:
                command.append('--lossless-position')
            subprocess.run(command, check=True)
            return dst.read_bytes()

        yield encode


def compact_connectivity(payload, ids, *, lossless_positions=False):
    """Share independent vertex attributes, protecting collapsed triangles."""
    with connectivity_encoder() as encode:
        encoded = encode(payload, lossless_positions=lossless_positions)
    before, faces = decode(payload, ids)
    after, new_faces = decode(encoded, ids)
    old_hash = triangle_digest(before, faces)
    new_hash = triangle_digest(after, new_faces)
    if old_hash != new_hash or faces.shape != new_faces.shape:
        raise ValueError('Independent Draco attribute sharing changed terrain corners')
    return (
        encoded,
        ids,
        {
            'oldVertices': len(before['POSITION']),
            'newVertices': len(after['POSITION']),
            'triangles': len(faces),
            'beforeTriangleSha256': old_hash,
            'afterTriangleSha256': new_hash,
            'method': 'Draco independent attribute maps',
            'losslessPositions': lossless_positions,
        },
    )
