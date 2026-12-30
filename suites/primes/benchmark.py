#!/usr/bin/env python3
"""Build, check, and time the tests in suites/primes (Linux, needs taskset)."""
import argparse
import datetime
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = ROOT / "build" / "primes"


def discover():
    tests = {}
    for manifest in sorted(HERE.glob("*/test.json")):
        tests[manifest.parent.name] = json.loads(manifest.read_text())
    return tests


def select(value, available, kind):
    if value is None:
        return list(available)
    chosen = value.split(",")
    unknown = [x for x in chosen if x not in available]
    if unknown:
        raise SystemExit(f"Unknown {kind}: {', '.join(unknown)}. Available: {', '.join(available)}")
    return chosen


def build(test, name, impl, vxc):
    source = (HERE / test / impl["source"]).resolve()
    output = BUILD / test / name
    output.parent.mkdir(parents=True, exist_ok=True)
    if impl["language"] == "vx":
        command = [vxc, "-O3", "--action", "emit-exe", str(source), "-o", str(output)]
    elif impl["language"] == "c":
        command = [os.environ.get("CC", "gcc"), "-O3", *impl.get("flags", []),
                   str(source), "-o", str(output), *impl.get("libs", [])]
    elif "build" in impl:
        values = {"source": str(source), "output": str(output), "vxc": vxc}
        command = [part.format(**values) for part in impl["build"]]
    else:
        raise SystemExit(f"{test}/{name}: unsupported language {impl['language']}; provide a build command")
    subprocess.run(command, check=True)
    return output, command


def prime_counts(limits):
    n = max(limits)
    flags = bytearray(b"\x01") * (n + 1)
    flags[0:2] = b"\x00\x00"
    for i in range(2, int(n ** 0.5) + 1):
        if flags[i]:
            flags[i * i:n + 1:i] = b"\x00" * (((n - i * i) // i) + 1)
    counts = {}
    ordered = sorted(set(limits))
    count = 0
    pos = 0
    for limit in ordered:
        count += sum(flags[pos:limit + 1])
        pos = limit + 1
        counts[limit] = count
    return counts


def version(command):
    try:
        p = subprocess.run(command, text=True, capture_output=True)
        return (p.stdout or p.stderr).splitlines()[0]
    except (OSError, IndexError):
        return "unknown"


def main():
    tests = discover()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="list available tests")
    parser.add_argument("--tests", help="comma-separated test names (default: all)")
    parser.add_argument("--impl", help="comma-separated implementation names, for example vx,c")
    parser.add_argument("--cpu", type=int, help="CPU to pin to (default: lowest available CPU)")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--vxc", default=os.environ.get("VXC", "vxc"), help="Vx compiler")
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--check", action="store_true", help="build and check counts without timing")
    parser.add_argument("--output", type=Path, default=BUILD / "results.json")
    args = parser.parse_args()

    if args.list:
        for name, test in tests.items():
            print(f"{name}: {test.get('description', '')} [{', '.join(test['implementations'])}]")
        return
    if args.rounds < 1:
        parser.error("--rounds must be at least 1")

    available = os.sched_getaffinity(0)
    cpu = min(available) if args.cpu is None else args.cpu
    if cpu not in available:
        parser.error(f"CPU {cpu} is not available")
    if os.sep in args.vxc:
        args.vxc = str(Path(args.vxc).resolve())

    selected = select(args.tests, tests, "test")
    programs = []
    for test in selected:
        impls = tests[test]["implementations"]
        if args.impl is None:
            names = list(impls)
        else:
            requested = args.impl.split(",")
            names = [n for n in impls if n in requested]
        for name in names:
            impl = impls[name]
            exe, command = build(test, name, impl, args.vxc)
            programs.append((test, name, impl, exe, command))
    if not programs:
        raise SystemExit("No implementations selected")
    if args.impl:
        missing = set(args.impl.split(",")) - {p[1] for p in programs}
        if missing:
            raise SystemExit("Unknown implementation: " + ", ".join(sorted(missing)))
    if args.build_only:
        for test, name, _, exe, _ in programs:
            print(f"{test}/{name}: {exe.relative_to(ROOT)}")
        return

    pin = ["taskset", "-c", str(cpu)]
    limits = [limit for test in selected for limit in tests[test].get("check_limits", [])]
    expected = prime_counts(limits) if limits else {}
    for test, name, impl, exe, _ in programs:
        if impl.get("check_count", False):
            for limit in tests[test].get("check_limits", []):
                p = subprocess.run([*pin, str(exe), str(limit)], text=True,
                                   capture_output=True, check=True)
                want = f"Primes up to and including {limit}: {expected[limit]}"
                if p.stdout.strip() != want:
                    raise SystemExit(f"{test}/{name}: expected {want!r}, got {p.stdout.strip()!r}")
            print(f"{test}/{name}: checks passed", flush=True)
    if args.check:
        return

    runs = []
    for r in range(args.rounds):
        order = programs if r % 2 == 0 else list(reversed(programs))
        for test, name, impl, exe, _ in order:
            p = subprocess.run([*pin, str(exe)], text=True, capture_output=True, check=True)
            lines = [line for line in p.stdout.splitlines() if ";" in line]
            if not lines:
                raise SystemExit(f"{test}/{name}: no benchmark output\n{p.stdout}")
            fields = lines[-1].split(";")
            passes, seconds = int(fields[1]), float(fields[2])
            minimum = tests[test].get("minimum_seconds", 5)
            if passes <= 0 or seconds < minimum:
                raise SystemExit(f"{test}/{name}: invalid timing: {lines[-1]}")
            row = dict(round=r + 1, test=test, implementation=name, passes=passes,
                       seconds=seconds, passes_per_second=passes / seconds,
                       output=p.stdout.strip())
            runs.append(row)
            print(json.dumps(row), flush=True)

    medians = {}
    for test, name, _, _, _ in programs:
        median = statistics.median(x["passes_per_second"] for x in runs
                                   if x["test"] == test and x["implementation"] == name)
        medians.setdefault(test, {})[name] = median
        print(f"{test}/{name}: median {median:,.0f} passes/s")

    model = platform.processor()
    with open("/proc/cpuinfo") as f:
        for line in f:
            if line.startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    data = dict(
        date=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        cpu=model, pinned_cpu=cpu, load_average=os.getloadavg(),
        compilers={"vx": version([args.vxc, "--version"]),
                   "c": version([os.environ.get("CC", "gcc"), "--version"])},
        builds={f"{t}/{n}": [str(c).replace(str(ROOT) + os.sep, "") for c in cmd]
                for t, n, _, _, cmd in programs},
        medians=medians, runs=runs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode or 1)
