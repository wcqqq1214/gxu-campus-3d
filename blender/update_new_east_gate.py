"""Build a bounded new-east-gate candidate; --publish installs it after validation."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from incremental_update import run_landmark_gate_update


def main():
    run_landmark_gate_update(
        ROOT,
        __doc__,
        gate_id='new-east-gate',
        report_name='new-east-update.json',
        validator_label='new-east-geometry',
        validator_script='validate_new_east_gate.py',
        node_tests=[
            'scripts/test-campus.mjs',
            'scripts/test-sources.mjs',
            'scripts/test-i18n.mjs',
            'scripts/test-camera.mjs',
        ],
        base_tmp_name='new-east-base.glb',
    )


if __name__ == '__main__':
    main()
