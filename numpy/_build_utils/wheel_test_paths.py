"""Write wheel-relative destinations owned by the Meson tests install tag."""
import json
import sys
from pathlib import Path


def main(build_dir, output):
    plan = build_dir / 'meson-info' / 'intro-install_plan.json'
    paths = set()
    for entries in json.loads(plan.read_text(encoding='utf-8')).values():
        for entry in entries.values():
            if entry['tag'] == 'tests':
                root, *path = Path(entry['destination']).parts
                if root not in ('{py_platlib}', '{py_purelib}'):
                    raise ValueError(f'Unexpected test install root: {root}')
                paths.add('/'.join(path))
    output.write_text('\n'.join(sorted(paths)) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main(*(Path(arg) for arg in sys.argv[1:]))
