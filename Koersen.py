import yfinance as yf
from indicatoren import bereken_indicatoren

# Instrumenten die we volgen
fondsen = {
    "Goud": "GC=F",
    "Bitcoin": "BTC-USD",
    "S&P 500 ETF": "SPY"
}

# Analyseperioden
perioden = [2, 5, 10, 20]

print("MARKET MONITOR")
print("=" * 50)

for naam, ticker in fondsen.items():

    print(f"\n{naam} ({ticker})")
    print("-" * 50)

    try:
        # Historische koersen ophalen
        data = yf.Ticker(ticker).history(period="3mo")

        if data.empty:
            print("Geen koersgegevens gevonden")
            continue

        koersen = data["Close"].dropna()

        print(f"Laatste koers: {koersen.iloc[-1]:.2f}")

        # Indicatoren per periode
        for periode in perioden:

            if len(koersen) < periode + 2:
                print(f"\nPeriode {periode}: onvoldoende gegevens")
                continue

            resultaat = bereken_indicatoren(
                koersen.to_numpy(),
                periode=periode
            )

            print(f"\nPeriode: {periode}")
            print(resultaat)

    except Exception as fout:
        print(f"Fout bij {naam}: {fout}")

print("\nAnalyse voltooid!")
