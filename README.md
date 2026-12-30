<div align="center">

# ⚡ SpeedTest

**How fast is [Vx](https://github.com/vx-lang/Vx)?**

Each task of the Computer Language Benchmarks Game, with one program per language from the site,
built and timed on one machine.

![The Benchmarks Game: 10 tasks](https://img.shields.io/badge/Benchmarks%20Game-10%20tasks-2a78d6)
![Languages: 8](https://img.shields.io/badge/languages-8-2a78d6)
![Last run: 2026-12-07](https://img.shields.io/badge/last%20run-2026--12--07-52514e)
![Machine: Intel Xeon 6975P-C](https://img.shields.io/badge/machine-Intel%20Xeon%206975P--C-52514e)

</div>

## 🏁 The result

We measured all the numbers on an Intel Xeon 6975P-C with 16 CPUs
and 61.8 GiB, on Ubuntu 26.04 LTS. Each program ran on the same 4 CPUs of that machine.

> **Vx is the fastest in 6 of the 10 tasks.** In two of them, binary-trees and fannkuch-redux,
> Vx is ahead by less than 0.2%, so these two are ties. In the other 4 tasks, Vx takes at most
> 3.1% more time than the fastest program: in mandelbrot, Vx takes 0.528 s and C++ 0.512 s.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/vx-against-the-fastest-dark.svg">
  <img alt="A bar for each task: the time of Vx against the time of the fastest other program. Vx takes less time in fasta (21.4%), k-nucleotide (6.7%), reverse-complement (6.3%), n-body (4.1%), fannkuch-redux and binary-trees (0.1%). Vx takes more time in regex-redux (0.1%), pidigits (0.6%), spectral-norm (1.4%) and mandelbrot (3.1%)." src="images/vx-against-the-fastest-light.svg">
</picture>

## 🏆 All the languages

For each task, the time of a language divided by the time of the fastest program in that task.
The table gives the geometric mean of the 10 ratios. 1.000 means the fastest in every task.

| | Language | Geometric mean of time ÷ fastest time | Fastest in |
|---|---|---:|---:|
| 🥇 | Vx | 1.005 | 6 of 10 |
| 🥈 | C++ | 1.175 | 2 of 10 |
| 🥉 | Rust | 1.181 | 1 of 10 |
| 4 | C (gcc) | 1.239 | 1 of 10 |
| 5 | C (clang) | 1.392 | 0 of 10 |
| 6 | Java | 3.802 | 0 of 10 |
| 7 | OCaml | 4.652 | 0 of 10 |
| 8 | Python | 26.937 | 0 of 10 |

## ⏱️ Every time

The median time of each program, in seconds. 🥇 marks the fastest program of each task. The last
column is the time of Vx divided by the time of the fastest other program.

| Task | C (gcc) | C (clang) | C++ | Rust | Java | OCaml | Python | Vx | Vx ÷ fastest other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| binary-trees | 0.647 | 0.947 | 0.534 | 0.844 | 1.432 | 1.975 | 11.53 | 🥇 **0.533** | 1.00 |
| fannkuch-redux | 2.192 | 1.983 | 3.258 | 3.307 | 6.532 | 6.633 | 102.13 | 🥇 **1.980** | 1.00 |
| fasta | 0.710 | 0.710 | 0.646 | 0.650 | 2.494 | 2.706 | 15.72 | 🥇 **0.507** | 0.79 |
| k-nucleotide | 1.671 | 3.638 | 1.000 | 0.968 | 2.784 | 21.23 | 93.90 | 🥇 **0.904** | 0.93 |
| mandelbrot | 0.666 | 0.697 | 🥇 **0.512** | 0.558 | 2.226 | 3.863 | 87.92 | 0.528 | 1.03 |
| n-body | 1.381 | 1.429 | 1.361 | 1.454 | 2.337 | 2.354 | 145.20 | 🥇 **1.306** | 0.96 |
| pidigits | 🥇 **0.510** | 0.510 | 0.571 | 0.562 | 5.437 | 1.519 | 0.803 | 0.513 | 1.01 |
| regex-redux | 0.736 | 0.734 | 0.912 | 🥇 **0.659** | 2.928 | 1.454 | 1.356 | 0.660 | 1.00 |
| reverse-complement | 0.714 | 0.704 | 0.789 | 0.627 | 2.774 | 1.632 | 3.031 | 🥇 **0.587** | 0.94 |
| spectral-norm | 0.211 | 0.220 | 🥇 **0.161** | 0.163 | 0.434 | 1.978 | 28.26 | 0.163 | 1.01 |

Over the 10 tasks, the time of Vx divided by the time of the fastest other program has a
geometric mean of 0.964. It goes from 0.786 (fasta) to 1.031 (mandelbrot).

<details>
<summary><b>The fastest, the median and the slowest run of each program</b></summary>

Each cell is fastest · median · slowest, in seconds. Load from other work on the machine made a
few runs slow, for example the slowest C reverse-complement run (7.02 s). The median leaves
out one slow round.

| Task | C (gcc) | C (clang) | C++ | Rust | Java | OCaml | Python | Vx |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| binary-trees | 0.642 · 0.647 · 0.648 | 0.944 · 0.947 · 0.953 | 0.521 · 0.534 · 0.534 | 0.820 · 0.844 · 0.852 | 1.371 · 1.432 · 1.731 | 1.971 · 1.975 · 2.044 | 11.45 · 11.53 · 11.55 | 0.528 · 0.533 · 0.553 |
| fannkuch-redux | 2.190 · 2.192 · 2.199 | 1.980 · 1.983 · 1.985 | 3.239 · 3.258 · 3.263 | 3.301 · 3.307 · 3.312 | 6.359 · 6.532 · 6.585 | 6.627 · 6.633 · 6.690 | 101.84 · 102.13 · 104.81 | 1.953 · 1.980 · 2.472 |
| fasta | 0.706 · 0.710 · 0.714 | 0.709 · 0.710 · 0.712 | 0.641 · 0.646 · 0.647 | 0.641 · 0.650 · 0.652 | 2.483 · 2.494 · 2.509 | 2.692 · 2.706 · 2.720 | 15.69 · 15.72 · 15.85 | 0.499 · 0.507 · 0.519 |
| k-nucleotide | 1.669 · 1.671 · 2.230 | 3.609 · 3.638 · 3.721 | 0.967 · 1.000 · 1.013 | 0.935 · 0.968 · 1.240 | 2.747 · 2.784 · 2.826 | 20.69 · 21.23 · 21.65 | 93.23 · 93.90 · 94.50 | 0.899 · 0.904 · 2.075 |
| mandelbrot | 0.663 · 0.666 · 0.668 | 0.694 · 0.697 · 0.698 | 0.509 · 0.512 · 0.515 | 0.550 · 0.558 · 0.568 | 2.217 · 2.226 · 2.233 | 3.859 · 3.863 · 3.882 | 87.08 · 87.92 · 88.86 | 0.521 · 0.528 · 0.577 |
| n-body | 1.369 · 1.381 · 1.381 | 1.423 · 1.429 · 1.432 | 1.358 · 1.361 · 1.364 | 1.450 · 1.454 · 1.462 | 2.315 · 2.337 · 2.713 | 2.351 · 2.354 · 2.370 | 145.10 · 145.20 · 146.73 | 1.305 · 1.306 · 1.315 |
| pidigits | 0.509 · 0.510 · 0.513 | 0.508 · 0.510 · 0.513 | 0.570 · 0.571 · 0.572 | 0.561 · 0.562 · 0.571 | 5.370 · 5.437 · 5.442 | 1.504 · 1.519 · 1.546 | 0.798 · 0.803 · 0.854 | 0.510 · 0.513 · 0.523 |
| regex-redux | 0.724 · 0.736 · 0.872 | 0.729 · 0.734 · 0.759 | 0.859 · 0.912 · 0.932 | 0.638 · 0.659 · 0.679 | 2.891 · 2.928 · 2.961 | 1.421 · 1.454 · 1.465 | 1.328 · 1.356 · 1.416 | 0.652 · 0.660 · 0.665 |
| reverse-complement | 0.687 · 0.714 · 7.024 | 0.699 · 0.704 · 0.705 | 0.765 · 0.789 · 0.794 | 0.620 · 0.627 · 0.652 | 2.710 · 2.774 · 2.891 | 1.530 · 1.632 · 1.869 | 3.018 · 3.031 · 3.075 | 0.561 · 0.587 · 0.592 |
| spectral-norm | 0.210 · 0.211 · 0.242 | 0.220 · 0.220 · 0.380 | 0.160 · 0.161 · 0.162 | 0.162 · 0.163 · 0.165 | 0.428 · 0.434 · 0.446 | 1.963 · 1.978 · 1.996 | 28.13 · 28.26 · 28.68 | 0.161 · 0.163 · 0.198 |

</details>

## 🔧 Setup

**What all the programs share**

| | |
|---|---|
| Machine | Intel Xeon 6975P-C, 16 CPUs, 61.8 GiB, Ubuntu 26.04 LTS, Linux 7.0.0-1014-aws |
| CPUs | 4 CPUs (8, 9, 11 and 12, with `taskset -c`) |
| Rounds | 3. spectral-norm ran again with 5 rounds, because load spikes made two of its first 3 rounds slow |
| Order | first to last in one round, last to first in the next |
| Load | a load average of at most 4.0 before each run (3.0 for spectral-norm) |
| Output | the sha256 of each output must match `expected.json` (mandelbrot: see the suite's README) |

**What differs**

| Language | Compiler or runtime | Program |
|---|---|---|
| C (gcc) | gcc 15.2.0, the site's flags with `-march=native` | a C program from the site, chosen by the site's ranking |
| C (clang) | clang 22.1.8, the same flags | the same C programs |
| C++ | g++ 15.2.0, the site's flags with `-march=native` | a C++ program from the site, chosen by the site's ranking |
| Rust | rustc 1.98.1, the site's flags with `-C target-cpu=native` | a Rust program from the site, chosen by the site's ranking |
| Java | OpenJDK 25.0.5.1 | a Java program from the site, chosen by the site's ranking |
| OCaml | OCaml 5.4.0, the site's flags with `-ccopt -march=native` | an OCaml program from the site, chosen by the site's ranking |
| Python | Python 3.14.4, `python3 -OO` | a Python program from the site, chosen by the site's ranking |
| Vx | vxc 2c531c738, `vxc -O3` | written for this repository, with the algorithms of those programs |

Vx 2c531c738 is Vx main 59791f94d with the commits of vx-lang/Vx#4784, #4791 and #4794. These
three are on Vx main now. The other programs come from the site's source zip, at commit
40296663ed35 (2025-03-07). [`suites/benchmarksgame/README.md`](suites/benchmarksgame/README.md)
tells which program each language uses and why, how each Vx program works, and which Vx change
made each task faster.

## ▶️ Run it yourself

```sh
# Check each program at a small n against the site's output files.
python3 bg.py --vx-root ~/Vx --check

# The run above: all the tasks, then spectral-norm again.
python3 bg.py --vx-root ~/Vx --cpus 8,9,11,12 --rounds 3 --max-load 4 --output runs/bg.json
python3 bg.py --vx-root ~/Vx --cpus 8,9,11,12 --tasks spectralnorm --rounds 5 --max-load 3 \
    --output runs/bg-spectralnorm.json

# The tables and the chart of this page.
python3 report.py runs/bg.json runs/bg-spectralnorm.json
```

`bg.py` needs a Vx checkout with a release build (`target/release/vxc` and
`libvx_std_core.a`) and the compilers in the table. Choose 4 CPUs that no other process uses.
[`runs/`](runs/) has every run of the tables, with the build commands and the compiler versions.

## 📁 What is here

| Path | What it holds |
|---|---|
| [`suites/benchmarksgame/`](suites/benchmarksgame/) | the 10 tasks: the site's programs and a Vx program for each |
| [`suites/benchlang/`](suites/benchlang/) | the 7 workloads of [benchLANG](https://github.com/GlebOlsen/benchLANG), with a Vx port. This page has no run of it yet |
| [`suites/primes/`](suites/primes/) | single-threaded sieves of Eratosthenes for GitHub Primes, in Vx and C |
| [`bg.py`](bg.py), [`bench.py`](bench.py) | build and time the Benchmarks Game and benchLANG |
| [`report.py`](report.py) | makes the tables and the chart of this page from the run files |
| [`runs/`](runs/) | every run, as JSON |

The programs of the Benchmarks Game have the 3-clause BSD license
([`LICENSE.benchmarksgame`](suites/benchmarksgame/LICENSE.benchmarksgame)). The benchLANG
programs have the MIT license ([`LICENSE.benchLANG`](suites/benchlang/LICENSE.benchLANG)).
