from time import perf_counter as now

PRIMES_LIMIT = 8_000_000
FIBONACCI_N = 43
MANDEL_SIZE = 2048
MANDEL_MAX_ITER = 256
TREE_MIN_DEPTH = 4
TREE_LONG_DEPTH = 20
TREE_SHORT_MAX = 16
KNUC_LENGTH = 3_000_000
KNUC_SEED = 123456789
KNUC_PROBES = 1024
KNUC_QUERY = "GGTATTTTAATTTATAGT"
TEXT_ROUNDS = 2000
TEXT_TOKENS = 4096
TEXT_SEED = 521288629
DISPATCH_CALLS = 64_000_000
DISPATCH_SEED = 88675123
DISPATCH_OBJECTS = 64
M32 = 0xFFFFFFFF


def report(name, checksum, secs):
    print(f"{name} {checksum} {secs:.3f}")


def is_prime(n):
    if n < 2:
        return False
    if n < 4:
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


def bench_primes(limit):
    count = 0
    for i in range(2, limit):
        if is_prime(i):
            count += 1
    return count


def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


def bench_mandelbrot(size):
    checksum = 0
    for py in range(size):
        cy = py / size * 3.0 - 1.5
        for px in range(size):
            cx = px / size * 3.0 - 2.0
            zx = zy = 0.0
            it = 0
            while it < MANDEL_MAX_ITER and zx * zx + zy * zy <= 4.0:
                nx = zx * zx - zy * zy + cx
                zy = 2.0 * zx * zy + cy
                zx = nx
                it += 1
            checksum += it
    return checksum


class Node:
    __slots__ = ("left", "right", "item")

    def __init__(self, left, right, item):
        self.left = left
        self.right = right
        self.item = item


def make_tree(item, depth):
    if depth == 0:
        return Node(None, None, item)
    return Node(make_tree(2 * item + 1, depth - 1), make_tree(2 * item + 2, depth - 1), item)


def check_tree(n):
    if n.left is None:
        return n.item
    return n.item + check_tree(n.left) + check_tree(n.right)


def bench_binary_trees(long_depth, short_max):
    checksum = 0
    long_lived = make_tree(0, long_depth)
    for d in range(TREE_MIN_DEPTH, short_max + 1, 2):
        iters = 1 << (short_max - d + TREE_MIN_DEPTH)
        for i in range(iters):
            checksum += check_tree(make_tree(i + 1, d))
        checksum += check_tree(long_lived)
    return checksum


def bench_knucleotide(length):
    buf = bytearray(length)
    x = KNUC_SEED
    for i in range(length):
        x ^= (x << 13) & M32
        x ^= x >> 17
        x ^= (x << 5) & M32
        r = x >> 24
        buf[i] = 65 if r < 77 else 67 if r < 128 else 71 if r < 179 else 84
    seq = buf.decode()
    step = (length - 18) // (KNUC_PROBES - 1)
    checksum = 0
    for k in (1, 2, 3, 4, 6, 12, 18):
        counts = {}
        for i in range(length - k + 1):
            key = seq[i:i + k]
            counts[key] = counts.get(key, 0) + 1
        checksum += len(counts)
        for c in counts.values():
            checksum += c * c
        for j in range(KNUC_PROBES):
            checksum += (j + 1) * counts.get(seq[j * step:j * step + k], 0)
        checksum += counts.get(KNUC_QUERY[:k], 0)
    return checksum


def bench_text(rounds, tokens):
    x = TEXT_SEED
    total = 0
    acc = 0
    for _ in range(rounds):
        parts = []
        for i in range(tokens):
            x ^= (x << 13) & M32
            x ^= x >> 17
            x ^= (x << 5) & M32
            v = (x >> 4) >> ((x & 7) * 4)
            if x & 8:
                v = -v
            if i > 0:
                parts.append(" ")
            parts.append(str(v))
        buf = "".join(parts)
        total += len(buf)
        for token in buf.split(" "):
            acc += int(token)
    return total + abs(acc)


class OpAdd:
    __slots__ = ("p",)

    def __init__(self, p):
        self.p = p

    def apply(self, a):
        return (a + self.p) & M32


class OpXor:
    __slots__ = ("p",)

    def __init__(self, p):
        self.p = p

    def apply(self, a):
        return a ^ self.p


class OpMul:
    __slots__ = ("p",)

    def __init__(self, p):
        self.p = p

    def apply(self, a):
        return (a * self.p) & M32


class OpShift:
    __slots__ = ("p",)

    def __init__(self, p):
        self.p = p

    def apply(self, a):
        return ((a ^ (a >> 5)) + self.p) & M32


class OpRotate:
    __slots__ = ("p",)

    def __init__(self, p):
        self.p = p

    def apply(self, a):
        return (((a << 3) & M32) | (a >> 29)) ^ self.p


class OpNot:
    __slots__ = ("p",)

    def __init__(self, p):
        self.p = p

    def apply(self, a):
        return ((a ^ M32) + self.p) & M32


def bench_dispatch(calls):
    kinds = (OpAdd, OpXor, OpMul, OpShift, OpRotate, OpNot)
    ops = []
    x = DISPATCH_SEED
    for i in range(DISPATCH_OBJECTS):
        x ^= (x << 13) & M32
        x ^= x >> 17
        x ^= (x << 5) & M32
        ops.append(kinds[i % len(kinds)]((x >> 16) | 1))
    acc = x
    total = 0
    for i in range(calls):
        acc = ops[((acc >> 16) ^ acc ^ i) & 63].apply(acc)
        total += acc & 255
    return total + acc


def main():
    t = now(); r = bench_primes(PRIMES_LIMIT);                          report("primes", r, now() - t)
    t = now(); r = fib(FIBONACCI_N);                                    report("fib", r, now() - t)
    t = now(); r = bench_mandelbrot(MANDEL_SIZE);                       report("mandelbrot", r, now() - t)
    t = now(); r = bench_binary_trees(TREE_LONG_DEPTH, TREE_SHORT_MAX); report("binarytrees", r, now() - t)
    t = now(); r = bench_knucleotide(KNUC_LENGTH);                      report("knucleotide", r, now() - t)
    t = now(); r = bench_text(TEXT_ROUNDS, TEXT_TOKENS);                report("text", r, now() - t)
    t = now(); r = bench_dispatch(DISPATCH_CALLS);                      report("dispatch", r, now() - t)


if __name__ == "__main__":
    main()
