import yfinance as yf

# Onze eerste drie instrumenten
fondsen = {
    "Goud": "GC=F",
    "Bitcoin": "BTC-USD",
    "S&P 500 ETF": "SPY"
}

print("MARKET MONITOR")
print("=" * 45)

for naam, ticker in fondsen.items():

    print(f"\n{naam} ({ticker})")

    try:
        data = yf.Ticker(ticker).history(period="1mo")

        if data.empty:
            print("Geen koersgegevens gevonden")
            continue

        koersen = data["Close"].dropna()

        if len(koersen) < 2:
            print("Onvoldoende koersgegevens")
            continue

        laatste = koersen.iloc[-1]
        vorige = koersen.iloc[-2]

        verandering = (laatste / vorige - 1) * 100

        print(f"Laatste koers: {laatste:.2f}")
        print(f"Verandering: {verandering:+.2f}%")
        print(f"Aantal waarnemingen: {len(koersen)}")

    except Exception as fout:
        print(f"Fout bij ophalen: {fout}")

print("\nKlaar!")
