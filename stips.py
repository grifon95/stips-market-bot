
import re
from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from network import get


BASE_URL = "https://nscomex.com"
ARHIVA_URL = "https://nscomex.com/category/nedeljni-izvestaj/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/126 Safari/537.36"
    )
}


# ==========================================================
# PODEŠAVANJA
# ==========================================================

ROBE = {
    "psenica": {
        "naziv": "Pšenica",
        "kljucevi": [
            "pšenic",
            "psenic",
            "hlebno zrno",
            "hlebnog zrna",
        ],
        "min": 10.0,
        "max": 50.0,
    },

    "kukuruz": {
        "naziv": "Kukuruz",
        "kljucevi": [
            "kukuruz",
            "ove žitarice",
            "ove zitarice",
        ],
        "min": 10.0,
        "max": 50.0,
    },

    "soja": {
        "naziv": "Soja",
        "kljucevi": [
            "soj",
            "uljaric",
        ],
        "min": 30.0,
        "max": 100.0,
    },
}


REALIZACIJA = (
    "trgovan",
    "trgovalo",
    "prometovan",
    "prometovana",
    "prometovano",
    "realizovan",
    "realizovana",
    "realizovano",
    "zaključen",
    "zaključeni",
    "zaključena",
    "zakljucen",
    "zakljuceni",
    "kupoprodajni ugovor",
    "berzanski ugovor",
)

PONDER = (
    "ponder",
)

PROSEK = (
    "prosečna",
    "prosecna",
    "prosečni",
    "prosecni",
)

PONUDA_TRAZNJA = (
    "tražnj",
    "traznj",
    "ponud",
    "nuđen",
    "nuden",
    "ponuđen",
