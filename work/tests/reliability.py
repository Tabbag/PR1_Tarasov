"""Расчёт показателей надёжности по журналу work/data/monitor.csv.

Договорённости (из шаблона):
- интервал между двумя соседними замерами относится к состоянию первого из них;
- отказ - переход из ok в fail;
- MTBF = суммарное время работы / n; MTTR = суммарное время простоя / n; A = MTBF / (MTBF + MTTR).
"""
import csv
import sys
from pathlib import Path


def load(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows.append((float(row["time"]), row["state"]))
    return rows


def metrics(rows):
    if len(rows) < 2:
        return {"n": 0, "uptime": 0.0, "downtime": 0.0, "mtbf": 0.0, "mttr": 0.0, "a": 0.0}
    n = 0
    uptime = 0.0
    downtime = 0.0
    for (t1, s1), (t2, _s2) in zip(rows, rows[1:]):
        duration = t2 - t1
        if s1 == "ok":
            uptime += duration
        else:
            downtime += duration
    for (_, s1), (_, s2) in zip(rows, rows[1:]):
        if s1 == "ok" and s2 == "fail":
            n += 1
    mtbf = uptime / n if n else 0.0
    mttr = downtime / n if n else 0.0
    a = mtbf / (mtbf + mttr) if (mtbf + mttr) else 0.0
    return {"n": n, "uptime": uptime, "downtime": downtime, "mtbf": mtbf, "mttr": mttr, "a": a}


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "work/data/monitor.csv")
    if not path.exists():
        print("Нет файла %s. Сначала запустите: py lab.py monitor --seconds 240" % path)
        return 1
    result = metrics(load(path))
    print("число отказов n = %d" % result["n"])
    print("суммарное время работы = %.1f с" % result["uptime"])
    print("суммарное время простоя = %.1f с" % result["downtime"])
    print("MTBF = %.2f с" % result["mtbf"])
    print("MTTR = %.2f с" % result["mttr"])
    print("A = %.3f" % result["a"])
    return 0


if __name__ == "__main__":
    sys.exit(main())