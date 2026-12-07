
import os
import sys
import traceback
import requests
from datetime import datetime

from stips import uzmi_cene
from istorija import sacuvaj_cene
from analiza import napravi_analizu
from grafikon import napravi_grafikon


print("🚀 STIPS BOT START")

datum_provere = datetime.now().strftime("%d.%m.%Y")
token = os.environ["BOT_TOKEN"]
chat_id = os.environ["CHAT_ID"]

faza = "Pokretanje"


def posalji_telegram_poruku(tekst):
    url = f"https://api.telegram.org/bot{token}/sendMessage"

    response = requests.post(
        url,
        data={
            "chat_id": chat_id,
            "text": tekst,
            "disable_web_page_preview": True
        },
        timeout=30
    )

    print("\nTelegram tekst status:", response.status_code)
    print(response.text)
    response.raise_for_status()

    rezultat = response.json()

    if not rezultat.get("ok"):
        raise RuntimeError(
            f"Telegram nije prihvatio poruku: {rezultat}"
        )


def posalji_grafikon(putanja):
    url = f"https://api.telegram.org/bot{token}/sendPhoto"

    with open(putanja, "rb") as slika:
        response = requests.post(
            url,
            data={
                "chat_id": chat_id,
                "caption": "📈 STIPS grafikon cena"
            },
            files={"photo": slika},
            timeout=60
        )

    print("\nTelegram slika status:", response.status_code)
    print(response.text)
    response.raise_for_status()

    rezultat = response.json()

    if not rezultat.get("ok"):
        raise RuntimeError(
            f"Telegram nije prihvatio grafikon: {rezultat}"
        )


try:
    faza = "Preuzimanje izveštaja i cena"
    print(f"\n▶ FAZA: {faza}")

    cene, podaci_izvestaja = uzmi_cene()

    print("\nIZVUČENO:")
    print(cene)

    print("\nIZVEŠTAJ:")
    print(podaci_izvestaja)


    faza = "Provera nedostajućih cena"

    nedostajuce_cene = [
        proizvod for proizvod, cena in cene.items()
        if cena is None
    ]

    if nedostajuce_cene:
        raise RuntimeError(
            "Nisu pronađene cene za: "
            + ", ".join(nedostajuce_cene)
        )


    faza = "Čuvanje istorije cena"
    print(f"\n▶ FAZA: {faza}")

    istorija = sacuvaj_cene(cene)

    print("\nISTORIJA:")
    print(istorija)


    faza = "Analiza cena i procenata"
    print(f"\n▶ FAZA: {faza}")

    analiza = napravi_analizu()

    print("\nANALIZA:")
    print(analiza)


    faza = "Pravljenje grafikona"
    print(f"\n▶ FAZA: {faza}")

    grafikon = napravi_grafikon()

    print("\nGRAFIKON NAPRAVLJEN:")
    print(grafikon)


    zaglavlje = f"""
📊 STIPS MARKET ALERT
Provera izvršena:
{datum_provere}
Zvanični izveštaj:
{podaci_izvestaja['naslov']}
Objavljen:
{podaci_izvestaja['datum_objave']}
Izvor:
{podaci_izvestaja['link']}
"""

    if "Nema dovoljno podataka" in analiza:
        poruka = f"""
{zaglavlje}
🌾 Pšenica:
{cene['psenica']:.2f} din/kg bez PDV-a
🌽 Kukuruz:
{cene['kukuruz']:.2f} din/kg bez PDV-a
🫘 Soja:
{cene['soja']:.2f} din/kg bez PDV-a
⚠️ Još nema dovoljno istorije za trend analizu.
"""
    else:
        poruka = f"""
{zaglavlje}
{analiza}
"""

    print("\nPORUKA:")
    print(poruka)


    faza = "Slanje Telegram poruke"
    print(f"\n▶ FAZA: {faza}")

    posalji_telegram_poruku(poruka)


    faza = "Slanje Telegram grafikona"
    print(f"\n▶ FAZA: {faza}")

    posalji_grafikon(grafikon)


    print("\n✅ STIPS BOT JE USPEŠNO ZAVRŠIO RAD")


except Exception as greska:

    print("\n❌ GREŠKA")
    print("Faza:", faza)
    print("Detalj:", repr(greska))

    traceback.print_exc()

    upozorenje = f"""
⚠️ STIPS BOT GREŠKA

Provera izvršena:
{datum_provere}

Faza:
{faza}

Detalj greške:
{str(greska)}

Proveri GitHub Actions log.
"""

    try:
        posalji_telegram_poruku(upozorenje)

    except Exception as telegram_greska:
        print("\nNije moguće poslati Telegram upozorenje:")
        print(repr(telegram_greska))

    sys.exit(1)
