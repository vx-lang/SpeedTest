#!/usr/bin/env python3
"""Build and time the benchLANG programs of each language, and save every run as JSON.

Each program prints one line per workload: `name checksum seconds`. Each workload must give the
same checksum in every language, or the run stops. The programs run one at a time on one CPU, in
alternating order between rounds: first to last, then last to first.

Usage:
  bench.py --vx-root ~/Vx --rounds 3 --cpu 14 --output runs/run.json
  bench.py --only c,rust,vx --rounds 1
"""

import argparse
import datetime
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUITE = HERE / "suites" / "benchlang"
BUILD = HERE / "build" / "benchlang"
WORKLOADS = ["primes", "fib", "mandelbrot", "binarytrees", "knucleotide", "text", "dispatch"]

# The flags of benchLANG's run_benchmarks.sh, so that each language builds as it does there.
C_FLAGS = ["-O3", "-march=native", "-flto", "-funroll-loops", "-ffp-contract=off", "-s"]


def languages(vx_root, vx_runtime, vxc):
    return {
        "c": {
            "name": "C (gcc)",
            "build": [["gcc", "-std=c23", *C_FLAGS, "{src}/bench.c", "-o", "{out}/bench"]],
            "run": ["{out}/bench"],
            "version": ["gcc", "--version"],
        },
        "c-clang": {
            "name": "C (clang)",
            "build": [["clang", "-std=c23", *C_FLAGS, "{suite}/c/bench.c", "-o", "{out}/bench"]],
            "run": ["{out}/bench"],
            "version": ["clang", "--version"],
            "src": "c",
        },
        "cpp": {
            "name": "C++",
            "build": [["g++", "-std=c++23", *C_FLAGS, "-D_GLIBCXX_ASSERTIONS", "{src}/bench.cpp",
                       "-o", "{out}/bench"]],
            "run": ["{out}/bench"],
            "version": ["g++", "--version"],
        },
        "rust": {
            "name": "Rust",
            "build": [["rustc", "--edition", "2024", "-C", "opt-level=3", "-C", "lto=fat",
                       "-C", "target-cpu=native", "-C", "codegen-units=1", "-C", "panic=abort",
                       "-C", "strip=symbols", "{src}/bench.rs", "-o", "{out}/bench"]],
            "run": ["{out}/bench"],
            "version": ["rustc", "--version"],
        },
        "vx": {
            "name": "Vx",
            # vxc resolves `import core::..` against the Vx checkout, so it runs from there.
            "build": [[vxc, "-O3", "-c", "{src}/bench.vx", "-o", "{out}/bench.o"],
                      ["cc", "{out}/bench.o", str(vx_runtime / "libvx_std_core.a"), "-lm",
                       "-lpthread", "-ldl", "-s", "-o", "{out}/bench"]],
            "build_cwd": str(vx_root),
            "run": ["{out}/bench"],
            "version": [vxc, "--version"],
        },
        "java": {
            "name": "Java",
            "build": [["javac", "-d", "{out}", "{src}/bench.java"]],
            "run": ["java", "-cp", "{out}", "bench"],
            "version": ["java", "--version"],
        },
        "ocaml": {
            "name": "OCaml",
            # ocamlopt writes its object files next to the source, so it builds in a copy.
            "copy": True,
            "build": [["ocamlopt", "-inline", "200", "-nodynlink", "monotonic.c", "bench.ml",
                       "-o", "bench", "-ccopt", "-s"]],
            "build_cwd": "{out}",
            "run": ["{out}/bench"],
            "version": ["ocamlopt", "--version"],
        },
        "python": {
            "name": "Python",
            "build": [],
            "run": ["python3", "{src}/bench.py"],
            "version": ["python3", "--version"],
        },
    }


def fill(args, **names):
    return [a.format(**names) for a in args]


def first_line(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        text = (out.stdout or out.stderr).strip().splitlines()
        return text[0] if text else ""
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"unknown ({e})"


def git_commit(path):
    out = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True,
                         text=True)
    return out.stdout.strip()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(key, lang):
    src_dir = SUITE / lang.get("src", key)
    out = BUILD / key
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    if lang.get("copy"):
        for f in src_dir.iterdir():
            shutil.copy(f, out / f.name)
    names = {"src": str(src_dir), "out": str(out), "suite": str(SUITE)}
    cwd = lang.get("build_cwd", str(out)).format(**names)
    start = time.monotonic()
    for step in lang["build"]:
        cmd = fill(step, **names)
        res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        if res.returncode != 0:
            sys.exit(f"{key}: the build failed:\n{' '.join(cmd)}\n{res.stdout}{res.stderr}")
    seconds = time.monotonic() - start
    files = sorted(p for p in src_dir.iterdir() if p.is_file())
    return {
        "build_commands": [fill(s, **names) for s in lang["build"]],
        "build_seconds": round(seconds, 3),
        "sources": {p.name: sha256(p) for p in files},
        "run_command": fill(lang["run"], **names),
    }


def load_average():
    return float(Path("/proc/loadavg").read_text().split()[0])


def wait_until_quiet(max_load, cooldown):
    time.sleep(cooldown)
    waited = 0
    while load_average() > max_load:
        time.sleep(5)
        waited += 5
    return waited


def run_once(cmd, cpu):
    res = subprocess.run(["taskset", "-c", str(cpu), *cmd], capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"{' '.join(cmd)} exited with {res.returncode}:\n{res.stderr}")
    results = {}
    for line in res.stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[0] in WORKLOADS:
            results[parts[0]] = {"checksum": int(parts[1]), "seconds": float(parts[2])}
    return results


def machine():
    model = ""
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            model = line.split(":", 1)[1].strip()
            break
    return {
        "cpu": model,
        "cpus": os.cpu_count(),
        "kernel": platform.release(),
        "os": first_line(["sh", "-c", ". /etc/os-release && echo $PRETTY_NAME"]),
        "memory_gib": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--vx-root", type=Path, default=Path.home() / "Vx")
    p.add_argument("--vxc", type=Path, help="the vxc to use (default: VX_ROOT/target/release/vxc)")
    p.add_argument("--vx-runtime", type=Path,
                   help="the folder of the release libvx_std_core.a (default: VX_ROOT/target/release)")
    p.add_argument("--only", help="comma-separated keys, for example c,rust,vx")
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--cpu", type=int, default=14)
    p.add_argument("--max-load", type=float, default=1.5,
                   help="wait before each run until the 1-minute load average is below this")
    p.add_argument("--cooldown", type=float, default=2.0, help="seconds to pause before each run")
    p.add_argument("--output", type=Path)
    args = p.parse_args()

    vx_root = args.vx_root.expanduser().resolve()
    vx_runtime = (args.vx_runtime or vx_root / "target" / "release").expanduser().resolve()
    vxc = (args.vxc or vx_root / "target" / "release" / "vxc").expanduser().resolve()
    langs = languages(vx_root, vx_runtime, str(vxc))
    keys = args.only.split(",") if args.only else list(langs)
    for k in keys:
        if k not in langs:
            sys.exit(f"unknown language {k}; known: {', '.join(langs)}")

    record = {
        "suite": "benchlang",
        "date": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "machine": machine(),
        "cpu_pinned": args.cpu,
        "rounds": args.rounds,
        "max_load": args.max_load,
        "speedtest_commit": git_commit(HERE),
        "vx_commit": git_commit(vx_root),
        "languages": {},
        "runs": [],
    }
    for k in keys:
        info = build(k, langs[k])
        info["name"] = langs[k]["name"]
        info["version"] = first_line(langs[k]["version"])
        record["languages"][k] = info
        print(f"built {k}: {info['version']} ({info['build_seconds']} s)", flush=True)

    expected = {}
    for r in range(1, args.rounds + 1):
        order = keys if r % 2 == 1 else list(reversed(keys))
        for k in order:
            waited = wait_until_quiet(args.max_load, args.cooldown)
            load = load_average()
            results = run_once(record["languages"][k]["run_command"], args.cpu)
            for w, res in results.items():
                if w in expected and expected[w][1] != res["checksum"]:
                    sys.exit(f"{k} {w}: checksum {res['checksum']}, but {expected[w][0]} gave "
                             f"{expected[w][1]}")
                expected.setdefault(w, (k, res["checksum"]))
                record["runs"].append({"round": r, "language": k, "workload": w,
                                       "seconds": res["seconds"], "checksum": res["checksum"],
                                       "load_before": load, "waited_seconds": waited})
            line = " ".join(f"{w}={results[w]['seconds']:.3f}" for w in WORKLOADS if w in results)
            print(f"round {r} {k}: {line}", flush=True)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(record, indent=1) + "\n")
        print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
