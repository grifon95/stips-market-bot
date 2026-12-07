
import re
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from network import get


# ==========================================================
# PODEŠAVANJA
# ==========================================================

BASE_URL = "https://nscomex.com"
ARHIVA_URL = "https://nscomex.com/category/nedeljni-izvestaj/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/126 Safari/537.36"
    )
}

PROIZVODI = {
    "🌾 Pšenica": {
        "kolona": "psenica",
        "kljucevi": [
            "pšenic",
            "psenic",
            "hlebno zrno",
            "hlebnog zrna",
        ],
    },

    "🌽 Kukuruz": {
        "kolona": "kukuruz",
        "kljucevi": [
            "kukuruz",
        ],
    },

    "🫘 Soja": {
        "kolona": "soja",
        "kljucevi": [
            "soj",
        ],
    },
}


# ==========================================================
# POMOĆNE FUNKCIJE
# ==========================================================

def normalizuj_tekst(tekst):

    tekst = tekst.replace("\xa0", " ")
    tekst = re.sub(r"\s+", " ", tekst)

    return tekst.strip()


def broj_procenta(vrednost):

    return float(vrednost.replace(",", "."))


def podeli_na_recenice(tekst):

    tekst = normalizuj_tekst(tekst)

    return [
        deo.strip()
        for deo in re.split(
            r"(?<=[.!?])\s+",
            tekst
        )
        if deo.strip()
    ]


# ==========================================================
# PRONAĐI NAJNOVIJI IZVEŠTAJ
# ==========================================================

def pronadji_najnoviji_izvestaj():

    response = get(
        ARHIVA_URL,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    kandidati = []

    for a in soup.find_all("a", href=True):

        href = urljoin(
            BASE_URL,
            a["href"]
        )

        rezultat = re.search(
            r"/nedeljni-izvestaj/(\d+)-",
            href
        )

        if not rezultat:
            continue

        broj_izvestaja = int(
            rezultat.group(1)
        )

        kandidati.append(
            (broj_izvestaja, href)
        )

    if not kandidati:

        raise RuntimeError(
            "Analiza: nije pronađen "
            "najnoviji izveštaj Produktne berze."
        )

    kandidati.sort(
        key=lambda x: x[0],
        reverse=True
    )

    broj_izvestaja, link = kandidati[0]

    return broj_izvestaja, link


# ==========================================================
# PREPOZNAVANJE KULTURE U REČENICI
# ==========================================================

def prepoznaj_proizvod(recenica):

    mali = recenica.lower()

    pogodjeni = []

    for ime, podaci in PROIZVODI.items():

        if any(
            kljuc in mali
            for kljuc in podaci["kljucevi"]
        ):

            pogodjeni.append(
                podaci["kolona"]
            )

    if len(pogodjeni) == 1:
        return pogodjeni[0]

    return None


# ==========================================================
# PROVERA DA LI SE POMINJE DRUGA KULTURA
# ==========================================================

DRUGE_KULTURE = [
    "ječam",
    "jecam",
    "suncokret",
    "uljana repica",
    "repica",
    "ovas",
    "raž",
    "raz",
    "tritikale",
    "stočni grašak",
    "stocni grasak",
]


def pominje_drugu_kulturu(recenica):

    tekst = recenica.lower()

    return any(
        kultura in tekst
        for kultura in DRUGE_KULTURE
    )


# ==========================================================
# IZVLAČENJE REČENICA IZ IZVEŠTAJA
# ==========================================================

def izvuci_recenice(soup):

    recenice = []

    for p in soup.find_all("p"):

        tekst = normalizuj_tekst(
            p.get_text(" ", strip=True)
        )

        if not tekst:
            continue

        recenice.extend(
            podeli_na_recenice(tekst)
        )

    return recenice


# ==========================================================
# IZVLAČENJE ZVANIČNOG PROCENTA
# ==========================================================

def procenat_iz_teksta(tekst):

    tekst = normalizuj_tekst(
        tekst
    ).lower()

    rezultat = re.search(
        r"(\d+(?:[.,]\d+)?)\s*%",
        tekst
    )

    if not rezultat:
        return None

    vrednost = broj_procenta(
        rezultat.group(1)
    )

    if vrednost >= 15:
        return None

    pozitivne_reci = [
        "rast",
        "porast",
        "povećanje",
        "povecanje",
        "viša",
        "vise",
        "viši",
        "visi",
        "višu",
        "visu",
        "povećana",
        "povecana",
        "povećan",
        "povecan",
    ]

    negativne_reci = [
        "pad",
        "smanjenje",
        "niža",
        "niza",
        "niži",
        "nizi",
        "nižu",
        "nizu",
        "manje",
        "smanjena",
        "smanjen",
    ]

    ima_rast = any(
        rec in tekst
        for rec in pozitivne_reci
    )

    ima_pad = any(
        rec in tekst
        for rec in negativne_reci
    )

    if ima_rast and not ima_pad:
        return abs(vrednost)

    if ima_pad and not ima_rast:
        return -abs(vrednost)

    return None


# ==========================================================
# ZVANIČNE PROMENE IZ NAJNOVIJEG IZVEŠTAJA
# ==========================================================

def uzmi_zvanicne_promene():

    promene = {
        "psenica": None,
        "kukuruz": None,
        "soja": None,
    }

    try:

        broj_izvestaja, link = (
            pronadji_najnoviji_izvestaj()
        )

        response = get(
            link,
            headers=HEADERS,
            timeout=30
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        recenice = izvuci_recenice(
            soup
        )

        print("\nZVANIČNI PROCENTI:")

        print(
            "Izveštaj:",
            f"#{broj_izvestaja}"
        )

        print(
            "Link:",
            link
        )

        # Pamtimo poslednju prepoznatu kulturu.
        # Tako naredne rečenice bez naziva kulture
        # pripadaju prethodno prepoznatoj kulturi.

        aktivna_roba = None

        pronadjeni_procenti = {
            "psenica": [],
            "kukuruz": [],
            "soja": [],
        }

        for recenica in recenice:

            pripada = prepoznaj_proizvod(
                recenica
            )

            if pripada is not None:

                aktivna_roba = pripada

            elif pominje_drugu_kulturu(recenica):

                # Ne prenosimo kontekst na drugu,
                # nepovezanu kulturu.

                aktivna_roba = None

            if aktivna_roba is None:
                continue

            procenat = procenat_iz_teksta(
                recenica
            )

            if procenat is None:
                continue

            pronadjeni_procenti[
                aktivna_roba
            ].append(
                (procenat, recenica)
            )

        # Proveravamo rezultate za svaku kulturu.

        for ime, podaci in PROIZVODI.items():

            kolona = podaci["kolona"]

            kandidati = pronadjeni_procenti[
                kolona
            ]

            jedinstveni = set(
                round(item[0], 4)
                for item in kandidati
            )

            if len(jedinstveni) == 1:

                pronadjen = kandidati[0][0]

                promene[kolona] = pronadjen

                print(
                    f"{ime}: {pronadjen:+.2f}%"
                )

                print(
                    "Iz rečenice:",
                    kandidati[0][1]
                )

            elif len(jedinstveni) > 1:

                print(
                    f"{ime}: pronađeno je više "
                    "različitih procenata."
                )

                for procenat, recenica in kandidati:

                    print(
                        f"  {procenat:+.2f}% | {recenica}"
                    )

                print(
                    "Koristiće se CSV kao rezerva."
                )

            else:

                print(
                    f"{ime}: zvanična promena "
                    "nije pronađena → koristiće se CSV."
                )

    except Exception as greska:

        print(
            "\n⚠️ Zvanični procenti trenutno "
            "nisu mogli biti pročitani."
        )

        print(
            "Razlog:",
            greska
        )

        print(
            "Koristi se CSV obračun kao rezerva."
        )

    return promene


# ==========================================================
# GLAVNA ANALIZA
# ==========================================================

def napravi_analizu():

    fajl = "istorija_cena.csv"

    df = pd.read_csv(fajl)

    print("\n================")
    print(" STIPS ANALIZA ")
    print("================")

    if len(df) < 2:

        return (
            "Nema dovoljno podataka "
            "za analizu"
        )

    poslednja = df.iloc[-1]
    prethodna = df.iloc[-2]

    # ==================================================
    # SIGURNOSNI OPSEZI
    # ==================================================

    opsezi = {
        "psenica": (10, 40),
        "kukuruz": (10, 40),
        "soja": (30, 100),
    }

    proizvodi = {
        "🌾 Pšenica": "psenica",
        "🌽 Kukuruz": "kukuruz",
        "🫘 Soja": "soja",
    }

    # ==================================================
    # PROVERA CENA
    # ==================================================

    for ime, kolona in proizvodi.items():

        nova = poslednja[kolona]

        if pd.isna(nova):

            raise RuntimeError(
                f"{ime}: nova cena nije pronađena."
            )

        nova = float(nova)

        minimum, maksimum = opsezi[kolona]

        if nova < minimum or nova > maksimum:

            raise RuntimeError(
                f"{ime}: sumnjiva cena "
                f"{nova:.2f} din/kg. "
                f"Dozvoljeni opseg: "
                f"{minimum}-{maksimum} din/kg."
            )

    # ==================================================
    # UZIMAMO ZVANIČNE PROCENTE
    # ==================================================

    zvanicne_promene = (
        uzmi_zvanicne_promene()
    )

    poruka = "📊 STIPS MARKET ANALIZA\n\n"

    # ==================================================
    # ANALIZA
    # ==================================================

    for ime, kolona in proizvodi.items():

        stara = prethodna[kolona]
        nova = poslednja[kolona]

        if pd.isna(stara) or pd.isna(nova):
            continue

        stara = float(stara)
        nova = float(nova)

        if stara <= 0:

            raise RuntimeError(
                f"{ime}: prethodna cena nije validna."
            )

        # ==================================================
        # MATEMATIČKA PROMENA IZ CSV-a
        # ==================================================

        csv_promena = (
            (nova - stara) / stara
        ) * 100

        # ==================================================
        # ZAŠTITA OD PARSER GREŠKE
        # ==================================================

        if abs(csv_promena) >= 15:

            raise RuntimeError(
                f"{ime}: detektovana sumnjiva "
                f"promena od {csv_promena:.2f}% "
                f"({stara:.2f} -> {nova:.2f} din/kg). "
                "Moguća parser greška."
            )

        # ==================================================
        # KOJI PROCENAT PRIKAZUJEMO?
        # ==================================================

        zvanicna = zvanicne_promene.get(
            kolona
        )

        if zvanicna is not None:

            promena = zvanicna
            izvor_promene = "zvanični izveštaj"

        else:

            promena = csv_promena
            izvor_promene = "CSV obračun"

        # ==================================================
        # DEBUG
        # ==================================================

        print(f"\n{ime}")

        print(
            "Cena:",
            f"{nova:.2f}"
        )

        print(
            "CSV promena:",
            f"{csv_promena:+.2f}%"
        )

        if zvanicna is not None:

            print(
                "Zvanična promena:",
                f"{zvanicna:+.2f}%"
            )

        else:

            print(
                "Zvanična promena: "
                "nije objavljena/pronađena"
            )

        print(
            "Za Telegram koristim:",
            izvor_promene
        )

        # ==================================================
        # SIGNAL
        # ==================================================

        if promena >= 5:

            signal = (
                "🔴 VELIKI RAST - "
                "pratiti prodaju"
            )

        elif promena <= -5:

            signal = (
                "🟢 PAD CENE - "
                "moguće kupovanje"
            )

        else:

            signal = "🟡 STABILNO"

        poruka += f"""
{ime}

Cena: {nova:.2f} din/kg
Promena: {promena:+.2f}%

Signal:
{signal}

"""

    print(
        "\n✅ Sigurnosna provera cena prošla."
    )

    return poruka
