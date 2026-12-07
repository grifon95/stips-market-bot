
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def napravi_sesiju():
    retry = Retry(
        total=4,
        connect=4,
        read=4,
        status=4,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=frozenset(["GET"]),
        respect_retry_after_header=True,
    )

    adapter = HTTPAdapter(max_retries=retry)

    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    return session


SESSION = napravi_sesiju()


def get(url, **kwargs):
    kwargs.setdefault("timeout", 30)
    return SESSION.get(url, **kwargs)
