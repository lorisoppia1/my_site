"""Lettura delle estrazioni MillionDay dal sito milliondaylotto.it.

Qui non si usa il database: le funzioni restituiscono solo dati,
il salvataggio lo fa app.py.
"""

import re
from datetime import date, datetime, time, timedelta
from typing import NamedTuple
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup, NavigableString

URL_ARCHIVIO = "https://milliondaylotto.it/archivio/{anno}"

# Gli orari sono italiani, mentre il server (es. Railway) può essere in UTC
ROMA = ZoneInfo("Europe/Rome")
ORARI_ESTRAZIONI = (time(13, 0), time(20, 30))
# Tempo che diamo al sito per pubblicare i numeri dopo l'estrazione
MARGINE_PUBBLICAZIONE = timedelta(minutes=30)

# Es. "Concorso n. 684 (20:30)"
RE_CONCORSO = re.compile(r"Concorso n\.\s*(\d+)\s*\((\d{1,2}):(\d{2})\)")


class EstrazioneLetta(NamedTuple):
    data: date
    ora: time
    concorso: int
    numeri: list[int]


def adesso_in_italia():
    return datetime.now(ROMA)


def ultima_estrazione_attesa(adesso):
    """Data e ora dell'ultima estrazione che il sito dovrebbe già mostrare.

    Le estrazioni sono tutti i giorni alle 13:00 e alle 20:30.
    """
    oggi = adesso.date()
    for orario in reversed(ORARI_ESTRAZIONI):
        if datetime.combine(oggi, orario, tzinfo=ROMA) + MARGINE_PUBBLICAZIONE <= adesso:
            return oggi, orario
    return oggi - timedelta(days=1), ORARI_ESTRAZIONI[-1]


def scarica_anno(anno):
    """Scarica la pagina dell'archivio di un anno e ne restituisce le estrazioni.

    Solleva requests.RequestException se il sito non risponde
    e ValueError se la pagina non ha più il formato previsto.
    """
    risposta = requests.get(URL_ARCHIVIO.format(anno=anno), timeout=20)
    risposta.raise_for_status()
    return leggi_archivio(risposta.text)


def leggi_archivio(html):
    """Estrae le estrazioni dall'HTML della pagina archivio."""
    pagina = BeautifulSoup(html, "html.parser")
    tabella = pagina.find("table", class_="archive")
    if tabella is None:
        raise ValueError("Nella pagina non c'è la tabella dell'archivio")

    estrazioni = []
    for riga in tabella.select("tbody > tr"):
        celle = riga.find_all("td", recursive=False)
        if len(celle) != 2:
            raise ValueError("Riga dell'archivio con un formato inatteso")
        cella_data, cella_numeri = celle
        # Il link è del tipo /estrazioni/08-12-2026: più comodo del testo in italiano
        link = cella_data.find("a", href=True)
        if link is None:
            raise ValueError("Riga dell'archivio senza il link alla data")
        giorno = link["href"].rstrip("/").rsplit("/", 1)[-1]
        data = datetime.strptime(giorno, "%d-%m-%Y").date()
        estrazioni.extend(leggi_cella(cella_numeri, data))
    return estrazioni


def leggi_cella(cella, data):
    """Legge le estrazioni di un giorno.

    Nella cella si alternano il testo "Concorso n. 684 (20:30)" e la lista
    dei 5 numeri. Dopo arriva il blocco "Extra MillionDay", che non ci serve.
    """
    estrazioni = []
    intestazione = None
    for elemento in cella.children:
        if isinstance(elemento, NavigableString):
            trovato = RE_CONCORSO.search(elemento)
            if trovato:
                intestazione = trovato
        elif elemento.name == "div":  # inizio del blocco "Extra MillionDay"
            break
        elif elemento.name == "ul" and "balls" in elemento.get("class", []):
            if intestazione is None:
                raise ValueError(f"Numeri senza concorso il {data}")
            numeri = [int(palla.get_text()) for palla in elemento.select("li.ball")]
            if len(numeri) != 5 or not all(1 <= n <= 55 for n in numeri):
                raise ValueError(f"Numeri non validi il {data}: {numeri}")
            concorso, ore, minuti = (int(x) for x in intestazione.groups())
            estrazioni.append(EstrazioneLetta(data, time(ore, minuti), concorso, numeri))
            intestazione = None
    return estrazioni
