# benchLANG

The 7 workloads of [benchLANG](https://github.com/GlebOlsen/benchLANG) by Gleb Olsen, MIT
license (`LICENSE.benchLANG`). The programs in `c/`, `cpp/`, `rust/`, `java/`, `ocaml/` and
`python/` are copies of commit dfc89ca7b9e6 (2026-11-15), with no changes. `bench.py` builds
them with the flags of benchLANG's `run_benchmarks.sh`.

`vx/bench.vx` is the Vx program. It follows the Rust program line by line, with these
differences:

- **dispatch:** Vx has no trait objects. The 6 kinds of object are an enum, and each call is a
  `match`. The other languages make a virtual call, so this row does not measure the same work.
- **binary trees:** `Box` has no safe way to reach its value yet, so `node` reads it in
  `unsafe`.
- **k-nucleotide:** missing. Vx's standard library has no `HashMap` for byte-string keys yet
  (vx-lang/Vx#2152), and benchLANG allows only the standard library's map.
