# Exercise a freshly installed pair outside the NumPy checkout.
set -eu
wheels=$(cd "$1" && pwd)
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT
cd "$tmpdir"
python -m venv env
if [[ -d env/Scripts ]]; then
    source env/Scripts/activate
else
    source env/bin/activate
fi

check_bare_install() {
    python - <<'PY'
from importlib.util import find_spec
import numpy as np

assert np.linalg.det([[1, 0], [0, 1]]) == 1
assert find_spec('numpy._core._multiarray_tests') is None
try:
    np.test()
except RuntimeError as exc:
    assert 'numpy-tests' in str(exc), exc
else:
    raise AssertionError('Expected a missing test suite error')
PY
}

python -m pip install --no-index "$wheels"/numpy-*.whl
check_bare_install
python -m pip install "$wheels"/numpy_tests-*.whl
python -m pip check
python - <<'PY'
from importlib.metadata import files
import numpy as np
from numpy._core._multiarray_tests import get_fpu_mode

assert set(files('numpy')).isdisjoint(files('numpy-tests'))
assert isinstance(get_fpu_mode(), int)
assert np.fft.test()
np.version.git_revision += '-mismatch'
try:
    np.test()
except RuntimeError as exc:
    assert 'does not match NumPy' in str(exc), exc
else:
    raise AssertionError('Expected a mismatch error')
PY
python -m pip uninstall -y numpy-tests
check_bare_install
