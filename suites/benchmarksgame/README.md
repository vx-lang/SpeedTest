# The Benchmarks Game

The 10 tasks of [The Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/).
The programs come from the site's source zip, at commit 40296663ed35 (2025-03-07) of
[its repository](https://salsa.debian.org/benchmarksgame-team/benchmarksgame). They have the
3-clause BSD license in `LICENSE.benchmarksgame`. Each file has the site's content with no
change. Only the name changed, for example `nbody.gcc-9.gcc` became `nbody/c/nbody.gcc-9.c`.

`bg.py` at the repository root builds and times them. `<task>/vx/<task>.vx` is the Vx program,
which the last section explains.

## Results

The newest run, on 2026-12-05, with Vx 4cb0292cf and SpeedTest 74d17f7, which has the
binary-trees program of #3. Intel Xeon 6975P-C, CPUs 8-11 (`taskset -c 8-11`), 3 rounds. Before
each run, the load average was 1.6 to 4.0. Each time is the median of the 3 rounds, in seconds,
and the fastest is in bold. The last column is the Vx time divided by the time of the fastest
other program. `runs/bg-2026-12-05-vx-4cb0292cf.json` at the repository root has every run, with
the compiler versions and the build commands.

| Task | C (gcc) | C (clang) | C++ | Rust | Java | OCaml | Python | Vx | Vx / fastest |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| binary-trees | 0.637 | 0.948 | **0.523** | 0.840 | 1.583 | 1.914 | 11.59 | 0.532 | 1.02 |
| fannkuch-redux | 2.186 | **1.968** | 3.241 | 3.285 | 6.537 | 6.627 | 101.74 | 2.112 | 1.07 |
| fasta | 0.716 | 0.715 | **0.647** | **0.647** | 2.494 | 2.716 | 15.80 | 0.718 | 1.11 |
| k-nucleotide | 1.686 | 3.493 | 1.004 | 0.937 | 2.777 | 20.81 | 93.57 | **0.906** | 0.97 |
| mandelbrot | 0.668 | 0.702 | **0.512** | 0.562 | 2.238 | 3.879 | 87.12 | 0.527 | 1.03 |
| n-body | 1.377 | 1.422 | **1.357** | 1.457 | 2.344 | 2.357 | 146.11 | 1.468 | 1.08 |
| pidigits | **0.510** | **0.510** | 0.573 | 0.565 | 5.414 | 1.529 | 0.801 | 0.512 | 1.00 |
| regex-redux | 0.731 | 0.723 | 0.883 | **0.646** | 2.845 | 1.427 | 1.356 | 0.652 | 1.01 |
| reverse-complement | 0.758 | 0.762 | 0.895 | 0.835 | 2.912 | 1.865 | 3.189 | **0.655** | 0.86 |
| spectral-norm | 0.209 | 0.219 | **0.161** | 0.167 | 0.436 | 2.003 | 28.10 | 0.171 | 1.06 |

All the programs gave the expected output. Vx is the fastest in two tasks, and within 3% of the
fastest in four. binary-trees is one of the four, and it was at 1.51 in the run of 2026-12-04,
with Vx 414bb296a. Vx is 6% to 11% behind in four tasks:

- fannkuch-redux: with Vx 4cb0292cf, the program runs the same 52.1 G instructions as with Vx
  ea0d9e8ca, and takes 5% more cycles. The cause is probably the place of the flip loop in
  memory, which the notes below say moves the time by 5%.
- fasta: Vx takes the same time as the two C programs. From Vx 540bd39f3, Vx is the fastest in
  fasta. The run below shows it.
- n-body: the C, C++ and Rust programs find 1/sqrt with an approximate `f32` instruction
  (vx-lang/Vx#4394).
- spectral-norm: Vx was 4% behind C++ in the run of 2026-12-04. Vx ea0d9e8ca and 4cb0292cf run
  the same number of instructions in the same number of cycles.

A run of fasta only, on 2026-12-07, with Vx 540bd39f3 and the program of SpeedTest 526787c. CPUs
8-11, 5 rounds, load average 1.5 to 1.7. The times are medians, in seconds.
`runs/bg-2026-12-07-vx-540bd39f3-fasta.json` has every run.

| Task | C (gcc) | C (clang) | C++ | Rust | Vx | Vx / fastest |
|---|---:|---:|---:|---:|---:|---:|
| fasta | 0.719 | 0.719 | 0.647 | 0.647 | **0.508** | 0.79 |

## Which program

For each task and language, the program is the fastest one on the site: status 0, the largest
n, the shortest elapsed time. If it does not build here, or gives a wrong output at the small n
below, the suite takes the next fastest. The last table lists each skipped program and why.

## How they build and run

- The flags are the site's, from the make log on each program's page. The site builds for
  `-march=ivybridge` (Rust: `-C target-cpu=ivybridge`). Here every program builds with
  `-march=native` (Rust: `-C target-cpu=native`, OCaml: `-ccopt -march=native`).
- The C, clang and C++ mandelbrot programs also get `-ffp-contract=off`. With `-march=native`
  the compilers fuse a multiply and an add into an FMA, which the site's CPU does not have.
  That moves the pixel c = -i out of the set, and the n=200 check fails. This happens for every
  C and C++ mandelbrot program we tried, not only the fastest.
- Each program runs on 4 CPUs (`taskset -c`, `--cpus`, default 10-13), like the site's 4-core
  machine. Choose 4 CPUs that no other process uses. Some
  programs count the 16 CPUs of this machine and start more threads or processes than on the
  site: revcomp gcc-7 and clang-7, and the Python fannkuchredux, regexredux and revcomp.
- Rust: one Cargo package per program, in a workspace (`Cargo.toml`, `Cargo.lock`). Each crate
  is the newest version released before 2025-02-19, the date of the site's Rust measurements.
  The exception is spin: crates.io yanked 0.9.8, so fasta uses 0.9.9. rug links the system's
  GMP.
- C knucleotide uses `include/khash.h` from [klib](https://github.com/attractivechaos/klib),
  MIT license, commit 5fc2090766753bdaa9e53e0cc0734b285a891c85 (the last one that changed it).
- Java knucleotide needs fastutil-8.3.1.jar. `bg.py` downloads it from Maven Central into
  `build/` and checks its sha256.
- OCaml pidigits and regexredux need zarith 1.14 and re 1.13.2, the newest in opam before the
  site's OCaml measurements (2025-01-10). `bg.py` installs them with opam, in its own root
  under `build/`, with the system's OCaml 5.4.0.
- Python needs no extra module. The programs run with the system's `python3 -OO`.

## Inputs and checks

- knucleotide reads the output of `fasta 25000000`, and regexredux reads `fasta 5000000`. The
  site's data gives n=100000001 for revcomp, and its revcomp output starts as the reverse
  complement of `fasta 100000001` does. So revcomp reads `fasta 100000001` (1.0 GB). `bg.py`
  makes these files in `build/` with the C fasta program, once.
- `bg.py --check` runs each program at a small n and compares its output with the site's file
  for that n (`<task>/<n>_out`, and `<task>-input1000.txt` for the input).
- `expected.json` has the sha256 of the output at the full n. It is the output of the C (gcc)
  program, and every program in the table gave the same bytes. Each timed run checks it.
- The site checks mandelbrot only at n=200. A correct program can differ at n=16000 in a pixel
  where rounding decides. So for mandelbrot `bg.py` records the sha256 and the number of bytes
  that differ from the C (gcc) program, and does not stop. With `-ffp-contract=off`, all the
  programs here, Vx too, give the same bytes at n=16000.

## The programs

| task | C (gcc) | C (clang) | C++ (g++) | Rust | Java | OCaml | Python |
|---|---|---|---|---|---|---|---|
| binarytrees | gcc-2 | clang-2 | gpp-7 | rust-5 | javavm-7 | ocaml-2 | python3-4 |
| fannkuchredux | gcc-6 | clang-6 | gpp-6 | rust-6 | javavm-1 | ocaml-3 | python3-4 |
| fasta | gcc-3 | clang-3 | gpp-9 | rust-7 | javavm-4 | ocaml-6 | python3-3 |
| knucleotide | gcc-1 | clang-1 | gpp-2 | rust-7 | javavm-1 | ocaml-1 | python3-8 |
| mandelbrot | gcc-6 | clang-9 | gpp-1 | rust-4 | javavm-2 | ocaml-1 | python3-2 |
| nbody | gcc-9 | clang-9 | gpp-0 | rust-9 | javavm-4 | ocaml-1 | python3-1 |
| pidigits | gcc-2 | clang-2 | gpp-4 | rust-4 | javavm-1 | ocaml-5 | python3-3 |
| regexredux | gcc-5 | clang-5 | gpp-6 | rust-7 | javavm-3 | ocaml-3 | python3-2 |
| revcomp | gcc-7 | clang-7 | gpp-2 | rust-1 | javavm-6 | ocaml-1 | python3-5 |
| spectralnorm | gcc-6 | clang-6 | gpp-6 | rust-6 | javavm-3 | ocaml-2 | python3-4 |

The clang programs are the site's gcc programs of the same number.

## Skipped programs

| skipped | reason |
|---|---|
| mandelbrot gpp-4 | It rounds the height up to a multiple of `std::thread::hardware_concurrency()`, which is 16 here and 4 on the site. At n=200 it prints a 200x208 image. |
| fasta javavm-6, javavm-5 | They always write at least 6 blocks of 1024 lines, so at n=1000 the output is too long. Both are right at n=250000. |
| fasta python3-5 | Python 3.14 starts multiprocessing workers with `forkserver`, not `fork` as Python 3.13 (the site's) did. The workers do not see the globals the program set, and the output stops after the first sequence. |
| knucleotide python3-3, python3-9, python3-4 | The same Python 3.14 change: the workers fail with KeyError or NameError. |
| knucleotide ocaml-3, ocaml-2 | Wrong percentages at n=1000. ocaml-3 is right at n=250000 and at the full n. |
| mandelbrot python3-7 | 5 bytes differ from the site's output at n=200. |
| pidigits javavm-3, javavm-4, javavm-2 | They need native code from the site's `Include/java` folder, which is not in the zip. javavm-3 and javavm-2 need a JNI library, and javavm-4 needs GMP bindings made by jextract. |
| regexredux javavm-2 | It needs PCRE2 bindings made by jextract, from the same folder. |

All three Python pidigits programs give a wrong last line at n=27: they do not pad a line of
fewer than 10 digits. The full n, 10000, has no such line. So the suite uses the fastest,
python3-3.

## The Vx programs

Each `<task>/vx/<task>.vx` uses the algorithm of the site's fastest programs. Its first lines say
how. They need Vx 91b92ad58 or later: vx-lang/Vx#4379 for the vector methods, vx-lang/Vx#4434
for `reverse`, `select` and `lookup` of vectors, and vx-lang/Vx#4440 for `Stdin::read_append`.
fannkuch-redux needs Vx ad5a31578 or later, for `lookup_or_zero` (vx-lang/Vx#4468).
binary-trees needs Vx d8a8afda3 or later, for `RefArena` (vx-lang/Vx#4498).
n-body needs Vx 414bb296a or later, for vectors in struct fields and through references
(vx-lang/Vx#4565).
`bg.py` builds each one with `vxc -O3 -c` and links it with the release `libvx_std_core.a`.

- The work goes to one task per CPU with `run_jobs` from `std::sync::jobs`.
  `available_parallelism` gives the number of CPUs.
- pidigits calls GMP, and regexredux calls PCRE2 with its JIT, through `extern "C"`. The C, C++
  and Rust programs call the same libraries.
- mandelbrot keeps the 8 pixels of a byte in a `<8 x f64>`, and makes the byte with
  `to_bitmask`, as the C++ program does with AVX-512. In spectral-norm, arrays of 8 values give
  LLVM 8-wide AVX-512 code.
- fannkuch-redux keeps a permutation in the lanes of a `<16 x u8>`, as the C program does, and
  flips it with `lookup_or_zero`, one `pshufb` on x86-64. Each step makes the permutation after
  the next one before it flips. The place of the flip loop in memory moves the time by 5%.
- n-body keeps the position and the velocity of each body in a `<4 x f64>`, as the C, C++ and
  Rust programs keep them in AVX vectors. The 10 squared distances of a step go into three
  vectors, so a step takes three vector square roots. From Vx f70c012f8 (vx-lang/Vx#4568), LLVM
  adds the lanes of four vectors with `vhaddpd`, as the C++ program does by hand. The C, C++ and
  Rust programs find 1/sqrt with an approximate `f32` instruction. Vx has no approximate 1/sqrt
  yet (vx-lang/Vx#4394).
- binary-trees keeps the nodes in a `RefArena` from `std::arena`, as the C, C++ and Rust programs
  use the arenas of APR, `std::pmr` and bumpalo. A node holds references to its children. There is
  one job for each CPU, and each job keeps one arena for all of its trees, as the C++ program
  keeps one memory pool for each thread. A node makes its right subtree first, so `check` reads
  the arena in one pass. From Vx 4cb0292cf, vxc inlines the recursion into itself two levels
  deep, as GCC does for the C and C++ programs (vx-lang/Vx#4420). A `&` parameter is also
  `noalias` from then on, so a function reads the fields of the arena once, not after each call
  (vx-lang/Vx#4632).
- k-nucleotide uses the standard `HashMap`, with `u32` keys for short sequences and `u64` keys
  for long ones. From Vx 16a969988 (vx-lang/Vx#4460), a search of the map starts at the slot of
  its hash, as in Rust's hashbrown, and k-nucleotide takes about 10% less time.
  reverse-complement and k-nucleotide read their input 64 KiB at a time with
  `Stdin::read_append`, as the C and Rust programs do. regex-redux reads all of it with
  `read_to_end`. k-nucleotide turns 16 letters at a time into codes with `lookup`.
- fasta finds each letter in a table of 139968 bytes, as the C program gcc-3 does. Each random
  number comes from the one before it, so the time is the chain of `(s * IA + IC) % IM`. From
  Vx 540bd39f3 (vx-lang/Vx#4752), vxc computes this remainder with two multiplications in a row,
  not three. It does this only when it can prove that `s * IA + IC` stays below 2^32, so the
  program starts with `*seed % IM`. The Vx program uses one thread. The C++ and Rust programs
  use two threads. While one thread turns a block of random numbers into letters, the other
  thread makes the next block.

