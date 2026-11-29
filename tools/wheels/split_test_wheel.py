"""Split repaired NumPy wheels using Meson's test install destinations."""
import argparse
from email.message import EmailMessage
from email.parser import BytesParser
from email.policy import default
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from wheel.wheelfile import WheelFile

MANIFEST = 'numpy/tests/_wheel_test_paths.txt'


def test_metadata(runtime):
    meta = EmailMessage(policy=default.clone(utf8=True, max_line_length=0))
    for key in ('Metadata-Version', 'Version', 'Requires-Python',
                'License-Expression', 'License-File'):
        for value in runtime.get_all(key, []):
            meta[key] = value
    meta['Name'] = 'numpy-tests'
    meta['Summary'] = 'Test suite for NumPy'
    meta['Requires-Dist'] = f"numpy=={runtime['Version']}"
    meta['Requires-Dist'] = 'pytest'
    return meta.as_bytes()


def split_wheel(source, output):
    if source.parent.resolve() == output.resolve():
        raise ValueError('Choose a separate output directory for the split wheels')
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp, WheelFile(source) as original:
        dist_info = original.dist_info_path
        metadata = BytesParser(policy=default).parsebytes(
            original.read(f'{dist_info}/METADATA')
        )
        if metadata['Name'].lower() != 'numpy':
            raise ValueError(f'Expected a NumPy wheel, got {source}')
        paths = set(map(PurePosixPath, original.read(MANIFEST).decode().splitlines()))
        runtime_path = Path(tmp, source.name)
        tests_path = Path(tmp, source.name.replace('numpy-', 'numpy_tests-', 1))
        with (
            WheelFile(runtime_path, 'w') as runtime,
            WheelFile(tests_path, 'w') as tests,
        ):
            for info in original.infolist():
                name = info.filename
                if info.is_dir() or name in (original.record_path, MANIFEST):
                    continue
                data = original.read(info)
                path = PurePosixPath(name)
                if path in paths or any(parent in paths for parent in path.parents):
                    tests.writestr(info, data)
                else:
                    runtime.writestr(info, data)
                if (name == f'{dist_info}/WHEEL'
                        or name.startswith(f'{dist_info}/licenses/')):
                    relative = name.removeprefix(dist_info + '/')
                    tests.writestr(f'{tests.dist_info_path}/{relative}', data)
            tests.writestr(f'{tests.dist_info_path}/METADATA', test_metadata(metadata))

        for wheel in (runtime_path, tests_path):
            wheel.replace(output / wheel.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wheels', nargs='+', type=Path)
    parser.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    for wheel in args.wheels:
        split_wheel(wheel, args.output)
