"""Helpers for the PerfRadar workflow (.github/workflows/perfradar.yml). Standard library only.

  append   add the medians from a pytest-benchmark JSON to history.csv (one row per benchmark)
  summary  turn PerfRadar's report.json into Markdown for $GITHUB_STEP_SUMMARY
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path

HEADER = ["series", "revision", "timestamp", "value", "unit"]


def append(bench: Path, history: Path, rev: str, ts: str) -> None:
    data = json.loads(bench.read_text())
    new = not history.exists() or history.stat().st_size == 0
    rows = []
    if not new:
        with history.open(newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["revision"] != rev]  # re-run replaces
    for b in data["benchmarks"]:
        rows.append(
            {
                "series": b["name"],
                "revision": rev,
                "timestamp": ts,
                "value": f"{b['stats']['median'] * 1000:.6f}",
                "unit": "ms",
            }
        )
    with history.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER)
        w.writeheader()
        w.writerows(rows)
    print(f"history: {len({r['revision'] for r in rows})} revisions, {len(rows)} rows")


def summary(report: Path, history: Path, repo_url: str) -> str:
    n_rev = 0
    if history.exists():
        with history.open(newline="") as f:
            n_rev = len({r["revision"] for r in csv.DictReader(f)})
    lines = ["## PerfRadar", ""]
    if not report.exists():
        if n_rev < 20:
            msg = f"Ревізій в історії: **{n_rev}**. Потрібно щонайменше 20, щоб детектор вивчив «норму»; аналіз поки пропущено."
        else:
            msg = "Аналіз не виконано (див. лог кроку PerfRadar)."
        return "\n".join(lines + [msg]) + "\n"
    r = json.loads(report.read_text())
    lines.append(f"Ревізій в історії: **{n_rev}**, рядів: **{r['n_series']}**, сповіщень: **{r['n_alerts']}**.")
    if n_rev < 20:
        lines.append("")
        lines.append(f"> Історія ще коротка ({n_rev} < 20): детектор накопичує «норму», сповіщень не буде.")
    for w in r.get("warnings") or []:
        lines.append(f"> {w}")
    if not r["n_alerts"]:
        lines += ["", "Регресій не виявлено ✅"]
        return "\n".join(lines) + "\n"
    lines += ["", "| Бенчмарк | Ефект | p-value | τ̂ → t_alarm | Найімовірніші коміти |", "|---|---|---|---|---|"]
    for s in r["series"]:
        for a in s["alerts"]:
            top = []
            for rc in a.get("ranking", [])[:3]:
                h = rc["commit"]["hash"]
                msg = (rc["commit"].get("message") or "").splitlines()[0][:60] if rc["commit"].get("message") else ""
                top.append(f"[`{h[:8]}`]({repo_url}/commit/{h}) {msg} (R={rc['score']:.2f})")
            lines.append(
                f"| `{s['name']}` | **{100 * a['effect']:+.1f} %** | {a['p_value']:.1e} | "
                f"{a['tau']} → {a['t_alarm']} | {'<br>'.join(top) or '—'} |"
            )
    lines += ["", "Повний звіт з графіками — артефакт **perfradar-report** (report.html)."]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("append")
    a.add_argument("--bench", type=Path, required=True)
    a.add_argument("--history", type=Path, required=True)
    a.add_argument("--rev", required=True)
    a.add_argument("--ts", required=True)
    s = sub.add_parser("summary")
    s.add_argument("--report", type=Path, required=True)
    s.add_argument("--history", type=Path, required=True)
    s.add_argument("--repo-url", default=os.environ.get("REPO_URL", ""))
    args = ap.parse_args()
    if args.cmd == "append":
        append(args.bench, args.history, args.rev, args.ts)
    else:
        print(summary(args.report, args.history, args.repo_url))


if __name__ == "__main__":
    main()
