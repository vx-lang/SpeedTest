#!/usr/bin/env python3
"""Build and time the Benchmarks Game programs of each language, and save every run as JSON.

Each run is one program for one task. The script times the run itself, and checks the sha256 of
its output against suites/benchmarksgame/expected.json. A wrong output stops the script. Each
program runs on 4 CPUs (taskset), like the 4-core machine of the Benchmarks Game. The order of
the programs alternates between rounds: first to last, then last to first.

The site checks mandelbrot only at n=200, and the correct programs differ at the full n in the
pixels where rounding decides. So for mandelbrot the script records the sha256 and the number of
bytes that differ from the output of the C (gcc) program, and does not stop.

Usage:
  bg.py --vx-root ~/Vx --rounds 3 --output runs/bg.json
  bg.py --only c,rust,vx --tasks nbody,fasta --rounds 1
  bg.py --check    # run each program once at a small n and compare with the site's output file
"""

import argparse
import datetime
import hashlib
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUITE = HERE / "suites" / "benchmarksgame"
BUILD = HERE / "build" / "benchmarksgame"
EXPECTED = SUITE / "expected.json"

# The command line of each task on the site. "input" is the n of the fasta output that the
# program reads from stdin. "small" is the small check: the arguments (or the input file) and the
# site's output file.
TASKS = {
    "binarytrees": {"args": ["21"], "small": (["10"], None, "10_out")},
    "fannkuchredux": {"args": ["12"], "small": (["7"], None, "7_out")},
    "fasta": {"args": ["25000000"], "small": (["1000"], None, "1000_out")},
    "knucleotide": {"args": ["0"], "input": 25000000,
                    "small": (["0"], "knucleotide-input1000.txt", "1000_out")},
    "mandelbrot": {"args": ["16000"], "small": (["200"], None, "200_out")},
    "nbody": {"args": ["50000000"], "small": (["1000"], None, "1000_out")},
    "pidigits": {"args": ["10000"], "small": (["27"], None, "27_out")},
    "regexredux": {"args": ["0"], "input": 5000000,
                   "small": (["0"], "regexredux-input1000.txt", "1000_out")},
    # The site's data gives n=100000001 for revcomp. Its output starts as the reverse complement
    # of `fasta 100000001` does, so that is the input.
    "revcomp": {"args": ["0"], "input": 100000001,
                "small": (["0"], "revcomp-input1000.txt", "1000_out")},
    "spectralnorm": {"args": ["5500"], "small": (["100"], None, "100_out")},
}

# The flags of each program on the site, apart from the flags its language always gets.
# "flags" come before the source file and "libs" after it, as in the site's make logs.
FLAGS = {
    ("binarytrees", "c"): {"flags": ["-fopenmp", "-I/usr/include/apr-1.0"], "libs": ["-lapr-1"]},
    ("binarytrees", "cpp"): {"flags": ["-std=gnu++17"], "libs": ["-ltbb"]},
    ("binarytrees", "ocaml"): {"libs": ["-I", "+unix", "unix.cmxa"]},
    ("fannkuchredux", "c"): {"flags": ["-pthread"]},
    ("fannkuchredux", "cpp"): {"flags": ["-std=c++17", "-fopenmp"], "libs": ["-fopenmp"]},
    ("fannkuchredux", "ocaml"): {"libs": ["-I", "+unix", "unix.cmxa"]},
    ("fasta", "cpp"): {"flags": ["-std=c++17"], "libs": ["-lpthread"]},
    ("fasta", "ocaml"): {"libs": ["-I", "+unix", "unix.cmxa"]},
    ("knucleotide", "c"): {"flags": ["-fopenmp", "-I{suite}/include"]},
    ("knucleotide", "cpp"): {"flags": ["-std=c++17"], "libs": ["-lpthread"]},
    ("knucleotide", "java"): {"classpath": ["{jars}/fastutil-8.3.1.jar"]},
    ("knucleotide", "ocaml"): {"libs": ["-I", "+unix", "unix.cmxa"]},
    # -ffp-contract=off is not on the site. -march=native allows FMA, and a fused multiply-add
    # moves the pixel c = -i out of the set, so the n=200 check fails. The site's CPU has no FMA.
    ("mandelbrot", "c"): {"flags": ["-mno-fma", "-fno-finite-math-only", "-fopenmp",
                                    "-ffp-contract=off"]},
    ("mandelbrot", "c-clang"): {"flags": ["-fopenmp", "-ffp-contract=off"]},
    ("mandelbrot", "cpp"): {"flags": ["-fopenmp", "-ffp-contract=off"], "libs": ["-fopenmp"]},
    ("mandelbrot", "ocaml"): {"libs": ["-I", "+unix", "unix.cmxa"]},
    ("nbody", "cpp"): {"flags": ["-std=c++17"]},
    ("pidigits", "c"): {"libs": ["-lgmp"]},
    ("pidigits", "cpp"): {"flags": ["-std=c++14", "-g"], "libs": ["-lgmp", "-lgmpxx"]},
    ("pidigits", "ocaml"): {"libs": ["-I", "{opam_lib}/zarith", "zarith.cmxa"]},
    ("regexredux", "c"): {"flags": ["-fopenmp"], "libs": ["-lpcre2-8"]},
    ("regexredux", "cpp"): {"flags": ["-std=c++17"], "libs": ["-lpcre2-8", "-lpthread"]},
    ("regexredux", "ocaml"): {"libs": ["-I", "{opam_lib}/re", "unix.cmxa", "re.cmxa"]},
    ("revcomp", "c"): {"flags": ["-pthread"]},
    ("revcomp", "cpp"): {"flags": ["-DSIMD", "-std=c++11"]},
    ("revcomp", "java"): {"jvm": ["-Xmx3072m"]},
    ("revcomp", "ocaml"): {"libs": ["-I", "+unix", "unix.cmxa"]},
    ("spectralnorm", "c"): {"flags": ["-fopenmp"]},
    ("spectralnorm", "cpp"): {"flags": ["-fopenmp"], "libs": ["-fopenmp"]},
    ("spectralnorm", "ocaml"): {"libs": ["-I", "+unix", "unix.cmxa"]},
}
# Programs that give a wrong output at the small n but the right one at the full n. Each is the
# fastest of its language, and no other program of the language passes the small check.
SMALL_CHECK_FAILS = {
    ("pidigits", "python"): "it does not pad a last line of fewer than 10 digits (n=27)",
}

# The clang programs have the flags of the gcc programs, except where FLAGS has its own entry.
for (task, key), value in list(FLAGS.items()):
    if key == "c":
        FLAGS.setdefault((task, "c-clang"), value)

# Files that are too large for git. Each is checked against its sha256.
JARS = {
    "fastutil-8.3.1.jar": (
        "https://repo1.maven.org/maven2/it/unimi/dsi/fastutil/8.3.1/fastutil-8.3.1.jar",
        "1ee5da1ebfdc86ab9574be3cc290769f319df901ae95932a118889b7c63636b9"),
}

# The OCaml libraries that OCaml 5.4 does not ship, from opam under build/. Each is the newest
# version in opam before 2025-01-10, the date of the site's OCaml measurements.
OPAM_PACKAGES = ["zarith.1.14", "re.1.13.2"]

# The site builds with -march=ivybridge. Here every program builds for this machine instead.
C_FLAGS = ["-pipe", "-Wall", "-O3", "-fomit-frame-pointer", "-march=native"]
CPP_FLAGS = ["-c", "-pipe", "-O3", "-fomit-frame-pointer", "-march=native"]
OCAML_FLAGS = ["-noassert", "-unsafe", "-fPIC", "-nodynlink", "-inline", "100", "-O3"]


def languages(vx_root, vx_runtime, vxc):
    return {
        "c": {"name": "C (gcc)", "version": ["gcc", "--version"], "ext": "c"},
        "c-clang": {"name": "C (clang)", "version": ["clang", "--version"], "ext": "c"},
        "cpp": {"name": "C++ (g++)", "version": ["g++", "--version"], "ext": "c++"},
        "rust": {"name": "Rust", "version": ["rustc", "--version"], "ext": "rs"},
        "java": {"name": "Java", "version": ["java", "--version"], "ext": "java"},
        "ocaml": {"name": "OCaml", "version": ["ocamlopt", "-version"], "ext": "ml"},
        "python": {"name": "Python", "version": ["python3", "--version"], "ext": "py"},
        "vx": {"name": "Vx", "version": [vxc, "--version"], "ext": "vx", "vx_root": vx_root,
               "vx_runtime": vx_runtime, "vxc": vxc},
    }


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
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 22):
            h.update(chunk)
    return h.hexdigest()


def run_step(cmd, cwd, log, env=None):
    log.write(f"$ (cd {cwd}; {' '.join(cmd)})\n")
    log.flush()
    try:
        res = subprocess.run(cmd, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, env=env)
    except FileNotFoundError:
        sys.exit(f"this program does not exist: {cmd[0]}")
    if res.returncode != 0:
        sys.exit(f"this step failed (the log is {log.name}):\n{' '.join(cmd)}")


def fetch_jars():
    folder = BUILD / "jars"
    folder.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in JARS.items():
        path = folder / name
        if not path.exists():
            print(f"downloading {url}", flush=True)
            tmp = path.with_suffix(".part")
            with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
            tmp.rename(path)
        if sha256(path) != digest:
            sys.exit(f"{path} does not have the sha256 {digest}")
    return folder


def opam_lib():
    """Install the OCaml libraries with opam in its own root under build/, once."""
    root = BUILD / "opam"
    lib = root / "bg" / "lib"
    if all((root / "bg" / ".opam-switch" / "packages" / p).is_dir() for p in OPAM_PACKAGES):
        return lib
    env = dict(os.environ, OPAMROOT=str(root), OPAMYES="1", OPAMJOBS="14")
    root.parent.mkdir(parents=True, exist_ok=True)
    print(f"installing {', '.join(OPAM_PACKAGES)} with opam in {root}", flush=True)
    with open(BUILD / "opam.log", "a") as log:
        if not (root / "config").exists():
            run_step(["opam", "init", "--bare", "-n", "--disable-sandboxing"], BUILD, log, env)
        if not (root / "bg").is_dir():
            run_step(["opam", "switch", "create", "bg", "ocaml-system"], BUILD, log, env)
        run_step(["opam", "install", "--switch", "bg", *OPAM_PACKAGES], BUILD, log, env)
    return lib


def program_file(task, key, ext):
    files = sorted((SUITE / task / key).glob(f"*.{ext}"))
    if len(files) > 1:
        sys.exit(f"{task}/{key} has more than one program: {[f.name for f in files]}")
    return files[0] if files else None


def build_steps(task, key, lang, src, out, names):
    """Return the build steps as (command, folder, environment) and the run command."""
    extra = {k: [a.format(**names) for a in v] for k, v in FLAGS.get((task, key), {}).items()}
    flags, libs = extra.get("flags", []), extra.get("libs", [])
    exe = str(out / task)
    if key in ("c", "c-clang"):
        cc = "gcc" if key == "c" else "clang"
        return [([cc, *C_FLAGS, *flags, str(src), "-o", exe, *libs], out, None)], [exe]
    if key == "cpp":
        obj = exe + ".o"
        return [(["g++", *CPP_FLAGS, *flags, str(src), "-o", obj], out, None),
                (["g++", obj, "-o", exe, *libs], out, None)], [exe]
    if key == "rust":
        target = BUILD / "cargo"
        env = dict(os.environ, RUSTFLAGS="-C target-cpu=native")
        env.pop("CARGO_TARGET_DIR", None)
        return [(["cargo", "build", "--release", "--locked", "-j", "14", "-p", task,
                  "--manifest-path", str(SUITE / "Cargo.toml"), "--target-dir", str(target)],
                 SUITE, env),
                (["cp", str(target / "release" / task), exe], out, None)], [exe]
    if key == "java":
        # A public class must be in a file of its own name, as the site's make renames it.
        classpath = ":".join([str(out), *extra.get("classpath", [])])
        return [(["cp", str(src), str(out / f"{task}.java")], out, None),
                (["javac", "-d", str(out), "-cp", classpath, str(out / f"{task}.java")], out,
                 None)], ["java", *extra.get("jvm", []), "-cp", classpath, task]
    if key == "ocaml":
        # ocamlopt writes its object files next to the source, so it builds in a copy.
        return [(["cp", str(src), str(out / src.name)], out, None),
                (["ocamlopt", *OCAML_FLAGS, *libs, "-ccopt", "-march=native", src.name, "-o",
                  task], out, None)], [exe]
    if key == "python":
        return [], ["python3", "-OO", str(src)]
    if key == "vx":
        obj = exe + ".o"
        vx_libs = {"pidigits": ["-lgmp"], "regexredux": ["-lpcre2-8"]}.get(task, [])
        # vxc resolves `import core::..` against the Vx checkout, so it runs from there.
        return [([lang["vxc"], "-O3", "-c", str(src), "-o", obj], lang["vx_root"], None),
                (["cc", obj, str(lang["vx_runtime"] / "libvx_std_core.a"), "-lm", "-lpthread",
                  "-ldl", *vx_libs, "-s", "-o", exe], out, None)], [exe]
    raise AssertionError(key)


def build(task, key, lang):
    src = program_file(task, key, lang["ext"])
    if src is None:
        return None
    out = BUILD / task / key
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    names = {"suite": str(SUITE), "jars": str(BUILD / "jars")}
    if (task, key) == ("knucleotide", "java"):
        fetch_jars()
    if key == "ocaml" and any("{opam_lib}" in a for a in FLAGS.get((task, key), {}).get("libs", [])):
        names["opam_lib"] = str(opam_lib())
    steps, run = build_steps(task, key, lang, src, out, names)
    start = time.monotonic()
    with open(out / "build.log", "w") as log:
        for cmd, cwd, env in steps:
            run_step([str(c) for c in cmd], cwd, log, env)
    seconds = time.monotonic() - start
    sources = {str(src.relative_to(SUITE)): sha256(src)}
    if key == "rust":
        sources["Cargo.lock"] = sha256(SUITE / "Cargo.lock")
    return {
        "file": str(src.relative_to(SUITE)),
        "build_commands": [[str(c) for c in cmd] for cmd, _, _ in steps],
        "build_seconds": round(seconds, 3),
        "sources": sources,
        "run_command": [str(c) for c in run],
    }


def input_file(n, expected):
    """Make the stdin file of a task: the output of the C fasta program for n, made once."""
    folder = BUILD / "input"
    path = folder / f"fasta-{n}.txt"
    want = expected["inputs"][str(n)]["sha256"]
    if path.exists() and path.stat().st_size == expected["inputs"][str(n)]["bytes"]:
        return path
    folder.mkdir(parents=True, exist_ok=True)
    fasta = folder / "fasta"
    src = program_file("fasta", "c", "c")
    subprocess.run(["gcc", *C_FLAGS, str(src), "-o", str(fasta)], check=True,
                   stderr=subprocess.DEVNULL)
    tmp = path.with_suffix(".part")
    with open(tmp, "wb") as f:
        subprocess.run([str(fasta), str(n)], stdout=f, check=True)
    if sha256(tmp) != want:
        sys.exit(f"the fasta output for {n} does not have the sha256 {want}")
    tmp.rename(path)
    return path


def reference_output(task, expected, cpus):
    """Return the output of the C (gcc) program at the full n, made once."""
    path = BUILD / "reference" / f"{task}.out"
    want = expected["outputs"][task]["sha256"]
    if path.exists() and path.stat().st_size == expected["outputs"][task]["bytes"]:
        return path
    info = build(task, "c", languages(None, None, None)["c"])
    path.parent.mkdir(parents=True, exist_ok=True)
    run_once(info["run_command"] + TASKS[task]["args"], cpus, None, path)
    if sha256(path) != want:
        sys.exit(f"the C program's output {path} does not have the sha256 {want}")
    return path


def bytes_different(path_a, path_b):
    """Count the bytes that differ between two files. Bytes past the end of the shorter file
    count as different."""
    count = 0
    with open(path_a, "rb") as a, open(path_b, "rb") as b:
        while True:
            x, y = a.read(1 << 20), b.read(1 << 20)
            if not x and not y:
                return count
            n = min(len(x), len(y))
            xor = (int.from_bytes(x[:n]) ^ int.from_bytes(y[:n])).to_bytes(n)
            count += n - xor.count(0) + abs(len(x) - len(y))


def load_average():
    return float(Path("/proc/loadavg").read_text().split()[0])


def wait_until_quiet(max_load, cooldown):
    time.sleep(cooldown)
    waited = 0
    while load_average() > max_load:
        time.sleep(5)
        waited += 5
    return waited


def run_once(cmd, cpus, stdin_path, out_path, stop=True):
    """Run one program pinned to the CPUs, and return its wall time in seconds."""
    stdin = open(stdin_path, "rb") if stdin_path else subprocess.DEVNULL
    with open(out_path, "wb") as out:
        start = time.monotonic()
        res = subprocess.run(["taskset", "-c", cpus, *cmd], stdin=stdin, stdout=out,
                             stderr=subprocess.PIPE)
        seconds = time.monotonic() - start
    if stdin_path:
        stdin.close()
    if res.returncode != 0:
        message = (f"{' '.join(cmd)} exited with {res.returncode}:\n"
                   f"{res.stderr.decode(errors='replace')[-2000:]}")
        if stop:
            sys.exit(message)
        print(message, flush=True)
        return None
    return seconds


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


def check_small(programs, cpus):
    """Run each program at the small n and compare its output with the site's output file."""
    failed = []
    (BUILD / "out").mkdir(parents=True, exist_ok=True)
    for (task, key), info in programs.items():
        args, stdin_name, out_name = TASKS[task]["small"]
        out_path = BUILD / "out" / f"{task}.{key}.small"
        stdin = SUITE / task / stdin_name if stdin_name else None
        ran = run_once(info["run_command"] + args, cpus, stdin, out_path, stop=False)
        same = ran is not None and out_path.read_bytes() == (SUITE / task / out_name).read_bytes()
        known = "" if same else SMALL_CHECK_FAILS.get((task, key), "")
        print(f"{task:14} {key:8} {'same as' if same else 'DIFFERENT from'} {task}/{out_name}"
              + (f" (known: {known})" if known else ""), flush=True)
        if not same and not known:
            failed.append(f"{task}/{key}")
    if failed:
        sys.exit(f"these programs gave a different output: {', '.join(failed)}")


def print_table(record, keys, tasks):
    times = {}
    for r in record["runs"]:
        times.setdefault((r["task"], r["language"]), []).append(r["seconds"])
    print("\nmedian seconds")
    print(f"{'task':14}" + "".join(f"{k:>9}" for k in keys))
    for t in tasks:
        cells = []
        for k in keys:
            s = times.get((t, k))
            cells.append(f"{statistics.median(s):9.3f}" if s else f"{'-':>9}")
        print(f"{t:14}" + "".join(cells))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--vx-root", type=Path, default=Path.home() / "Vx")
    p.add_argument("--vxc", type=Path, help="the vxc to use (default: VX_ROOT/target/release/vxc)")
    p.add_argument("--vx-runtime", type=Path,
                   help="the folder of the release libvx_std_core.a (default: VX_ROOT/target/release)")
    p.add_argument("--only", help="comma-separated languages, for example c,rust,vx")
    p.add_argument("--tasks", help="comma-separated tasks, for example nbody,fasta")
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--cpus", default="10-13", help="the CPUs for taskset -c (default: 10-13)")
    p.add_argument("--max-load", type=float, default=4.0,
                   help="wait before each run until the 1-minute load average is below this")
    p.add_argument("--cooldown", type=float, default=2.0, help="seconds to pause before each run")
    p.add_argument("--output", type=Path)
    p.add_argument("--check", action="store_true",
                   help="run each program once at a small n, compare with the site's output, stop")
    args = p.parse_args()

    vx_root = args.vx_root.expanduser().resolve()
    vx_runtime = (args.vx_runtime or vx_root / "target" / "release").expanduser().resolve()
    vxc = (args.vxc or vx_root / "target" / "release" / "vxc").expanduser().resolve()
    langs = languages(vx_root, vx_runtime, str(vxc))
    keys = args.only.split(",") if args.only else list(langs)
    tasks = args.tasks.split(",") if args.tasks else list(TASKS)
    for k in keys:
        if k not in langs:
            sys.exit(f"unknown language {k}; known: {', '.join(langs)}")
    for t in tasks:
        if t not in TASKS:
            sys.exit(f"unknown task {t}; known: {', '.join(TASKS)}")

    record = {
        "suite": "benchmarksgame",
        "date": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "machine": machine(),
        "cpus_pinned": args.cpus,
        "rounds": args.rounds,
        "max_load": args.max_load,
        "speedtest_commit": git_commit(HERE),
        "vx_commit": git_commit(vx_root) if "vx" in keys else None,
        "languages": {},
        "programs": {},
        "runs": [],
    }
    programs = {}
    for t in tasks:
        for k in keys:
            info = build(t, k, langs[k])
            if info is None:
                print(f"skipped {t} {k}: there is no program", flush=True)
                continue
            programs[(t, k)] = info
            record["programs"][f"{t}/{k}"] = info
            print(f"built {t} {k}: {info['file']} ({info['build_seconds']} s)", flush=True)
    for k in keys:
        record["languages"][k] = {"name": langs[k]["name"],
                                  "version": first_line(langs[k]["version"])}

    if args.check:
        check_small(programs, args.cpus)
        return

    expected = json.loads(EXPECTED.read_text())
    inputs = {t: input_file(TASKS[t]["input"], expected) for t in tasks if "input" in TASKS[t]}
    references = {t: reference_output(t, expected, args.cpus) for t in tasks
                  if not expected["outputs"][t]["exact"]}
    order = list(programs)
    out_dir = BUILD / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    for r in range(1, args.rounds + 1):
        for t, k in (order if r % 2 == 1 else list(reversed(order))):
            info = programs[(t, k)]
            waited = wait_until_quiet(args.max_load, args.cooldown)
            load = load_average()
            out_path = out_dir / f"{t}.{k}.out"
            seconds = run_once(info["run_command"] + TASKS[t]["args"], args.cpus, inputs.get(t),
                               out_path)
            digest = sha256(out_path)
            run = {"round": r, "task": t, "language": k, "seconds": round(seconds, 4),
                   "load_before": load, "waited_seconds": waited, "sha256": digest}
            note = ""
            if t in references:
                run["bytes_different_from_c"] = bytes_different(out_path, references[t])
                note = f", {run['bytes_different_from_c']} bytes differ from the C program"
            elif digest != expected["outputs"][t]["sha256"]:
                sys.exit(f"{t} {k}: the output {out_path} has the sha256 {digest}, but "
                         f"expected.json has {expected['outputs'][t]['sha256']}")
            record["runs"].append(run)
            print(f"round {r} {t} {k}: {seconds:.3f} s (load {load:.2f}{note})", flush=True)

    print_table(record, keys, tasks)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(record, indent=1) + "\n")
        print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
