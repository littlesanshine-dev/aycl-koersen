#!/usr/bin/env python3
"""
Koersbestand voor de Beursbaas-SCORM (live). Draait elke werkdag via GitHub Actions en schrijft
docs/koersen.json, dat GitHub Pages online zet. Het SCORM-pakket leest alleen dat bestand.

Belangrijk voor continuïteit: alles wordt elke keer OPNIEUW berekend vanaf een vaste ankerdatum.
Er is dus geen verborgen tussenstand die kwijt kan raken. Fondskoersen en sprinterseries zijn
daardoor elke dag hetzelfde als je het script opnieuw draait.

  pip install yfinance  &&  python koersen_ophalen.py
"""
import csv, io, json, math, datetime as dt, urllib.request
from pathlib import Path
import pandas as pd
import yfinance as yf

HIER = Path(__file__).resolve().parent
ANKER = "2025-01-02"          # vaste startdatum voor fondsen en sprinters: NIET wijzigen tijdens een schooljaar
VENSTER = 400                 # dagen koershistorie in het bestand (voor grafieken)
DSL_SPREAD = 0.13
ECB = "https://data-api.ecb.europa.eu/service/data/"


def ecb(pad):
    with urllib.request.urlopen(ECB + pad, timeout=90) as r:
        return list(csv.DictReader(io.StringIO(r.read().decode())))


def spot(c, t):
    if t <= 1: return c[1]
    if t >= 30: return c[30]
    a = int(t); w = t - a
    return c[a] * (1 - w) + c[a + 1] * w


def dsl(curve, coupon, vervaldag, op):
    op, mat = dt.date.fromisoformat(op), dt.date.fromisoformat(vervaldag)
    d, dirty = mat, 0.0
    while d > op:
        t = (d - op).days / 365.25
        dirty += (coupon + (100 if d == mat else 0)) * math.exp(-(spot(curve, t) + DSL_SPREAD) / 100 * t)
        d = d.replace(year=d.year - 1)
    return dirty - coupon * (op - d).days / 365.25


def main():
    cat = json.loads((HIER / "catalogus.json").read_text(encoding="utf-8"))
    live = [p for p in cat if p["bron"] == "live"]
    start = (pd.Timestamp(ANKER) - pd.Timedelta(days=10)).strftime("%Y-%m-%d")
    raw = yf.download([p["yahoo"] for p in live], start=start, auto_adjust=False, actions=True, progress=False)
    adj = yf.download([p["yahoo"] for p in live], start=start, auto_adjust=True, progress=False)["Close"].ffill()
    fxr = ecb(f"EXR/D.USD.EUR.SP00.A?format=csvdata&startPeriod={start}")
    fx = pd.Series({pd.Timestamp(r["TIME_PERIOD"]): float(r["OBS_VALUE"]) for r in fxr}).sort_index()

    # Kalender: werkdagen waarop Euronext Amsterdam handelde (volgens de AEX-ETF)
    dagen = raw["Close"]["IAEX.AS"].dropna().index
    dagen = dagen[dagen >= ANKER]
    def opdag(s):
        return s.reindex(s.index.union(dagen)).ffill().reindex(dagen)
    fxd = opdag(fx)
    koers, div, serie, ko = {}, {}, {}, {}

    for p in live:
        c = opdag(raw["Close"][p["yahoo"]].dropna())
        if p["currency"] == "USD": c = c / fxd
        koers[p["id"]] = c
        d = raw["Dividends"][p["yahoo"]]; d = d[(d > 0) & (d.index >= ANKER)]
        if len(d):
            div[p["id"]] = [[i.strftime("%Y-%m-%d"), round(float(a / (fx[:i].iloc[-1] if p["currency"] == "USD" else 1)), 4)] for i, a in d.items()]

    # Staatsleningen uit de ECB-curve
    key = "YC/B.U2.EUR.4F.G_N_A.SV_C_YM." + "+".join(f"SR_{m}Y" for m in range(1, 31))
    cur = {}
    for r in ecb(key + f"?format=csvdata&startPeriod={start}"):
        cur.setdefault(r["TIME_PERIOD"], {})[int(r["DATA_TYPE_FM"][3:-1])] = float(r["OBS_VALUE"])
    cd = sorted(cur)
    for p in [p for p in cat if p.get("dsl")]:
        s = pd.Series({pd.Timestamp(x): dsl(cur[x], p["dsl"]["coupon"], p["dsl"]["vervaldag"], x) for x in cd if len(cur[x]) == 30})
        koers[p["id"]] = opdag(s)

    # Fondsen: dagelijks herbalanceerd mandje (inclusief dividend) min lopende kosten, vanaf ANKER
    yid = {p["id"]: p["yahoo"] for p in live}
    for p in [p for p in cat if p.get("fonds")]:
        f = p["fonds"]
        r = sum(w * opdag(adj[yid[i]].dropna()).pct_change().fillna(0) for i, w in f["mandje"]) - f["ter"] / 100 / 252
        r.iloc[0] = 0
        koers[p["id"]] = f["start"] * (1 + r).cumprod()

    # Sprinters: dagelijks, met financieringskosten en knock-out op dag-laag/-hoog, vanaf ANKER
    for p in [p for p in cat if p.get("sprinter")]:
        sp = p["sprinter"]; t = yid[sp["onder"]]; lev, d = sp["hefboom"], sp["richting"]
        c = opdag(raw["Close"][t].dropna()); lo = opdag(raw["Low"][t].dropna()); hi = opdag(raw["High"][t].dropna())
        n, F, prijs, sers, kos, vorig = 0, None, [], [], [], None
        for day in dagen:
            S = float(c[day])
            if F is None:
                n += 1; F = S * (1 - d / lev); ratio = 10 / abs(S - F)
            else:
                F *= 1 + (0.045 if d > 0 else -0.03) * (day - vorig).days / 365
                SL = F * (1 + 0.03 * d)
                if (float(lo[day]) <= SL) if d > 0 else (float(hi[day]) >= SL):
                    kos.append([day.strftime("%Y-%m-%d"), n, round(max(0, abs(SL - F) * ratio * 0.5), 2)])
                    n += 1; F = S * (1 - d / lev); ratio = 10 / abs(S - F)
            prijs.append((S - F) * d * ratio); sers.append(n); vorig = day
        koers[p["id"]] = pd.Series(prijs, index=dagen); serie[p["id"]] = sers; ko[p["id"]] = kos

    # Venster
    vanaf = dagen[-1] - pd.Timedelta(days=VENSTER)
    sel = dagen >= vanaf; ds = [x.strftime("%Y-%m-%d") for x in dagen[sel]]
    uit = dict(
        versie=1, bijgewerkt=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), slotdatum=ds[-1], anker=ANKER,
        bronnen="Koersen: Yahoo Finance (yfinance), slotkoersen. Rente en wisselkoers: Europese Centrale Bank.",
        catalogus=cat, datums=ds,
        koers={k: [None if pd.isna(x) else round(float(x), 3) for x in v[sel]] for k, v in koers.items()},
        serie={k: [s for s, m in zip(v, sel) if m] for k, v in serie.items()},
        div={k: [x for x in v if x[0] >= ds[0]] for k, v in div.items()},
        ko={k: [x for x in v if x[0] >= ds[0]] for k, v in ko.items()},
    )
    (HIER / "docs").mkdir(exist_ok=True)
    (HIER / "docs" / "koersen.json").write_text(json.dumps(uit, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    leeg = [k for k, v in uit["koers"].items() if v[-1] is None]
    print(f"{len(uit['koers'])} producten, {len(ds)} dagen, slot {ds[-1]}." + (f" Geen koers: {leeg}" if leeg else ""))


if __name__ == "__main__":
    main()
