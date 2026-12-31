# Primes

Single-threaded sieves of Eratosthenes for
[GitHub Primes](https://github.com/davepl/Primes). Each pass creates a new sieve and stores
one bit per odd number. The timed programs find all primes up to 1,000,000 and run for at
least 5 seconds.

| Test | What it measures |
|---|---|
| [`base/`](base/) | The base algorithm, as in the C reference. This is the direct comparison between Vx and C. |
| [`wheel/`](wheel/) | A faster Vx sieve that copies a periodic pattern for the multiples of 3, 5, and 7, then skips multiples of 3 and 5 when marking with later primes. |
| [`segmented/`](segmented/) | A Vx sieve that finds the primes up to the square root of the limit, then marks composites in 16 KiB segments, remembering the next multiple of each prime for the following segment. For larger limits, each segment starts with the periodic multiples of 3, 5, and 7, and later primes use a modulo-30 wheel. The complete bit array is still returned. |

## Build and run

Requires Vx 0.0.7 (`vxc`), gcc, Python 3, and Linux (`taskset`). Run from the repository root:

```sh
python3 suites/primes/benchmark.py --list
python3 suites/primes/benchmark.py --check
python3 suites/primes/benchmark.py --build-only
./build/primes/wheel/vx
./build/primes/wheel/vx 1000000

# All tests: three rounds, alternating order, pinned to one CPU.
python3 suites/primes/benchmark.py --cpu 0 --rounds 3

# Only selected tests or implementations.
python3 suites/primes/benchmark.py --tests wheel --cpu 0
python3 suites/primes/benchmark.py --tests base,wheel --impl vx --check
```

Passing a number to a Vx program prints the number of primes up to and including that number.
`--check` compares those counts with an independent Python sieve.
Use `--vxc /path/to/vxc` (or the `VXC` environment variable) to choose the compiler, and
`--output PATH` to choose where the JSON results go. Both compilers use `-O3`.
If the Vx linker cannot find `libffi.so` although the libffi runtime is installed, put a
`libffi.so` link to that runtime in a directory and add the directory to `LIBRARY_PATH`.

## Results

Measured on an Intel Xeon virtual machine, pinned to CPU 0, with Vx 0.0.7 and gcc 14.2.0.
Each value is the median of three runs of at least 5 seconds. These results are separate
from the [main results](../../README.md).

| Program | Median passes per second |
|---|---:|
| Original Vx implementation from [#9](https://github.com/vx-lang/SpeedTest/issues/9) | 1,145 |
| Vx, base algorithm | 2,531 |
| Vx, wheel | 8,053 |
| C, Daniel Spångberg's `sieve_1of2.c` | 1,647 |

The original reported baseline was 1,122 passes/s for Vx and 1,646 for C; the table above
reruns the original alongside the other programs in one session.
The wheel implementation is about 7.0 times as fast as the original Vx implementation and
about 4.9 times as fast as this C reference. The C reference uses the base algorithm; this
comparison does not include the wheel-based or multithreaded C programs in GitHub Primes,
nor a current development build of Vx.

### Optimization steps

Each row below is a separate measurement session. Compare values within the same row,
because performance varied slightly between sessions.

| Session | Program and median passes per second |
|---|---|
| 1 | Original: 1,132; unsigned indices: **1,597**; C: 1,560 |
| 2 | Unsigned indices: 1,636; unchecked pointers: 1,820; 2-way unrolling: 1,728; 4-way unrolling: 1,808; unchecked pointers with 4-way unrolling: 1,978; combined writes per word: **2,043** |
| 3 | Combined writes per word: 2,098; same with a lower grouping threshold: 2,144; combined writes with unchecked pointers: 2,428; same with 4-way unrolling: **2,515** (final base); periodic patterns for 3: 2,352; for 3 and 5: 2,692; for 3, 5, and 7: **2,965** |
| 4 | Periodic pattern for 3, 5, and 7: 2,985; shorter initial pattern: 2,993; skip multiples of 3: 5,173; skip multiples of 3 or 5: **6,854**; skip multiples of 3, 5, or 7: 6,400 |
| 5 | Modulo-30 wheel: 6,684; same with unchecked pointers: **8,025**; avoid clearing the whole buffer: 6,642; avoid clearing with unchecked pointers: 8,175 |

The final programs use direct pointer access with unchecked indexing within the loop bounds.
The modulo-210 wheel was slower than the modulo-30 wheel and was discarded.
Avoiding the initial clearing of the buffer added more unsafe code for a small gain and was
not kept. All measurements are in
[`runs/primes-2026-12-29.json`](../../runs/primes-2026-12-29.json).

Both final Vx programs produced the complete list of primes, matching an independent Python
sieve, for 162 limits, including every limit from 2 through 139, word boundaries, the boundary
between the small and large sieve paths, 1,000,000, and 1,000,001.

### Initial segmented sieve comparison

A separate session measured the segmented sieve alongside the base, wheel, and C programs,
on the same machine with the same settings. Compare values within this table only.

| Program | Median passes per second |
|---|---:|
| Vx, base algorithm | 2,333 |
| Vx, segmented | 2,279 |
| Vx, wheel | 6,781 |
| C, Daniel Spångberg's `sieve_1of2.c` | 1,527 |

Up to 1,000,000, the segmented sieve is faster than the C reference, about as fast as the
Vx base sieve, and slower than the Vx wheel sieve. These measurements are in
[`runs/primes-segmented-2026-12-29.json`](../../runs/primes-segmented-2026-12-29.json).
The segmented sieve produced the complete list of primes, matching an independent Python
sieve, for 173 limits, including every limit from 2 through 139, segment boundaries,
1,000,000, 1,000,001, and 10,000,000.

### Optimized segmented sieve comparison

The segmented sieve now combines segmentation with the periodic pattern and modulo-30 wheel
used by the wheel sieve. Small limits use the previous segmented algorithm.

A separate session measured these programs on the same machine, pinned to CPU 0, with Vx 0.0.7
and gcc 14.2.0 at `-O3`. Each value is the median of three runs of at least 5 seconds.

| Program | Median passes per second |
|---|---:|
| Vx, previous segmented | 1,822 |
| Vx, optimized segmented | 6,892 |
| Vx, wheel | 6,804 |
| C, Daniel Spångberg's `sieve_1of2.c` | 1,030 |

The optimized segmented sieve is 3.8 times as fast as the previous segmented sieve
and about as fast as the existing wheel sieve. These measurements are in
[`runs/primes-segmented-optimized-2026-12-30.json`](../../runs/primes-segmented-optimized-2026-12-30.json).
The optimized sieve produced the complete list of primes, matching an independent Python sieve,
for 371 limits, including every limit from 2 through 299, the boundary between the small and
large paths, segment boundaries, 1,000,000, 1,000,001, and 10,000,000.

## Adding tests

```text
suites/primes/
  README.md
  benchmark.py          shared build, check, and timing runner
  common/c/             shared C reference
  base/
    test.json           describes this test and its implementations
    vx/primes.vx
  wheel/
    test.json
    vx/primes.vx
  segmented/
    test.json
    vx/primes.vx
```

To add a test, create `suites/primes/<test>/test.json` by copying an existing one, and put
each implementation in `<test>/<language>/`. The runner discovers these directories
automatically; no change to the runner is needed.

`test.json` supports:

- `description`: text shown by `--list`.
- `check_limits`: limits used to check implementations that set `check_count` to `true`.
  Those implementations take a limit as their only argument and print
  `Primes up to and including <limit>: <count>`.
- `minimum_seconds`: minimum timed duration, default 5.
- `implementations`: a map from a name to its `language`, `source` (relative to the test
  directory), and optional `flags` and `libs` (libraries linked after the source) for C.

The runner builds `vx` and `c` directly. For another language, set `build` to a command list;
`{source}`, `{output}`, and `{vxc}` are replaced in its arguments. A timed program must print
a line `name;passes;seconds;threads;...`, as GitHub Primes does.

To add another language or implementation to an existing test, add an entry to that test's
`implementations`.

## C reference

[`common/c/sieve_1of2.c`](common/c/sieve_1of2.c) is an unmodified copy of
[Daniel Spångberg's C solution](https://github.com/davepl/Primes/blob/0c633eaef1de7ce17b1a078ffafae789ed3b2a3c/PrimeC/solution_2/sieve_1of2.c).
It is compiled with 64-bit words. It counts primes strictly below 1,000,000, which gives the
same count because 1,000,000 is even. GitHub Primes'
[contributing guide](https://github.com/davepl/Primes/blob/0c633eaef1de7ce17b1a078ffafae789ed3b2a3c/CONTRIBUTING.md#rules)
requires solutions to be available under BSD-3-Clause or a more permissive license.
