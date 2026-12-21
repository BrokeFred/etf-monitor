import os
import json
import urllib.request
import urllib.error


def stuur_telegram(bericht):

    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise ValueError("Telegram-instellingen ontbreken")

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    gegevens = json.dumps({
        "chat_id": chat_id,
        "text": bericht
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=gegevens,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=20
        ) as response:
            resultaat = json.load(response)

        if not resultaat.get("ok"):
            print("Telegram heeft het bericht geweigerd")
            return False

        print("Telegram-bericht bevestigd")
        return True

    except TimeoutError:
        print(
            "WAARSCHUWING: Telegram-timeout. "
            "Het bericht kan wel zijn ontvangen."
        )
        return False

    except urllib.error.HTTPError as fout:
        print(f"Telegram HTTP-fout: {fout.code}")
        return False

    except urllib.error.URLError as fout:
        print(f"Telegram verbindingsfout: {fout.reason}")
        return False


if __name__ == "__main__":
    succes = stuur_telegram(
        "Market Monitor\n\nTelegram-testbericht."
    )

    if not succes:
        print("Verzending niet bevestigd.")
