# benchLANG

The 7 workloads of [benchLANG](https://github.com/GlebOlsen/benchLANG) by Gleb Olsen, MIT
license (`LICENSE.benchLANG`). The programs in `c/`, `cpp/`, `rust/`, `java/`, `ocaml/` and
`python/` are copies of commit dfc89ca7b9e6 (2026-11-15), with no changes. `bench.py` builds
them with the flags of benchLANG's `run_benchmarks.sh`.

`vx/bench.vx` is the Vx program. It follows the Rust program line by line. It needs Vx PRs
#4219, #4220, #4223 and #4224, which are not merged yet.

One workload differs: in **dispatch**, Vx has no trait objects. The 6 kinds of object are an
enum, and each call is a `match`. The other languages make a virtual call, so this row does not
measure the same work.

In **k-nucleotide**, the Vx key is a struct that borrows its bytes from the sequence and hashes
and compares them, as Rust's `&[u8]` key does. The map is the standard library's `HashMap`.
