"""Build a bounded west-gate candidate; --publish installs it after validation."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from incremental_update import run_landmark_gate_update


def main():
    run_landmark_gate_update(
        ROOT,
        __doc__,
        gate_id='west-gate',
        report_name='west-gate-update.json',
        validator_label='west-geometry',
        validator_script='validate_west_gate.py',
        node_tests=[
            'scripts/test-campus.mjs',
            'scripts/test-sources.mjs',
            'scripts/test-i18n.mjs',
            'scripts/test-share.mjs',
            'scripts/test-camera.mjs',
        ],
        allow_base_root=True,
        extra_dirs=('app', 'components', 'hooks'),
        extra_files=('index.html', 'vite.config.ts', 'tsconfig.json'),
        base_tmp_name='west-base.glb',
    )


if __name__ == '__main__':
    main()
