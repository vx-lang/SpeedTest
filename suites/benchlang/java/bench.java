static final int PRIMES_LIMIT = 8_000_000;
static final int FIBONACCI_N = 43;
static final int MANDEL_SIZE = 2048;
static final int MANDEL_MAX_ITER = 256;
static final int TREE_MIN_DEPTH = 4;
static final int TREE_LONG_DEPTH = 20;
static final int TREE_SHORT_MAX = 16;
static final int KNUC_LENGTH = 3_000_000;
static final int KNUC_SEED = 123456789;
static final int KNUC_PROBES = 1024;
static final String KNUC_QUERY = "GGTATTTTAATTTATAGT";
static final int TEXT_ROUNDS = 2000;
static final int TEXT_TOKENS = 4096;
static final int TEXT_SEED = 521288629;
static final int DISPATCH_CALLS = 64_000_000;
static final int DISPATCH_SEED = 88675123;
static final int DISPATCH_OBJECTS = 64;

static void report(String name, long checksum, double secs) {
    System.out.printf(Locale.ROOT, "%s %d %.3f%n", name, checksum, secs);
}

static int xorshift(int x) {
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    return x;
}

static boolean isPrime(int n) {
    if (n < 2) return false;
    if (n < 4) return true;
    if (n % 2 == 0 || n % 3 == 0) return false;
    for (int i = 5; i * i <= n; i += 6)
        if (n % i == 0 || n % (i + 2) == 0) return false;
    return true;
}

static long benchPrimes(int limit) {
    long count = 0;
    for (int i = 2; i < limit; i++)
        if (isPrime(i)) count++;
    return count;
}

static long fib(int n) { return n < 2 ? n : fib(n - 1) + fib(n - 2); }

static long benchMandelbrot(int size) {
    long checksum = 0;
    for (int py = 0; py < size; py++) {
        double cy = (double) py / size * 3.0 - 1.5;
        for (int px = 0; px < size; px++) {
            double cx = (double) px / size * 3.0 - 2.0;
            double zx = 0.0, zy = 0.0;
            int iter = 0;
            while (iter < MANDEL_MAX_ITER && zx * zx + zy * zy <= 4.0) {
                double nx = zx * zx - zy * zy + cx;
                zy = 2.0 * zx * zy + cy;
                zx = nx;
                iter++;
            }
            checksum += iter;
        }
    }
    return checksum;
}

record Node(Node left, Node right, long item) {}

static Node makeTree(long item, int depth) {
    if (depth == 0) return new Node(null, null, item);
    return new Node(makeTree(2 * item + 1, depth - 1), makeTree(2 * item + 2, depth - 1), item);
}

static long checkTree(Node n) {
    if (n.left() == null) return n.item();
    return n.item() + checkTree(n.left()) + checkTree(n.right());
}

static long benchBinaryTrees(int longDepth, int shortMax) {
    long checksum = 0;
    var longLived = makeTree(0, longDepth);
    for (int d = TREE_MIN_DEPTH; d <= shortMax; d += 2) {
        int iters = 1 << (shortMax - d + TREE_MIN_DEPTH);
        for (int i = 0; i < iters; i++)
            checksum += checkTree(makeTree(i + 1, d));
        checksum += checkTree(longLived);
    }
    return checksum;
}

static long benchKnucleotide(int length) {
    int[] ks = {1, 2, 3, 4, 6, 12, 18};
    var buf = new char[length];
    int x = KNUC_SEED;
    for (int i = 0; i < length; i++) {
        x = xorshift(x);
        int r = x >>> 24;
        buf[i] = r < 77 ? 'A' : r < 128 ? 'C' : r < 179 ? 'G' : 'T';
    }
    var seq = new String(buf);
    int step = (length - 18) / (KNUC_PROBES - 1);
    long checksum = 0;
    for (int k : ks) {
        var counts = new HashMap<String, Integer>();
        for (int i = 0; i + k <= length; i++)
            counts.merge(seq.substring(i, i + k), 1, Integer::sum);
        checksum += counts.size();
        for (int c : counts.values())
            checksum += (long) c * c;
        for (int j = 0; j < KNUC_PROBES; j++)
            checksum += (long) (j + 1) * counts.getOrDefault(seq.substring(j * step, j * step + k), 0);
        checksum += counts.getOrDefault(KNUC_QUERY.substring(0, k), 0);
    }
    return checksum;
}

static long benchText(int rounds, int tokens) {
    var buf = new StringBuilder();
    int x = TEXT_SEED;
    long total = 0;
    long sum = 0;
    for (int r = 0; r < rounds; r++) {
        buf.setLength(0);
        for (int i = 0; i < tokens; i++) {
            x = xorshift(x);
            int v = (x >>> 4) >>> ((x & 7) * 4);
            if ((x & 8) != 0) v = -v;
            if (i > 0) buf.append(' ');
            buf.append(v);
        }
        total += buf.length();
        for (var token : buf.toString().split(" "))
            sum += Integer.parseInt(token);
    }
    return total + Math.abs(sum);
}

interface Op { int apply(int a); }

record Add(int p) implements Op { public int apply(int a) { return a + p; } }
record Xor(int p) implements Op { public int apply(int a) { return a ^ p; } }
record Mul(int p) implements Op { public int apply(int a) { return a * p; } }
record Shift(int p) implements Op { public int apply(int a) { return (a ^ (a >>> 5)) + p; } }
record Rotate(int p) implements Op { public int apply(int a) { return ((a << 3) | (a >>> 29)) ^ p; } }
record Not(int p) implements Op { public int apply(int a) { return ~a + p; } }

static Op makeOp(int kind, int p) {
    return switch (kind) {
        case 0 -> new Add(p);
        case 1 -> new Xor(p);
        case 2 -> new Mul(p);
        case 3 -> new Shift(p);
        case 4 -> new Rotate(p);
        default -> new Not(p);
    };
}

static long benchDispatch(int calls) {
    var ops = new Op[DISPATCH_OBJECTS];
    int x = DISPATCH_SEED;
    for (int i = 0; i < DISPATCH_OBJECTS; i++) {
        x = xorshift(x);
        ops[i] = makeOp(i % 6, (x >>> 16) | 1);
    }
    int acc = x;
    long total = 0;
    for (int i = 0; i < calls; i++) {
        acc = ops[((acc >>> 16) ^ acc ^ i) & (DISPATCH_OBJECTS - 1)].apply(acc);
        total += acc & 0xFF;
    }
    return total + (acc & 0xFFFFFFFFL);
}

void main() {
    long t, r;
    t = System.nanoTime(); r = benchPrimes(PRIMES_LIMIT);                          report("primes", r, (System.nanoTime() - t) / 1e9);
    t = System.nanoTime(); r = fib(FIBONACCI_N);                                   report("fib", r, (System.nanoTime() - t) / 1e9);
    t = System.nanoTime(); r = benchMandelbrot(MANDEL_SIZE);                       report("mandelbrot", r, (System.nanoTime() - t) / 1e9);
    t = System.nanoTime(); r = benchBinaryTrees(TREE_LONG_DEPTH, TREE_SHORT_MAX);  report("binarytrees", r, (System.nanoTime() - t) / 1e9);
    t = System.nanoTime(); r = benchKnucleotide(KNUC_LENGTH);                      report("knucleotide", r, (System.nanoTime() - t) / 1e9);
    t = System.nanoTime(); r = benchText(TEXT_ROUNDS, TEXT_TOKENS);                report("text", r, (System.nanoTime() - t) / 1e9);
    t = System.nanoTime(); r = benchDispatch(DISPATCH_CALLS);                      report("dispatch", r, (System.nanoTime() - t) / 1e9);
}
