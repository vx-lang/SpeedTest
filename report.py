#!/usr/bin/env python3
"""Make the result tables and the chart of README.md from the run files of bg.py.

A task in a later file replaces the same task in an earlier file. For example, a rerun of one
task with more rounds replaces that task of the full run.

Usage:
  report.py runs/bg-2026-12-07-vx-59791f94d-and-3-prs.json \
            runs/bg-2026-12-07-vx-59791f94d-and-3-prs-spectralnorm.json

It writes images/vx-against-the-fastest-{light,dark}.svg and prints the Markdown tables.
"""

import json
import math
import statistics
import sys
from pathlib import Path

TASKS = {
    "binarytrees": "binary-trees",
    "fannkuchredux": "fannkuch-redux",
    "fasta": "fasta",
    "knucleotide": "k-nucleotide",
    "mandelbrot": "mandelbrot",
    "nbody": "n-body",
    "pidigits": "pidigits",
    "regexredux": "regex-redux",
    "revcomp": "reverse-complement",
    "spectralnorm": "spectral-norm",
}
LANGUAGES = {
    "c": "C (gcc)",
    "c-clang": "C (clang)",
    "cpp": "C++",
    "rust": "Rust",
    "java": "Java",
    "ocaml": "OCaml",
    "python": "Python",
    "vx": "Vx",
}

# Colors of the light and the dark chart. Blue and red pass the color-blindness checks of the
# dataviz palette validator on both surfaces.
THEMES = {
    "light": {
        "surface": "#fcfcfb", "border": "rgba(11,11,11,0.10)", "primary": "#0b0b0b",
        "secondary": "#52514e", "muted": "#898781", "grid": "#e1e0d9", "axis": "#c3c2b7",
        "less": "#2a78d6", "more": "#e34948",
    },
    "dark": {
        "surface": "#1a1a19", "border": "rgba(255,255,255,0.10)", "primary": "#f0efec",
        "secondary": "#c3c2b7", "muted": "#898781", "grid": "#2c2c2a", "axis": "#383835",
        "less": "#3987e5", "more": "#e66767",
    },
}


def load(paths):
    times = {}
    for path in paths:
        data = json.loads(Path(path).read_text())
        tasks = {r["task"] for r in data["runs"]}
        for key in [k for k in times if k[0] in tasks]:
            del times[key]
        for r in data["runs"]:
            times.setdefault((r["task"], r["language"]), []).append(r["seconds"])
    return times


def seconds(t):
    return f"{t:.2f}" if t >= 10 else f"{t:.3f}"


def summary(times):
    rows = []
    for task in TASKS:
        median = {lang: statistics.median(times[(task, lang)]) for lang in LANGUAGES}
        best_lang = min((t, lang) for lang, t in median.items() if lang != "vx")[1]
        rows.append({
            "task": task,
            "median": median,
            "fastest": min(median, key=median.get),
            "other": best_lang,
            "ratio": median["vx"] / median[best_lang],
        })
    return rows


def geomean(values):
    return math.exp(sum(math.log(v) for v in values) / len(values))


def markdown(times, rows):
    out = []
    names = list(LANGUAGES.values())
    out.append("| Task | " + " | ".join(names) + " | Vx ÷ fastest other |")
    out.append("|---|" + "---:|" * len(names) + "---:|")
    for row in rows:
        cells = []
        for lang in LANGUAGES:
            text = seconds(row["median"][lang])
            if lang == row["fastest"]:
                text = f"🥇 **{text}**"
            cells.append(text)
        out.append(f"| {TASKS[row['task']]} | " + " | ".join(cells) + f" | {row['ratio']:.2f} |")

    out.append("")
    out.append("| Task | " + " | ".join(names) + " |")
    out.append("|---|" + "---:|" * len(names))
    for row in rows:
        cells = []
        for lang in LANGUAGES:
            runs = times[(row["task"], lang)]
            cells.append(f"{seconds(min(runs))} · {seconds(row['median'][lang])} · {seconds(max(runs))}")
        out.append(f"| {TASKS[row['task']]} | " + " | ".join(cells) + " |")

    out.append("")
    out.append("| | Language | Geometric mean of time ÷ fastest time | Fastest in |")
    out.append("|---|---|---:|---:|")
    standing = []
    for lang in LANGUAGES:
        ratios = [row["median"][lang] / row["median"][row["fastest"]] for row in rows]
        won = sum(row["fastest"] == lang for row in rows)
        standing.append((geomean(ratios), won, lang))
    medals = ["🥇", "🥈", "🥉"]
    for place, (g, won, lang) in enumerate(sorted(standing)):
        medal = medals[place] if place < 3 else str(place + 1)
        out.append(f"| {medal} | {LANGUAGES[lang]} | {g:.3f} | {won} of {len(rows)} |")

    ratios = [row["ratio"] for row in rows]
    low = min(rows, key=lambda r: r["ratio"])
    high = max(rows, key=lambda r: r["ratio"])
    out.append("")
    out.append(
        f"Vx ÷ fastest other: geometric mean {geomean(ratios):.3f}, from {low['ratio']:.3f} "
        f"({TASKS[low['task']]}) to {high['ratio']:.3f} ({TASKS[high['task']]}). Vx is faster "
        f"in {sum(r < 1 for r in ratios)} of {len(ratios)} tasks."
    )
    return "\n".join(out)


def bar_path(x0, x1, y, h, r):
    """A bar from x0 to x1 with round corners at x1, the end away from the zero line."""
    r = min(r, abs(x1 - x0) / 2, h / 2)
    if x1 >= x0:
        return (f"M{x0:.1f},{y} H{x1 - r:.1f} A{r:.1f},{r:.1f} 0 0 1 {x1:.1f},{y + r:.1f} "
                f"V{y + h - r:.1f} A{r:.1f},{r:.1f} 0 0 1 {x1 - r:.1f},{y + h} H{x0:.1f} Z")
    return (f"M{x0:.1f},{y} H{x1 + r:.1f} A{r:.1f},{r:.1f} 0 0 0 {x1:.1f},{y + r:.1f} "
            f"V{y + h - r:.1f} A{r:.1f},{r:.1f} 0 0 0 {x1 + r:.1f},{y + h} H{x0:.1f} Z")


def svg(rows, theme, date, cpu):
    c = THEMES[theme]
    width, row_h, bar_h = 830, 30, 16
    name_x, plot_x0, plot_x1 = 170, 186, 606
    lo, hi = -10, 25
    scale = (plot_x1 - plot_x0) / (hi - lo)
    zero = plot_x0 - lo * scale
    value_x, other_x = 716, 728
    top = 112
    bottom = top + row_h * len(rows)
    height = bottom + 40
    font = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

    order = sorted(rows, key=lambda r: r["ratio"])
    desc = "; ".join(
        f"{TASKS[r['task']]}: Vx {r['median']['vx']:.3f} s, {LANGUAGES[r['other']]} "
        f"{r['median'][r['other']]:.3f} s" for r in order)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc" '
        f'font-family="{font}">',
        '<title id="title">Vx against the fastest other program in each task</title>',
        f'<desc id="desc">Median times. {desc}.</desc>',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" '
        f'fill="{c["surface"]}" stroke="{c["border"]}"/>',
        f'<text x="24" y="38" font-size="17" font-weight="600" fill="{c["primary"]}">'
        'Vx against the fastest other program in each task</text>',
        f'<text x="24" y="60" font-size="12.5" fill="{c["secondary"]}">The Benchmarks Game, '
        f'run of {date} on an {cpu}, 4 CPUs. Median times.</text>',
        f'<text x="{zero - 8:.1f}" y="{top - 14}" font-size="11.5" text-anchor="end" '
        f'fill="{c["muted"]}">◀ Vx takes more time</text>',
        f'<text x="{zero + 8:.1f}" y="{top - 14}" font-size="11.5" fill="{c["muted"]}">'
        'Vx takes less time ▶</text>',
    ]
    for tick in range(lo, hi + 1, 5):
        x = zero + tick * scale
        if tick != 0:
            out.append(f'<line x1="{x:.1f}" y1="{top - 4}" x2="{x:.1f}" y2="{bottom}" '
                       f'stroke="{c["grid"]}" stroke-width="1"/>')
        label = "0" if tick == 0 else f"{abs(tick)}%"
        out.append(f'<text x="{x:.1f}" y="{bottom + 18}" font-size="11" text-anchor="middle" '
                   f'fill="{c["muted"]}">{label}</text>')
    for i, r in enumerate(order):
        y = top + i * row_h
        mid = y + row_h / 2
        saved = (1 - r["ratio"]) * 100
        x1 = zero + saved * scale
        if abs(x1 - zero) < 2:
            x1 = zero + (2 if saved >= 0 else -2)
        color = c["less"] if saved >= 0 else c["more"]
        words = "less" if saved >= 0 else "more"
        out.append(f'<text x="{name_x}" y="{mid + 4.5:.1f}" font-size="13" text-anchor="end" '
                   f'fill="{c["primary"]}">{TASKS[r["task"]]}</text>')
        out.append(f'<path d="{bar_path(zero, x1, y + (row_h - bar_h) / 2, bar_h, 4)}" '
                   f'fill="{color}"/>')
        out.append(f'<text x="{value_x}" y="{mid + 4.5:.1f}" font-size="13" text-anchor="end" '
                   f'font-variant-numeric="tabular-nums" fill="{c["primary"]}">'
                   f'{abs(saved):.1f}% {words} time</text>')
        out.append(f'<text x="{other_x}" y="{mid + 4.5:.1f}" font-size="12" '
                   f'fill="{c["secondary"]}">vs {LANGUAGES[r["other"]]}</text>')
    out.append(f'<line x1="{zero:.1f}" y1="{top - 4}" x2="{zero:.1f}" y2="{bottom}" '
               f'stroke="{c["axis"]}" stroke-width="1.5"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    paths = sys.argv[1:]
    if not paths:
        sys.exit(__doc__)
    runs = [json.loads(Path(p).read_text()) for p in paths]
    machines = {json.dumps(r["machine"], sort_keys=True) for r in runs}
    if len(machines) != 1:
        sys.exit("The run files come from different machines. Use the runs of one machine.")
    cpu = runs[0]["machine"]["cpu"].replace("(R)", "")
    times = load(paths)
    rows = summary(times)
    date = runs[0]["date"][:10]
    images = Path(__file__).resolve().parent / "images"
    images.mkdir(exist_ok=True)
    for theme in THEMES:
        (images / f"vx-against-the-fastest-{theme}.svg").write_text(svg(rows, theme, date, cpu))
    print(markdown(times, rows))


if __name__ == "__main__":
    main()
