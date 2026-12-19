import json
import html
from pathlib import Path

import numpy as np
import yfinance as yf


REGELS_BESTAND = Path(__file__).with_name("regels.json")


def laad_regels():
    with open(REGELS_BESTAND, "r", encoding="utf-8") as bestand:
        regels = json.load(bestand)

    if not isinstance(regels, list):
        raise ValueError("regels.json moet een lijst bevatten")

    return regels


def haal_koersen_op(ticker):
    try:
        data = yf.Ticker(ticker).history(
            period="6mo",
            auto_adjust=True
        )

        if data.empty:
            print(f"WAARSCHUWING: Geen koersen voor {ticker}")
            return None

        koersen = data["Close"].dropna()

        if koersen.empty:
            return None

        return koersen.to_numpy(dtype=float)

    except Exception as fout:
        print(f"FOUT bij {ticker}: {fout}")
        return None


def bereken_indicator(koersen, indicator, periode):

    n = int(periode)

    if n < 1 or len(koersen) < n + 2:
        return None

    if np.any(~np.isfinite(koersen)) or np.any(koersen <= 0):
        return None

    huidig = koersen[-(n + 1):]
    vorig = koersen[-(n + 2):-1]

    def slope(reeks):
        x = np.arange(len(reeks), dtype=float)
        y = np.log(reeks)
        return float(np.polyfit(x, y, 1)[0] * 100)

    def momentum(reeks):
        return float((reeks[-1] / reeks[0] - 1) * 100)

    if indicator == "slope":
        return slope(huidig)

    if indicator == "momentum":
        return momentum(huidig)

    if indicator in ("slope_verandering", "slopeDelta"):
        return slope(huidig) - slope(vorig)

    if indicator in ("momentum_verandering", "momentumDelta"):
        return momentum(huidig) - momentum(vorig)

    raise ValueError(f"Onbekende indicator: {indicator}")


def vergelijk(waarde, operator, grens):

    operator = html.unescape(operator)

    if operator == ">":
        return waarde > grens

    if operator == "<":
        return waarde < grens

    if operator == ">=":
        return waarde >= grens

    if operator == "<=":
        return waarde <= grens

    raise ValueError(f"Onbekende operator: {operator}")


def controleer_voorwaarde(voorwaarde, koers_cache):

    ticker = voorwaarde["ticker"]
    indicator = voorwaarde["indicator"]
    periode = int(voorwaarde["period"])
    operator = voorwaarde["operator"]
    grens = float(voorwaarde["threshold"])

    if ticker not in koers_cache:
        koers_cache[ticker] = haal_koersen_op(ticker)

    koersen = koers_cache[ticker]

    if koersen is None:
        print(f"  {ticker}: ONBEKEND (geen koersgegevens)")
        return None

    waarde = bereken_indicator(
        koersen,
        indicator,
        periode
    )

    if waarde is None:
        print(f"  {ticker}: ONBEKEND (onvoldoende gegevens)")
        return None

    resultaat = vergelijk(waarde, operator, grens)

    status = "WAAR" if resultaat else "ONWAAR"

    print(
        f"  {ticker} | {indicator}({periode}) "
        f"= {waarde:+.3f}% "
        f"{html.unescape(operator)} {grens:+.3f}% "
        f"=> {status}"
    )

    return resultaat


def controleer_regel(regel, koers_cache):

    naam = regel.get("name", "Naamloze regel")
    logica = regel.get("logic", "EN").upper()
    voorwaarden = regel.get("conditions", [])

    print(f"\nREGEL: {naam}")
    print(f"Combinatie: {logica}")

    if not voorwaarden:
        print("Geen voorwaarden")
        return None

    resultaten = []

    for voorwaarde in voorwaarden:
        try:
            resultaat = controleer_voorwaarde(
                voorwaarde,
                koers_cache
            )
        except Exception as fout:
            print(f"  FOUT: {fout}")
            resultaat = None

        resultaten.append(resultaat)

    if logica == "EN":
        if False in resultaten:
            actief = False
        elif None in resultaten:
            actief = None
        else:
            actief = True

    elif logica == "OF":
        if True in resultaten:
            actief = True
        elif None in resultaten:
            actief = None
        else:
            actief = False

    else:
        print(f"Onbekende combinatie: {logica}")
        return None

    if actief is True:
        print("RESULTAAT: SIGNAAL")

    elif actief is False:
        print("RESULTAAT: geen signaal")

    else:
        print("RESULTAAT: ONBEKEND")

    return actief


def main():

    print("=" * 55)
    print("MARKET MONITOR - SIGNALEN")
    print("=" * 55)

    regels = laad_regels()

    print(f"Aantal regels: {len(regels)}")

    koers_cache = {}

    for regel in regels:
        controleer_regel(regel, koers_cache)

    print("\nControle voltooid")


if __name__ == "__main__":
    main()
