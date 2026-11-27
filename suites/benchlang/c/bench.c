#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

constexpr int PRIMES_LIMIT    = 8000000;
constexpr int FIBONACCI_N     = 43;
constexpr int MANDEL_SIZE     = 2048;
constexpr int MANDEL_MAX_ITER = 256;
constexpr int TREE_MIN_DEPTH  = 4;
constexpr int TREE_LONG_DEPTH = 20;
constexpr int TREE_SHORT_MAX  = 16;
constexpr int KNUC_LENGTH     = 3000000;
constexpr uint32_t KNUC_SEED  = 123456789u;
constexpr int KNUC_PROBES     = 1024;
constexpr char KNUC_QUERY[] = "GGTATTTTAATTTATAGT";
constexpr int TEXT_ROUNDS     = 2000;
constexpr int TEXT_TOKENS     = 4096;
constexpr uint32_t TEXT_SEED  = 521288629u;
constexpr int DISPATCH_CALLS  = 64000000;
constexpr uint32_t DISPATCH_SEED = 88675123u;
constexpr int DISPATCH_OBJECTS = 64;
constexpr int DISPATCH_KINDS  = 6;

static double now() {
    struct timespec t;
    timespec_get(&t, TIME_MONOTONIC);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static void report(const char *name, long long checksum, double secs) {
    printf("%s %lld %.3f\n", name, checksum, secs);
}

static uint32_t xorshift(uint32_t x) {
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    return x;
}

static bool is_prime(int n) {
    if (n < 2) return false;
    if (n < 4) return true;
    if (n % 2 == 0 || n % 3 == 0) return false;
    for (int i = 5; i * i <= n; i += 6)
        if (n % i == 0 || n % (i + 2) == 0) return false;
    return true;
}

static long long bench_primes(int limit) {
    long long count = 0;
    for (int i = 2; i < limit; i++)
        if (is_prime(i)) count++;
    return count;
}

static long long fib(int n) { return n < 2 ? n : fib(n - 1) + fib(n - 2); }

static long long bench_mandelbrot(int size) {
    long long checksum = 0;
    for (int py = 0; py < size; py++) {
        double cy = (double)py / size * 3.0 - 1.5;
        for (int px = 0; px < size; px++) {
            double cx = (double)px / size * 3.0 - 2.0;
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

typedef struct Node { struct Node *left, *right; long long item; } Node;

static Node *make_tree(long long item, int depth) {
    Node *n = malloc(sizeof(Node));
    n->item = item;
    if (depth == 0) { n->left = n->right = nullptr; return n; }
    n->left = make_tree(2 * item + 1, depth - 1);
    n->right = make_tree(2 * item + 2, depth - 1);
    return n;
}

static long long check_tree(const Node *n) {
    if (!n->left) return n->item;
    return n->item + check_tree(n->left) + check_tree(n->right);
}

static void free_tree(Node *n) {
    if (n->left) { free_tree(n->left); free_tree(n->right); }
    free(n);
}

static long long bench_binary_trees(int long_depth, int short_max) {
    long long checksum = 0;
    Node *long_lived = make_tree(0, long_depth);
    for (int d = TREE_MIN_DEPTH; d <= short_max; d += 2) {
        int iters = 1 << (short_max - d + TREE_MIN_DEPTH);
        for (int i = 0; i < iters; i++) {
            Node *t = make_tree(i + 1, d);
            checksum += check_tree(t);
            free_tree(t);
        }
        checksum += check_tree(long_lived);
    }
    free_tree(long_lived);
    return checksum;
}

typedef struct { const char *key; int count; } KEntry;
typedef struct { KEntry *slots; size_t cap, used; int k; } KTable;

static uint32_t fnv1a(const char *s, int k) {
    uint32_t h = 2166136261u;
    for (int i = 0; i < k; i++) { h ^= (unsigned char)s[i]; h *= 16777619u; }
    return h;
}

static size_t ktable_probe(const KEntry *slots, size_t cap, const char *key, int k) {
    size_t j = fnv1a(key, k) & (cap - 1);
    while (slots[j].key && memcmp(slots[j].key, key, k) != 0) j = (j + 1) & (cap - 1);
    return j;
}

static void ktable_grow(KTable *t) {
    size_t cap = t->cap * 2;
    KEntry *slots = calloc(cap, sizeof(KEntry));
    for (size_t i = 0; i < t->cap; i++)
        if (t->slots[i].key) slots[ktable_probe(slots, cap, t->slots[i].key, t->k)] = t->slots[i];
    free(t->slots);
    t->slots = slots;
    t->cap = cap;
}

static KEntry *ktable_get(KTable *t, const char *key) {
    size_t j = ktable_probe(t->slots, t->cap, key, t->k);
    if (t->slots[j].key) return &t->slots[j];
    if ((t->used + 1) * 2 > t->cap) {
        ktable_grow(t);
        j = ktable_probe(t->slots, t->cap, key, t->k);
    }
    t->slots[j].key = key;
    t->used++;
    return &t->slots[j];
}

static long long ktable_count(const KTable *t, const char *key) {
    const KEntry *e = &t->slots[ktable_probe(t->slots, t->cap, key, t->k)];
    return e->key ? e->count : 0;
}

static long long bench_knucleotide(int length) {
    static const int ks[] = {1, 2, 3, 4, 6, 12, 18};
    char *seq = malloc(length);
    uint32_t x = KNUC_SEED;
    for (int i = 0; i < length; i++) {
        x = xorshift(x);
        uint32_t r = x >> 24;
        seq[i] = r < 77 ? 'A' : r < 128 ? 'C' : r < 179 ? 'G' : 'T';
    }
    int step = (length - 18) / (KNUC_PROBES - 1);
    long long checksum = 0;
    for (size_t ki = 0; ki < sizeof ks / sizeof ks[0]; ki++) {
        int k = ks[ki];
        KTable t = { calloc(16, sizeof(KEntry)), 16, 0, k };
        for (int i = 0; i + k <= length; i++) ktable_get(&t, seq + i)->count++;
        checksum += t.used;
        for (size_t i = 0; i < t.cap; i++)
            if (t.slots[i].key) checksum += (long long)t.slots[i].count * t.slots[i].count;
        for (int j = 0; j < KNUC_PROBES; j++)
            checksum += (long long)(j + 1) * ktable_count(&t, seq + (size_t)j * step);
        checksum += ktable_count(&t, KNUC_QUERY);
        free(t.slots);
    }
    free(seq);
    return checksum;
}

static long long bench_text(int rounds, int tokens) {
    size_t cap = 16;
    char *buf = malloc(cap);
    uint32_t x = TEXT_SEED;
    long long total = 0;
    long long sum = 0;
    for (int r = 0; r < rounds; r++) {
        size_t len = 0;
        for (int i = 0; i < tokens; i++) {
            x = xorshift(x);
            int v = (int)((x >> 4) >> ((x & 7) * 4));
            if (x & 8) v = -v;
            if (len + 16 > cap) {
                cap *= 2;
                buf = realloc(buf, cap);
            }
            if (i > 0) buf[len++] = ' ';
            len += (size_t)snprintf(buf + len, cap - len, "%d", v);
        }
        buf[len] = '\0';
        total += (long long)len;
        for (char *tok = strtok(buf, " "); tok; tok = strtok(nullptr, " "))
            sum += strtol(tok, nullptr, 10);
    }
    free(buf);
    return total + (sum < 0 ? -sum : sum);
}

typedef struct Op { uint32_t (*apply)(const struct Op *, uint32_t); uint32_t p; } Op;

static uint32_t op_add(const Op *o, uint32_t a) { return a + o->p; }
static uint32_t op_xor(const Op *o, uint32_t a) { return a ^ o->p; }
static uint32_t op_mul(const Op *o, uint32_t a) { return (uint32_t)(((uint64_t)a * o->p) & 0xFFFFFFFFu); }
static uint32_t op_shift(const Op *o, uint32_t a) { return (a ^ (a >> 5)) + o->p; }
static uint32_t op_rotate(const Op *o, uint32_t a) { return ((a << 3) | (a >> 29)) ^ o->p; }
static uint32_t op_not(const Op *o, uint32_t a) { return (a ^ 0xFFFFFFFFu) + o->p; }

static long long bench_dispatch(int calls) {
    static uint32_t (*const kinds[DISPATCH_KINDS])(const Op *, uint32_t) =
        {op_add, op_xor, op_mul, op_shift, op_rotate, op_not};
    Op *ops[DISPATCH_OBJECTS];
    uint32_t x = DISPATCH_SEED;
    for (int i = 0; i < DISPATCH_OBJECTS; i++) {
        x = xorshift(x);
        ops[i] = malloc(sizeof(Op));
        ops[i]->apply = kinds[i % DISPATCH_KINDS];
        ops[i]->p = (x >> 16) | 1u;
    }
    uint32_t acc = x;
    long long total = 0;
    for (int i = 0; i < calls; i++) {
        const Op *o = ops[((acc >> 16) ^ acc ^ (uint32_t)i) & (DISPATCH_OBJECTS - 1)];
        acc = o->apply(o, acc);
        total += acc & 0xFF;
    }
    for (int i = 0; i < DISPATCH_OBJECTS; i++) free(ops[i]);
    return total + acc;
}

int main() {
    double t;
    long long r;
    t = now(); r = bench_primes(PRIMES_LIMIT);                          report("primes", r, now() - t);
    t = now(); r = fib(FIBONACCI_N);                                  report("fib", r, now() - t);
    t = now(); r = bench_mandelbrot(MANDEL_SIZE);                       report("mandelbrot", r, now() - t);
    t = now(); r = bench_binary_trees(TREE_LONG_DEPTH, TREE_SHORT_MAX); report("binarytrees", r, now() - t);
    t = now(); r = bench_knucleotide(KNUC_LENGTH);                      report("knucleotide", r, now() - t);
    t = now(); r = bench_text(TEXT_ROUNDS, TEXT_TOKENS);                report("text", r, now() - t);
    t = now(); r = bench_dispatch(DISPATCH_CALLS);                      report("dispatch", r, now() - t);
    return 0;
}
