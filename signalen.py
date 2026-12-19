"""Market Monitor: samengestelde signalen op basis van slotkoersen.

Gebruik: python signalen.py --demo
Of: python signalen.py --data koersen.json --regels regels.json

Koersdata: {"GC=F": [100, 101, ...], "BTC-USD": [100, 99, ...]}
Regels: lijst met objecten met naam, combinatie (EN/OF), voorwaarden.
Geen netwerkverkeer of Telegram in deze module.
"""
import argparse
import json
from pathlib import Path


def indicator(koersen, soort, periode):
    """Procentuele indicator; periode is aantal intervallen (niet punten)."""
    if not isinstance(periode, int) or isinstance(periode, bool) or periode < 1:
        raise ValueError("periode moet een positief geheel getal zijn")
    reeks = [float(x) for x in koersen]
    if any(not (0 < x < float("inf")) for x in reeks):
        raise ValueError("koersen moeten positief en eindig zijn")
    if soort in ("momentum", "slope"):
        if len(reeks) < periode + 1:
            raise ValueError("onvoldoende koerspunten")
        venster = reeks[-(periode + 1):]
        if soort == "momentum":
            return (venster[-1] / venster[0] - 1) * 100
        # Lineaire regressie van procentuele koers t.o.v. eerste punt.
        n = len(venster)
        xgem = (n - 1) / 2
        y = [(v / venster[0] - 1) * 100 for v in venster]
        ygem = sum(y) / n
        return sum((i - xgem) * (v - ygem) for i, v in enumerate(y)) / sum((i - xgem) ** 2 for i in range(n))
    if soort in ("momentum_verandering", "slope_verandering"):
        if len(reeks) < periode + 2:
            raise ValueError("onvoldoende koerspunten voor verandering")
        basis = soort.replace("_verandering", "")
        return indicator(reeks, basis, periode) - indicator(reeks[:-1], basis, periode)
    raise ValueError(f"onbekende indicator: {soort}")


def controleer_regel(regel, data):
    """Geeft status en berekende waarden terug; fouten worden zichtbaar gemaakt."""
    naam = regel.get("naam", "Naamloze regel")
    combinatie = regel.get("combinatie", "EN").upper()
    voorwaarden = regel.get("voorwaarden", [])
    if combinatie not in ("EN", "OF") or not voorwaarden:
        raise ValueError(f"{naam}: combinatie moet EN/OF zijn en voorwaarden mogen niet leeg zijn")
    resultaten = []
    for v in voorwaarden:
        ticker = v["ticker"]
        if ticker not in data:
            raise ValueError(f"{naam}: geen data voor {ticker}")
        waarde = indicator(data[ticker], v["indicator"], v["periode"])
        grens = float(v["grens"])
        operator = v["operator"]
        if operator == ">":
            voldoet = waarde > grens
        elif operator == "<":
            voldoet = waarde < grens
        elif operator == ">=":
            voldoet = waarde >= grens
        elif operator == "<=":
            voldoet = waarde <= grens
        else:
            raise ValueError(f"{naam}: onbekende operator {operator}")
        resultaten.append({"ticker": ticker, "indicator": v["indicator"], "periode": v["periode"], "waarde": round(waarde, 4), "operator": operator, "grens": grens, "voldoet": voldoet})
    actief = all(r["voldoet"] for r in resultaten) if combinatie == "EN" else any(r["voldoet"] for r in resultaten)
    return {"naam": naam, "actief": actief, "combinatie": combinatie, "voorwaarden": resultaten}


def controleer_regels(regels, data):
    return [controleer_regel(regel, data) for regel in regels]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Test met fictieve koersgegevens")
    parser.add_argument("--data", help="JSON-bestand met slotkoersen per ticker")
    parser.add_argument("--regels", help="JSON-bestand met signaalregels")
    args = parser.parse_args()
    if args.demo:
        # UITSLUITEND demonstratiegegevens, geen echte beurskoersen.
        data = {"GC=F": [100, 101, 102, 103, 104, 105], "BTC-USD": [100, 99, 98, 97, 96, 95]}
        regels = [{"naam": "Goud omhoog EN bitcoin omlaag", "combinatie": "EN", "voorwaarden": [
            {"ticker": "GC=F", "indicator": "slope", "periode": 2, "operator": ">", "grens": 0.5},
            {"ticker": "BTC-USD", "indicator": "momentum", "periode": 5, "operator": "<", "grens": -3}
        ]}]
    elif args.data and args.regels:
        data = json.loads(Path(args.data).read_text(encoding="utf-8"))
        regels = json.loads(Path(args.regels).read_text(encoding="utf-8"))
    else:
        parser.error("gebruik --demo of beide --data en --regels")
    for resultaat in controleer_regels(regels, data):
        print(f"\n{resultaat['naam']}: {'SIGNAAL' if resultaat['actief'] else 'geen signaal'}")
        for v in resultaat["voorwaarden"]:
            print(f"  {v['ticker']} {v['indicator']}({v['periode']}): {v['waarde']:+.3f}% {v['operator']} {v['grens']:+.3f}% -> {v['voldoet']}")


if __name__ == "__main__":
    main()
