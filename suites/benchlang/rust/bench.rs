use std::collections::HashMap;
use std::fmt::Write;
use std::time::Instant;

const PRIMES_LIMIT: i32 = 8_000_000;
const FIBONACCI_N: i32 = 43;
const MANDEL_SIZE: usize = 2048;
const MANDEL_MAX_ITER: i32 = 256;
const TREE_MIN_DEPTH: i32 = 4;
const TREE_LONG_DEPTH: i32 = 20;
const TREE_SHORT_MAX: i32 = 16;
const KNUC_LENGTH: usize = 3_000_000;
const KNUC_SEED: u32 = 123_456_789;
const KNUC_PROBES: usize = 1024;
const KNUC_QUERY: &str = "GGTATTTTAATTTATAGT";
const TEXT_ROUNDS: usize = 2000;
const TEXT_TOKENS: usize = 4096;
const TEXT_SEED: u32 = 521_288_629;
const DISPATCH_CALLS: u32 = 64_000_000;
const DISPATCH_SEED: u32 = 88_675_123;
const DISPATCH_OBJECTS: usize = 64;
const DISPATCH_KINDS: usize = 6;

fn run(name: &str, bench: impl FnOnce() -> i64) {
    let t = Instant::now();
    let checksum = bench();
    let secs = t.elapsed().as_secs_f64();
    println!("{name} {checksum} {secs:.3}");
}

fn xorshift(mut x: u32) -> u32 {
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    x
}

fn is_prime(n: i32) -> bool {
    if n < 2 { return false; }
    if n < 4 { return true; }
    if n % 2 == 0 || n % 3 == 0 { return false; }
    let mut i = 5;
    while i * i <= n {
        if n % i == 0 || n % (i + 2) == 0 { return false; }
        i += 6;
    }
    true
}

fn bench_primes(limit: i32) -> i64 {
    (2..limit).filter(|&i| is_prime(i)).count() as i64
}

fn fib(n: i32) -> i64 {
    if n < 2 { n as i64 } else { fib(n - 1) + fib(n - 2) }
}

fn bench_mandelbrot(size: usize) -> i64 {
    let mut checksum = 0;
    for py in 0..size {
        let cy = py as f64 / size as f64 * 3.0 - 1.5;
        for px in 0..size {
            let cx = px as f64 / size as f64 * 3.0 - 2.0;
            let (mut zx, mut zy) = (0.0f64, 0.0f64);
            let mut iter = 0;
            while iter < MANDEL_MAX_ITER && zx * zx + zy * zy <= 4.0 {
                let nx = zx * zx - zy * zy + cx;
                zy = 2.0 * zx * zy + cy;
                zx = nx;
                iter += 1;
            }
            checksum += iter as i64;
        }
    }
    checksum
}

struct Node {
    left: Option<Box<Node>>,
    right: Option<Box<Node>>,
    item: i64,
}

fn make_tree(item: i64, depth: i32) -> Box<Node> {
    let mut n = Box::new(Node { left: None, right: None, item });
    if depth > 0 {
        n.left = Some(make_tree(2 * item + 1, depth - 1));
        n.right = Some(make_tree(2 * item + 2, depth - 1));
    }
    n
}

fn check_tree(n: &Node) -> i64 {
    match (&n.left, &n.right) {
        (Some(l), Some(r)) => n.item + check_tree(l) + check_tree(r),
        _ => n.item,
    }
}

fn bench_binary_trees(long_depth: i32, short_max: i32) -> i64 {
    let mut checksum = 0;
    let long_lived = make_tree(0, long_depth);
    for d in (TREE_MIN_DEPTH..=short_max).step_by(2) {
        let iters = 1 << (short_max - d + TREE_MIN_DEPTH);
        for i in 0..iters {
            let t = make_tree(i as i64 + 1, d);
            checksum += check_tree(&t);
        }
        checksum += check_tree(&long_lived);
    }
    checksum
}

fn bench_knucleotide(length: usize) -> i64 {
    let mut seq = vec![0u8; length];
    let mut x = KNUC_SEED;
    for c in seq.iter_mut() {
        x = xorshift(x);
        let r = x >> 24;
        *c = if r < 77 { b'A' } else if r < 128 { b'C' } else if r < 179 { b'G' } else { b'T' };
    }
    let step = (length - 18) / (KNUC_PROBES - 1);
    let mut checksum = 0;
    for k in [1, 2, 3, 4, 6, 12, 18] {
        let mut counts: HashMap<&[u8], i32> = HashMap::new();
        for i in 0..=length - k {
            *counts.entry(&seq[i..i + k]).or_default() += 1;
        }
        let lookup = |key: &[u8]| counts.get(key).copied().unwrap_or(0) as i64;
        checksum += counts.len() as i64;
        for &c in counts.values() {
            checksum += c as i64 * c as i64;
        }
        for j in 0..KNUC_PROBES {
            checksum += (j as i64 + 1) * lookup(&seq[j * step..j * step + k]);
        }
        checksum += lookup(&KNUC_QUERY.as_bytes()[..k]);
    }
    checksum
}

fn bench_text(rounds: usize, tokens: usize) -> i64 {
    let mut buf = String::new();
    let mut x = TEXT_SEED;
    let mut total = 0i64;
    let mut sum = 0i64;
    for _ in 0..rounds {
        buf.clear();
        for i in 0..tokens {
            x = xorshift(x);
            let mut v = ((x >> 4) >> ((x & 7) * 4)) as i32;
            if x & 8 != 0 { v = -v; }
            if i > 0 { buf.push(' '); }
            write!(buf, "{v}").unwrap();
        }
        total += buf.len() as i64;
        for token in buf.split(' ') {
            sum += token.parse::<i32>().unwrap() as i64;
        }
    }
    total + sum.abs()
}

trait Op {
    fn apply(&self, a: u32) -> u32;
}

struct Add { p: u32 }
struct Xor { p: u32 }
struct Mul { p: u32 }
struct Shift { p: u32 }
struct Rotate { p: u32 }
struct Not { p: u32 }

impl Op for Add {
    fn apply(&self, a: u32) -> u32 { a.wrapping_add(self.p) }
}

impl Op for Xor {
    fn apply(&self, a: u32) -> u32 { a ^ self.p }
}

impl Op for Mul {
    fn apply(&self, a: u32) -> u32 { a.wrapping_mul(self.p) }
}

impl Op for Shift {
    fn apply(&self, a: u32) -> u32 { (a ^ (a >> 5)).wrapping_add(self.p) }
}

impl Op for Rotate {
    fn apply(&self, a: u32) -> u32 { ((a << 3) | (a >> 29)) ^ self.p }
}

impl Op for Not {
    fn apply(&self, a: u32) -> u32 { (!a).wrapping_add(self.p) }
}

fn bench_dispatch(calls: u32) -> i64 {
    let mut x = DISPATCH_SEED;
    let mut ops: Vec<Box<dyn Op>> = Vec::new();
    for i in 0..DISPATCH_OBJECTS {
        x = xorshift(x);
        let p = (x >> 16) | 1;
        ops.push(match i % DISPATCH_KINDS {
            0 => Box::new(Add { p }),
            1 => Box::new(Xor { p }),
            2 => Box::new(Mul { p }),
            3 => Box::new(Shift { p }),
            4 => Box::new(Rotate { p }),
            _ => Box::new(Not { p }),
        });
    }
    let mut acc = x;
    let mut total = 0i64;
    for i in 0..calls {
        let idx = ((acc >> 16) ^ acc ^ i) as usize & (DISPATCH_OBJECTS - 1);
        acc = ops[idx].apply(acc);
        total += (acc & 255) as i64;
    }
    total + acc as i64
}

fn main() {
    run("primes", || bench_primes(PRIMES_LIMIT));
    run("fib", || fib(FIBONACCI_N));
    run("mandelbrot", || bench_mandelbrot(MANDEL_SIZE));
    run("binarytrees", || bench_binary_trees(TREE_LONG_DEPTH, TREE_SHORT_MAX));
    run("knucleotide", || bench_knucleotide(KNUC_LENGTH));
    run("text", || bench_text(TEXT_ROUNDS, TEXT_TOKENS));
    run("dispatch", || bench_dispatch(DISPATCH_CALLS));
}
