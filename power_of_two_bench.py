import platform
import statistics
import timeit

import numpy as np

print(platform.platform(), platform.machine(), np.__version__, flush=True)
a = np.random.default_rng(1).integers(-2**40, 2**40, 10_000_000, dtype=np.int64)
o = np.empty_like(a)
for func, scalar in [(np.floor_divide, 8), (np.right_shift, 3), (np.remainder, 8),
                     (np.bitwise_and, 7), (np.floor_divide, 7), (np.remainder, 7)]:
    func(a, scalar, out=o)
    if scalar == 8:
        reference = a >> 3 if func is np.floor_divide else a & 7
        np.testing.assert_array_equal(o, reference)
        del reference
    times = timeit.repeat(lambda: func(a, scalar, out=o), repeat=7, number=10)
    print(f"{func.__name__} {scalar}: {100 * statistics.median(times):.3f} ms", flush=True)
