# The Benchmarks Game

The 10 tasks of [The Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/).
The programs come from the site's source zip, at commit 40296663ed35 (2025-03-07) of
[its repository](https://salsa.debian.org/benchmarksgame-team/benchmarksgame). They have the
3-clause BSD license in `LICENSE.benchmarksgame`. Each file has the site's content with no
change. Only the name changed, for example `nbody.gcc-9.gcc` became `nbody/c/nbody.gcc-9.c`.

`bg.py` at the repository root builds and times them. `<task>/vx/<task>.vx` is the Vx program,
which the last section explains.

## Results

The newest run, on 2026-12-04, with Vx 414bb296a. Intel Xeon 6975P-C, CPUs 8-11
(`taskset -c 8-11`), 3 rounds. Before each run, the load average was 1.5 to 4.0. Each time is
the median of the 3 rounds, in seconds, and the fastest is in bold. The last column is the Vx
time divided by the time of the fastest other program. `runs/bg-2026-12-04-vx-414bb296a.json`
at the repository root has every run, with the compiler versions and the build commands.

| Task | C (gcc) | C (clang) | C++ | Rust | Java | OCaml | Python | Vx | Vx / fastest |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| binary-trees | 0.634 | 0.964 | **0.531** | 0.846 | 1.337 | 1.918 | 11.65 | 0.803 | 1.51 |
| fannkuch-redux | 2.191 | **1.980** | 3.248 | 3.294 | 6.625 | 6.632 | 101.66 | 2.007 | 1.01 |
| fasta | 0.711 | 0.710 | 0.645 | **0.643** | 2.514 | 2.704 | 15.65 | 0.714 | 1.11 |
| k-nucleotide | 1.696 | 3.490 | 0.994 | **0.936** | 2.782 | 20.89 | 92.45 | 0.937 | 1.00 |
| mandelbrot | 0.666 | 0.700 | **0.504** | 0.565 | 2.234 | 3.873 | 87.81 | 0.515 | 1.02 |
| n-body | 1.372 | 1.414 | **1.350** | 1.436 | 2.304 | 2.339 | 144.02 | 1.461 | 1.08 |
| pidigits | **0.506** | 0.506 | 0.567 | 0.558 | 5.238 | 1.509 | 0.791 | 0.509 | 1.01 |
| regex-redux | 0.734 | 0.721 | 0.856 | 0.656 | 2.805 | 1.409 | 1.272 | **0.650** | 0.99 |
| reverse-complement | 0.748 | 0.728 | 0.935 | 0.837 | 2.845 | 1.537 | 3.108 | **0.643** | 0.88 |
| spectral-norm | 0.214 | 0.218 | **0.161** | 0.164 | 0.442 | 1.965 | 28.00 | 0.167 | 1.04 |

All the programs gave the expected output. In round 1, reverse-complement was slow for several
languages (C 6.97 s, Vx 2.56 s). The median is the middle value, so these slow runs do not
change the table. Vx is the fastest in two tasks, and within 4% of the fastest in five. It is 8%
or more behind in three:

- binary-trees: GCC inlines the recursion of the C++ and gcc C programs into itself, and LLVM
  does not (vx-lang/Vx#4420).
- fasta: Vx takes the same time as the two C programs.
- n-body: the C, C++ and Rust programs find 1/sqrt with an approximate `f32` instruction
  (vx-lang/Vx#4394).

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
  keeps one memory pool for each thread. GCC inlines the recursion of the C and C++ programs into
  itself, and LLVM does not (vx-lang/Vx#4420). So C++ and gcc C are still faster.
- k-nucleotide uses the standard `HashMap`, with `u32` keys for short sequences and `u64` keys
  for long ones. From Vx 16a969988 (vx-lang/Vx#4460), a search of the map starts at the slot of
  its hash, as in Rust's hashbrown, and k-nucleotide takes about 10% less time.
  reverse-complement and k-nucleotide read their input 64 KiB at a time with
  `Stdin::read_append`, as the C and Rust programs do. regex-redux reads all of it with
  `read_to_end`. k-nucleotide turns 16 letters at a time into codes with `lookup`.

