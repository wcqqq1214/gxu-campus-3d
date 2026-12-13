"""Shared data-loading and fixture helpers for scripts/test_*.py."""

import json
from pathlib import Path

from shore_data import effective_surfaces
from site_validation import json_revision

ROOT = Path(__file__).resolve().parents[1]


def read_json(relpath):
    return json.loads((ROOT / relpath).read_text())


def read_public(name):
    return read_json(f'public/data/{name}.json')


def read_data(name):
    return read_json(f'data/{name}.json')


def load_effective_surfaces():
    infra = read_public('infrastructure')
    surroundings = read_public('surroundings')
    roads = read_public('campus-roads')
    return effective_surfaces(
        read_public('surfaces'),
        [
            infra['surfaceOverrides'],
            surroundings['surfaceOverrides'],
            roads['surfaceOverrides'],
        ],
        set(infra['replaceSurfaceIds']),
    )


def find_site_override(*, site_id=None, site_type=None):
    for site in read_data('site-overrides')['sites']:
        if (site_id is None or site.get('id') == site_id) and (
            site_type is None or site.get('type') == site_type
        ):
            return site
    raise KeyError(site_id or site_type)


def write_json(path, data):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False))


__all__ = [
    'ROOT',
    'find_site_override',
    'json_revision',
    'load_effective_surfaces',
    'read_data',
    'read_json',
    'read_public',
    'write_json',
]
