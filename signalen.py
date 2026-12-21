"""Controleer regels.json met echte koersen en stuur alleen nieuwe signalen."""
import html
import json
import math
from pathlib import Path

import numpy as np
import yfinance as yf

from telegram import stuur_telegram

ROOT = Path(__file__).resolve().parent
REGELS = ROOT / 'regels.json'
STATUS = ROOT / 'signaalstatus.json'


def lees_json(pad, standaard):
    if not pad.exists():
        return standaard
    return json.loads(pad.read_text(encoding='utf-8'))


def indicator_waarde(koersen, indicator, periode):
    n = int(periode)
    if not 1 <= n <= 120 or len(koersen) < n + 2:
        return None
    huidig = koersen[-n-1:]
    vorig = koersen[-n-2:-1]
    if not np.all(np.isfinite(koersen)) or np.any(koersen <= 0):
        return None

    def slope(reeks):
        x = np.arange(len(reeks), dtype=float)
        return float(np.polyfit(x, np.log(reeks), 1)[0] * 100)

    def momentum(reeks):
        return float((reeks[-1] / reeks[0] - 1) * 100)

    functies = {
        'slope': lambda: slope(huidig),
        'momentum': lambda: momentum(huidig),
        'slope_verandering': lambda: slope(huidig) - slope(vorig),
        'slopeDelta': lambda: slope(huidig) - slope(vorig),
        'momentum_verandering': lambda: momentum(huidig) - momentum(vorig),
        'momentumDelta': lambda: momentum(huidig) - momentum(vorig),
    }
    if indicator not in functies:
        raise ValueError(f'Onbekende indicator: {indicator}')
    return functies[indicator]()

def koersverandering_slotkoers(ticker):
    """
    Procentuele verandering tussen de laatste beschikbare
    intraday-koers en de slotkoers van de vorige sessie.
    """

    try:
        fonds = yf.Ticker(ticker)

        dagdata = fonds.history(
            period="10d",
            interval="1d",
            auto_adjust=False
        )

        intraday = fonds.history(
            period="5d",
            interval="15m",
            auto_adjust=False,
            prepost=False
        )

        if dagdata.empty or intraday.empty:
            return None

        dagdata = dagdata.dropna(subset=["Close"])
        intraday = intraday.dropna(subset=["Close"])

        if dagdata.empty or intraday.empty:
            return None

        actuele_koers = float(intraday["Close"].iloc[-1])
        actuele_datum = intraday.index[-1].date()

        vorige_dagen = dagdata[
            dagdata.index.date < actuele_datum
        ]

        if vorige_dagen.empty:
            return None

        vorige_slotkoers = float(
            vorige_dagen["Close"].iloc[-1]
        )

        if vorige_slotkoers <= 0:
            return None

        verandering = (
            actuele_koers / vorige_slotkoers - 1
        ) * 100

        print(
            f"{ticker}: laatste koers {actuele_koers:.2f}, "
            f"vorige slotkoers {vorige_slotkoers:.2f}, "
            f"verandering {verandering:+.2f}%"
        )

        return verandering

    except Exception as fout:
        print(f"Intraday-fout {ticker}: {fout}")
        return None

def evalueer(voorwaarde, cache):

    ticker = str(voorwaarde['ticker']).strip()
    indicator = voorwaarde['indicator']
    periode = voorwaarde.get('period', 2)

    # Nieuwe indicator: koersverandering sinds slotkoers
    if indicator == 'koersverandering_slotkoers':

        sleutel = ('intraday', ticker)

        if sleutel not in cache:
            cache[sleutel] = koersverandering_slotkoers(ticker)

        waarde = cache[sleutel]

    else:
        # Bestaande indicatoren blijven ongewijzigd
        if ticker not in cache:
            try:
                df = yf.Ticker(ticker).history(
                    period='1y',
                    auto_adjust=True
                )

                reeks = df['Close'].dropna().to_numpy(
                    dtype=float
                )

                cache[ticker] = reeks if len(reeks) else None

            except Exception as exc:
                print(f'Geen koersen voor {ticker}: {exc}')
                cache[ticker] = None

        reeks = cache[ticker]

        if reeks is None:
            return None, f'{ticker}: geen koersgegevens'

        waarde = indicator_waarde(
            reeks,
            indicator,
            periode
        )

    if waarde is None:
        return None, f'{ticker}: onvoldoende koersgegevens'

    op = html.unescape(str(voorwaarde['operator']))
    grens = float(voorwaarde['threshold'])

    if not math.isfinite(grens):
        raise ValueError('Ongeldige grenswaarde')

    vergelijkingen = {
        '>': waarde > grens,
        '<': waarde < grens,
        '>=': waarde >= grens,
        '<=': waarde <= grens
    }

    if op not in vergelijkingen:
        raise ValueError(f'Onbekende operator: {op}')

    regel = (
        f'{ticker} {indicator}({periode}): '
        f'{waarde:+.3f}% {op} {grens:+.3f}%'
    )

    return vergelijkingen[op], regel


def regel_resultaat(regel, cache):
    voorwaarden = regel.get('conditions', [])
    if not voorwaarden:
        return None, ['Geen voorwaarden']
    resultaten, details = [], []
    for v in voorwaarden:
        try:
            resultaat, detail = evalueer(v, cache)
        except (ValueError, KeyError, TypeError) as exc:
            resultaat, detail = None, f'Ongeldige voorwaarde: {exc}'
        resultaten.append(resultaat)
        details.append(detail)
    logica = str(regel.get('logic', 'EN')).upper()
    if logica == 'EN':
        actief = False if False in resultaten else (None if None in resultaten else True)
    elif logica == 'OF':
        actief = True if True in resultaten else (None if None in resultaten else False)
    else:
        actief = None
        details.append(f'Onbekende logica: {logica}')
    return actief, details


def main():
    regels = lees_json(REGELS, [])
    if not isinstance(regels, list):
        raise ValueError('regels.json moet een lijst zijn')
    vorige = lees_json(STATUS, None)
    eerste_keer = vorige is None
    if eerste_keer:
        vorige = {}
        print('Eerste uitvoering: beginsituatie vastleggen zonder meldingen.')
    if not isinstance(vorige, dict):
        raise ValueError('signaalstatus.json moet een object zijn')
    nieuwe = {}
    cache = {}
    for regel in regels:
        sleutel = str(regel['id'])
        naam = str(regel.get('name', sleutel))
        actief, details = regel_resultaat(regel, cache)
        print(f'\n{naam}: {actief}')
        for detail in details:
            print('  ' + detail)
        if actief is None:
            # Bij onzekere data de vorige status vasthouden.
            if sleutel in vorige:
                nieuwe[sleutel] = vorige[sleutel]
            continue
        if actief is True and not eerste_keer and vorige.get(sleutel, False) is False:
            bericht = (
                'MARKET MONITOR - NIEUW SIGNAAL\n'
                + naam + '\n'
                + '\n'.join(details)
            )

            try:
                verzonden = stuur_telegram(bericht)

                if verzonden:
                    print('Telegram-verzending bevestigd.')
                else:
                    print(
                        'WAARSCHUWING: Telegram-verzending '
                        'niet bevestigd.'
                    )

            except Exception as fout:
                print(
                    f'WAARSCHUWING: Telegram-fout: {fout}'
                )

        nieuwe[sleutel] = actief
    STATUS.write_text(json.dumps(nieuwe, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('\nStatus opgeslagen.')


if __name__ == '__main__':
    main()
