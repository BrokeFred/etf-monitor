"""Market Monitor: samengestelde signalen op echte dagelijkse koersen.

Gebruik: python signalen.py
Demo zonder internet: python signalen.py --demo
"""
import argparse
import math

# Periode = aantal koersINTERVALLEN. Slope gebruikt periode + 1 koersen.
REGELS = [
    {
        "naam": "Goud omhoog EN Bitcoin omlaag",
        "logica": "EN",
        "voorwaarden": [
            {"ticker": "GC=F", "indicator": "slope", "periode": 2,
             "operator": ">", "waarde": 0.5},
            {"ticker": "BTC-USD", "indicator": "momentum", "periode": 5,
             "operator": "<", "waarde": -3.0},
        ],
    },
    {
        "naam": "Goud OF Bitcoin: momentum draait omhoog",
        "logica": "OF",
        "voorwaarden": [
            {"ticker": "GC=F", "indicator": "momentum_verandering", "periode": 5,
             "operator": ">", "waarde": 1.0},
            {"ticker": "BTC-USD", "indicator": "momentum_verandering", "periode": 5,
             "operator": ">", "waarde": 3.0},
        ],
    },
]


def slope(prijzen, periode):
    """Lineaire regressiehelling (% van gemiddelde prijs per koersinterval)."""
    y = prijzen[-(periode + 1):]
    if len(y) != periode + 1 or periode < 1:
        raise ValueError("Onvoldoende koersen voor slope")
    xgem = periode / 2
    ygem = sum(y) / len(y)
    if ygem <= 0:
        raise ValueError("Ongeldige gemiddelde koers")
    teller = sum((i - xgem) * (v - ygem) for i, v in enumerate(y))
    noemer = sum((i - xgem) ** 2 for i in range(len(y)))
    return (teller / noemer) / ygem * 100


def momentum(prijzen, periode):
    """Procentuele verandering over 'periode' koersintervallen."""
    if len(prijzen) < periode + 1 or periode < 1:
        raise ValueError("Onvoldoende koersen voor momentum")
    oud, nieuw = prijzen[-periode - 1], prijzen[-1]
    if oud <= 0:
        raise ValueError("Ongeldige beginkoers")
    return (nieuw / oud - 1) * 100


def indicator(prijzen, naam, periode):
    if naam == "slope":
        return slope(prijzen, periode)
    if naam == "momentum":
        return momentum(prijzen, periode)
    if naam == "slope_verandering":
        if len(prijzen) < periode + 2:
            raise ValueError("Onvoldoende koersen voor slope_verandering")
        return slope(prijzen, periode) - slope(prijzen[:-1], periode)
    if naam == "momentum_verandering":
        if len(prijzen) < periode + 2:
            raise ValueError("Onvoldoende koersen voor momentum_verandering")
        return momentum(prijzen, periode) - momentum(prijzen[:-1], periode)
    raise ValueError(f"Onbekende indicator: {naam}")


def vergelijk(uitkomst, operator, grens):
    if operator == ">":
        return uitkomst > grens
    if operator == "<":
        return uitkomst < grens
    if operator == ">=":
        return uitkomst >= grens
    if operator == "<=":
        return uitkomst <= grens
    raise ValueError(f"Onbekende operator: {operator}")


def haal_koersen_op(tickers):
    import yfinance as yf
    resultaat = {}
    for ticker in sorted(tickers):
        try:
            data = yf.Ticker(ticker).history(period="6mo", interval="1d", auto_adjust=True)
            if data.empty:
                print(f"WAARSCHUWING: geen gegevens voor {ticker}")
                continue
            waarden = [float(v) for v in data["Close"].dropna().tolist()]
            waarden = [v for v in waarden if math.isfinite(v) and v > 0]
            if not waarden:
                print(f"WAARSCHUWING: geen geldige koersen voor {ticker}")
                continue
            resultaat[ticker] = waarden
            print(f"{ticker}: {len(waarden)} dagkoersen, laatste {waarden[-1]:.2f}")
        except Exception as fout:
            print(f"WAARSCHUWING: ophalen {ticker} mislukt: {fout}")
    return resultaat


def controleer(regels, koersen):
    for regel in regels:
        print(f"\nREGEL: {regel['naam']} ({regel['logica']})")
        uitslagen = []
        onbekend = False
        for voorwaarde in regel["voorwaarden"]:
            ticker = voorwaarde["ticker"]
            try:
                if ticker not in koersen:
                    raise ValueError("koersen ontbreken")
                waarde = indicator(koersen[ticker], voorwaarde["indicator"],
                                   voorwaarde["periode"])
                waar = vergelijk(waarde, voorwaarde["operator"], voorwaarde["waarde"])
                uitslagen.append(waar)
                print(f"  {ticker} {voorwaarde['indicator']}({voorwaarde['periode']}): "
                      f"{waarde:+.3f}% {voorwaarde['operator']} "
                      f"{voorwaarde['waarde']:+.3f}% -> {waar}")
            except (ValueError, KeyError, TypeError) as fout:
                onbekend = True
                print(f"  {ticker}: NIET TE BEOORDELEN ({fout})")
        if onbekend or not uitslagen:
            print("UITKOMST: ONBEKEND (geen signaal bij ontbrekende gegevens)")
        else:
            actief = all(uitslagen) if regel["logica"] == "EN" else any(uitslagen)
            print("UITKOMST: SIGNAAL" if actief else "UITKOMST: geen signaal")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="test met fictieve koersen")
    args = parser.parse_args()
    if args.demo:
        koersen = {
            "GC=F": [100, 100, 100, 100, 100, 100, 101, 102, 103],
            "BTC-USD": [100, 100, 100, 100, 100, 99, 97, 96, 95],
        }
        print("DEMO: fictieve testkoersen, geen echte marktdata")
    else:
        tickers = {v["ticker"] for r in REGELS for v in r["voorwaarden"]}
        print("ECHTE DAGKOERSEN (Yahoo Finance)")
        koersen = haal_koersen_op(tickers)
    controleer(REGELS, koersen)


if __name__ == "__main__":
    main()
