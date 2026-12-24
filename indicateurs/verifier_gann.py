"""Rejoue les règles de gann_box_asie.pine sur un historique XAU/USD 5 min.

Usage : python3 -I verifier_gann.py historique1.json [historique2.json ...]
Heures lues en Australia/Sydney (défaut Twelve Data) ; samedi et dimanche ignorés.
Chaque fichier est {"result": "datetime;open;high;low;close\\n..."} (format Twelve Data).
Lecture seule : aucun accès réseau, aucun fichier écrit.
"""
import json
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

RATIOS = [0.0, 0.25, 0.382, 0.5, 0.618, 0.75, 1.0]
TOL, BUF = 0.01, 0.02
STEP = timedelta(minutes=5)
UTC, TK, LD, NY = (ZoneInfo(z) for z in ("UTC", "Asia/Tokyo", "Europe/London", "America/New_York"))


def load(path, tz):
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)["result"].strip().splitlines()[1:]
    bars = []
    for row in rows:
        d, *p = row.split(";")[:5]
        t = datetime.fromisoformat(d).replace(tzinfo=ZoneInfo(tz)).astimezone(UTC)
        bars.append((t, *map(float, p)))
    return sorted(bars)


def run_day(bars, day):
    """Un trade par jour au plus ; renvoie (haut, bas, trade ou None)."""
    at = lambda tz, h, m: datetime(day.year, day.month, day.day, h, m, tzinfo=tz).astimezone(UTC)
    asia = [b for b in bars if at(TK, 9, 0) <= b[0] < at(TK, 15, 0)]
    if len(asia) < 60:
        return None
    hi, lo = max(b[2] for b in asia), min(b[3] for b in asia)
    rng, start, end = hi - lo, at(LD, 8, 30), at(NY, 16, 0)
    if rng <= 0:
        return None
    dead, trade = set(), None
    for prev, bar in zip(bars, bars[1:]):
        t, _, h, l, c = bar
        if t < start or t >= end:
            continue
        if trade:
            s, entry, sl, tp = trade["sens"], trade["entree"], trade["sl"], trade["tp"]
            rk = abs(entry - sl)
            if (l <= sl) if s == 1 else (h >= sl):
                trade["R"] = -1.0
            elif (h >= tp) if s == 1 else (l <= tp):
                trade["R"] = abs(tp - entry) / rk
            elif t + STEP >= end:
                trade["R"] = s * (c - entry) / rk
            if "R" in trade:
                return hi, lo, trade
            continue
        if t + STEP >= end:
            break
        ph, pl, pc = prev[2], prev[3], prev[4]
        longs, shorts = [], []
        for r in RATIOS:
            lv = lo + rng * r
            up, dn = pc <= lv < c, pc >= lv > c
            if up or dn:
                if not ((up and r == 1.0) or (dn and r == 0.0)):
                    dead.add(r)
            elif r not in dead:
                if c > lv and l <= lv + TOL * rng and pl > lv + TOL * rng:
                    longs.append(r)
                if c < lv and h >= lv - TOL * rng and ph < lv - TOL * rng:
                    shorts.append(r)
        if bool(longs) == bool(shorts):
            continue
        s = 1 if longs else -1
        sl = l - BUF * rng if s == 1 else h + BUF * rng
        rk = abs(c - sl)
        ext = c > hi or c < lo
        dists = [s * (lo + rng * r - c) for r in RATIOS]
        far = [] if ext else [x for x in dists if x >= rk]
        trade = {"heure": t, "sens": s, "ligne": longs[-1] if longs else shorts[0],
                 "ext": ext, "entree": c, "sl": sl, "tp": c + s * (min(far) if far else rk)}
    return hi, lo, trade


def main():
    merged = {b[0]: b for path in sys.argv[1:] for b in load(path, "Australia/Sydney")}
    bars = [merged[t] for t in sorted(merged)]
    by_day = {}
    for b in bars:
        by_day.setdefault(b[0].date(), []).append(b)
    print("Historique UTC :", bars[0][0], "->", bars[-1][0], len(bars), "bougies")
    results = []
    for day, day_bars in by_day.items():
        if day.weekday() >= 5:  # marché fermé : la source répète des cours figés
            continue
        res = run_day(day_bars, day)
        if not res:
            print(day, f"ignoré : session de Tokyo incomplète ({len(day_bars)} bougies ce jour)")
            continue
        hi, lo, tr = res
        line = f"{day} haut {hi:.2f} bas {lo:.2f} "
        if tr:
            line += (f"{tr['heure']:%H:%M} {'ACHAT' if tr['sens'] == 1 else 'VENTE'} ligne {tr['ligne']}"
                     f"{' ext' if tr['ext'] else ''} entree {tr['entree']:.2f} SL {tr['sl']:.2f} TP {tr['tp']:.2f} ")
            line += f"{tr['R']:+.2f}R" if "R" in tr else "ouvert"
            if "R" in tr:
                results.append((day, tr))
        print(line)

    def summary(name, trades, spread=0.0):
        rs = [t["R"] - spread / abs(t["entree"] - t["sl"]) for _, t in trades]
        if rs:
            wins = sum(t["R"] > 0 for _, t in trades)
            print(f"{name:<22}{len(rs):>4} trades {wins:>4} positifs ({100 * wins / len(rs):.0f} %) "
                  f"total {sum(rs):+.2f}R moyenne {sum(rs) / len(rs):+.2f}R")

    print()
    summary("Total", results)
    summary("Total, spread 0.20 $", results, 0.20)
    best = sorted(results, key=lambda x: x[1]["R"], reverse=True)
    summary("Sans les 3 meilleurs", best[3:])
    summary("Intérieur", [x for x in results if not x[1]["ext"]])
    summary("Extérieur", [x for x in results if x[1]["ext"]])
    for month in sorted({d.strftime("%Y-%m") for d, _ in results}):
        summary(month, [x for x in results if x[0].strftime("%Y-%m") == month])
    curve = peak = drop = 0.0
    for _, t in results:
        curve += t["R"]
        peak = max(peak, curve)
        drop = max(drop, peak - curve)
    print(f"Pire recul : {drop:.2f}R")


if __name__ == "__main__":
    main()
