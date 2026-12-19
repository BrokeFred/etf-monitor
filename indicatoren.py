"""Indicatoren voor Market Monitor.

Alle periodes zijn aantallen koersintervallen (bij dagkoersen: handelsdagen).
Slope is een lineaire regressie op de laatste `periode + 1` koersen,
genormaliseerd naar de eerste koers van dat venster (% per interval).
Momentum is de procentuele verandering over `periode` intervallen.
"""

from math import isfinite


def _koersen(prijzen):
    """Zet bijvoorbeeld een pandas Series om in een lijst geldige slotkoersen."""
    waarden = [float(x) for x in prijzen]
    if not waarden or any(not isfinite(x) or x <= 0 for x in waarden):
        raise ValueError("Koersen moeten eindige, positieve getallen zijn.")
    return waarden


def _controle(waarden, periode, extra=0):
    if isinstance(periode, bool) or not isinstance(periode, int) or periode < 1:
        raise ValueError("periode moet een positief geheel getal zijn.")
    nodig = periode + 1 + extra
    if len(waarden) < nodig:
        raise ValueError(f"Minimaal {nodig} koerswaarnemingen nodig; ontvangen: {len(waarden)}.")


def _slope_venster(venster):
    """Regressiehelling als percentage van de eerste koers per interval."""
    n = len(venster)
    x_gem = (n - 1) / 2
    y_gem = sum(venster) / n
    teller = sum((i - x_gem) * (y - y_gem) for i, y in enumerate(venster))
    noemer = sum((i - x_gem) ** 2 for i in range(n))
    return (teller / noemer) / venster[0] * 100


def slope(prijzen, periode=5):
    """Slope in % per koersinterval over de laatste `periode` intervallen."""
    waarden = _koersen(prijzen)
    _controle(waarden, periode)
    return _slope_venster(waarden[-(periode + 1):])


def momentum(prijzen, periode=5):
    """Procentuele koersverandering over de laatste `periode` intervallen."""
    waarden = _koersen(prijzen)
    _controle(waarden, periode)
    begin = waarden[-(periode + 1)]
    return (waarden[-1] / begin - 1) * 100


def slope_verandering(prijzen, periode=5):
    """Huidige slope min slope van 1 interval eerder (procentpunt/interval)."""
    waarden = _koersen(prijzen)
    _controle(waarden, periode, extra=1)
    huidige = _slope_venster(waarden[-(periode + 1):])
    vorige = _slope_venster(waarden[-(periode + 2):-1])
    return huidige - vorige


def momentum_verandering(prijzen, periode=5):
    """Huidig momentum min momentum van 1 interval eerder (procentpunt)."""
    waarden = _koersen(prijzen)
    _controle(waarden, periode, extra=1)
    huidig = (waarden[-1] / waarden[-(periode + 1)] - 1) * 100
    vorig = (waarden[-2] / waarden[-(periode + 2)] - 1) * 100
    return huidig - vorig


def bereken_indicatoren(prijzen, periode=5):
    """Bereken alle vier indicatoren; vraagt periode + 2 koersen."""
    return {
        "slope": slope(prijzen, periode),
        "momentum": momentum(prijzen, periode),
        "slope_verandering": slope_verandering(prijzen, periode),
        "momentum_verandering": momentum_verandering(prijzen, periode),
    }


if __name__ == "__main__":
    voorbeeld = [100, 101, 102, 101, 103, 105, 104]
    print("Test met voorbeeldkoersen (geen echte marktdata):")
    for naam, waarde in bereken_indicatoren(voorbeeld, periode=5).items():
        print(f"{naam}: {waarde:+.3f}")
