"""Maak data.json voor het openbare dashboard."""
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import yfinance as yf

def laad_fondsen():
    pad = Path(__file__).with_name("fondsen.json")

    with open(pad, "r", encoding="utf-8") as bestand:
        gegevens = json.load(bestand)

    if not isinstance(gegevens, list):
        raise ValueError("fondsen.json moet een lijst bevatten")

    if len(gegevens) > 20:
        raise ValueError("Maximaal 20 fondsen toegestaan")

    fondsen = {}

    for fonds in gegevens:
        naam = fonds["naam"]
        ticker = fonds["ticker"]

        if ticker in fondsen.values():
            raise ValueError(f"Dubbele ticker: {ticker}")

        fondsen[naam] = ticker

    return fondsen


FONDSEN = laad_fondsen()
PERIODEN = (2, 5, 10, 20)

def waarden(koersen, n):
    # n = aantal intervallen; regressie gebruikt n+1 koersen.
    if len(koersen) < n + 2:
        return None
    def helling(segment):
        y = np.log(np.asarray(segment, dtype=float))
        x = np.arange(len(y), dtype=float)
        return float(np.polyfit(x, y, 1)[0] * 100)
    huidig = koersen[-(n+1):]
    vorig = koersen[-(n+2):-1]
    mom = (huidig[-1] / huidig[0] - 1) * 100
    vorig_mom = (vorig[-1] / vorig[0] - 1) * 100
    s = helling(huidig)
    return {"slope": round(s, 4), "momentum": round(float(mom), 4),
            "slope_verandering": round(s - helling(vorig), 4),
            "momentum_verandering": round(float(mom - vorig_mom), 4)}

def haal_koersen_op(ticker):
    try:
        data = yf.Ticker(ticker).history(period="6mo")

        if data.empty:
            print(f"WAARSCHUWING: Geen koersen voor {ticker}")
            return None

        koersen = data["Close"].dropna()

        if koersen.empty:
            print(f"WAARSCHUWING: Geen geldige koersen voor {ticker}")
            return None

        return data

    except Exception as fout:
        print(f"WAARSCHUWING: {ticker}: {fout}")
        return None
def haal_intraday_op(ticker):
    """Haal de laatste beschikbare 15-minutenkoersen op."""

    try:
        df = yf.Ticker(ticker).history(
            period="5d",
            interval="15m",
            auto_adjust=False,
            prepost=False
        )

        if df.empty:
            print(f"Geen intraday-koersen voor {ticker}")
            return None

        df = df.dropna(subset=["Close"])

        if df.empty:
            return None

        laatste = df.iloc[-1]

        return {
            "koers": round(float(laatste["Close"]), 5),
            "tijd": df.index[-1].isoformat(),
            "interval": "15m",
            "datums": [
                d.isoformat() for d in df.index
            ],
            "koersen": [
                round(float(v), 5)
                for v in df["Close"]
            ]
        }

    except Exception as fout:
        print(f"Intraday-fout {ticker}: {fout}")
        return None

def main():
    uitvoer = {
        "bijgewerkt_utc": datetime.now(timezone.utc).isoformat(),
        "fondsen": []
    }
    fouten = []

    for naam, ticker in FONDSEN.items():
        try:
            df = haal_koersen_op(ticker)

            if df is None or df.empty:
                raise ValueError("geen koersgegevens")

            df = df.dropna(subset=["Close"])
            koersen = [float(v) for v in df["Close"].tolist()]

            if len(koersen) < max(PERIODEN) + 2:
                raise ValueError("te weinig waarnemingen")

            intraday = haal_intraday_op(ticker)

            uitvoer["fondsen"].append({
                "naam": naam,
                "ticker": ticker,
                "datums": [
                    d.strftime("%Y-%m-%d") for d in df.index
                ],
                "koersen": [
                    round(v, 5) for v in koersen
                ],
                "indicatoren": {
                    str(n): waarden(koersen, n)
                    for n in PERIODEN
                },
                "intraday": intraday
            })

            print(f"OK: {naam} ({len(koersen)} koersen)")

        except Exception as exc:
            fouten.append(f"{naam}: {exc}")
            print(f"FOUT: {naam}: {exc}")

    if fouten:
        print(f"WAARSCHUWING: {len(fouten)} fonds(en) overgeslagen")

    Path("data.json").write_text(
        json.dumps(uitvoer, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("data.json aangemaakt")


if __name__ == "__main__":
    main()
