import os
import random
from datetime import date

import requests
from flask import Flask, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError

import million_day


def database_url():
    """Su Railway usa PostgreSQL (variabile DATABASE_URL), in locale un file SQLite."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        # Percorso relativo: Flask-SQLAlchemy lo crea in instance/locale.db
        return "sqlite:///locale.db"
    # Railway fornisce "postgresql://..." (o il vecchio "postgres://"),
    # mentre SQLAlchemy con il driver psycopg 3 vuole "postgresql+psycopg://..."
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url()
db = SQLAlchemy(app)


class Contatore(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    visite = db.Column(db.Integer, nullable=False, default=0)


class Estrazione(db.Model):
    """Un'estrazione del MillionDay: 2 al giorno, alle 13:00 e alle 20:30."""

    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.Date, nullable=False)
    ora = db.Column(db.Time, nullable=False)
    concorso = db.Column(db.Integer, nullable=False)  # riparte da 1 ogni anno
    n1 = db.Column(db.Integer, nullable=False)
    n2 = db.Column(db.Integer, nullable=False)
    n3 = db.Column(db.Integer, nullable=False)
    n4 = db.Column(db.Integer, nullable=False)
    n5 = db.Column(db.Integer, nullable=False)

    # La stessa estrazione non può essere salvata due volte
    __table_args__ = (db.UniqueConstraint("data", "ora"),)

    # Permette di leggere e scrivere i 5 numeri come lista: Estrazione(numeri=[...])
    @property
    def numeri(self):
        return [self.n1, self.n2, self.n3, self.n4, self.n5]

    @numeri.setter
    def numeri(self, valori):
        self.n1, self.n2, self.n3, self.n4, self.n5 = valori


# All'avvio crea le tabelle mancanti e la riga del contatore.
# Non modifica le tabelle già esistenti: per quello servirà Flask-Migrate.
with app.app_context():
    db.create_all()
    if db.session.get(Contatore, 1) is None:
        db.session.add(Contatore(id=1, visite=0))
        db.session.commit()


@app.route("/")
def index():
    contatore = db.session.get(Contatore, 1)
    # Il +1 lo calcola il database: nessuna visita persa con richieste simultanee
    contatore.visite = Contatore.visite + 1
    db.session.commit()
    return render_template("index.html", visite=contatore.visite)


@app.route("/sw.js")
def service_worker():
    # Il service worker della PWA sta in static/, ma va servito dalla radice:
    # da /static/sw.js controllerebbe solo le pagine sotto /static/
    return app.send_static_file("sw.js")


# Limiti della pagina /random, per evitare richieste enormi
MAX_SEQUENZE = 100
MAX_NUMERI = 100
MAX_VALORE = 1_000_000


@app.route("/random")
def pagina_random():
    # Il form usa GET: i valori arrivano nell'URL, così la pagina li rimette
    # nei campi e ogni clic su "Genera" produce sequenze nuove.
    # Un valore mancante o non numerico diventa quello predefinito.
    quante = request.args.get("quante", 1, type=int)
    numeri = request.args.get("numeri", 5, type=int)
    minimo = request.args.get("minimo", 1, type=int)
    massimo = request.args.get("massimo", 55, type=int)

    sequenze = []
    errore = None
    if request.args:  # il form è stato inviato
        errore = controlla_parametri(quante, numeri, minimo, massimo)
        if errore is None:
            intervallo = range(minimo, massimo + 1)
            # sample estrae numeri tutti diversi tra loro; poi li ordiniamo
            sequenze = [
                sorted(random.sample(intervallo, numeri)) for _ in range(quante)
            ]

    return render_template(
        "random.html",
        quante=quante,
        numeri=numeri,
        minimo=minimo,
        massimo=massimo,
        sequenze=sequenze,
        errore=errore,
        max_sequenze=MAX_SEQUENZE,
        max_numeri=MAX_NUMERI,
        max_valore=MAX_VALORE,
    )


def controlla_parametri(quante, numeri, minimo, massimo):
    """Restituisce il messaggio d'errore, o None se i valori vanno bene."""
    if not 1 <= quante <= MAX_SEQUENZE:
        return f"Puoi generare da 1 a {MAX_SEQUENZE} sequenze."
    if not 1 <= numeri <= MAX_NUMERI:
        return f"Ogni sequenza può avere da 1 a {MAX_NUMERI} numeri."
    if abs(minimo) > MAX_VALORE or abs(massimo) > MAX_VALORE:
        return f"Minimo e massimo devono essere tra -{MAX_VALORE} e {MAX_VALORE}."
    if minimo > massimo:
        return "Il minimo non può essere maggiore del massimo."
    disponibili = massimo - minimo + 1
    if numeri > disponibili:
        return (
            f"Tra {minimo} e {massimo} ci sono solo {disponibili} numeri: "
            f"non bastano per sequenze da {numeri} numeri senza ripetizioni."
        )
    return None


MESI = (
    "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno",
    "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre",
)


@app.template_filter("data_italiana")
def data_italiana(giorno):
    """Nei template: {{ estrazione.data | data_italiana }} → "8 dicembre 2026"."""
    return f"{giorno.day} {MESI[giorno.month - 1]} {giorno.year}"


def ultime_estrazioni(quante):
    """Le estrazioni salvate più recenti, dalla più nuova."""
    return db.session.scalars(
        db.select(Estrazione)
        .order_by(Estrazione.data.desc(), Estrazione.ora.desc())
        .limit(quante)
    ).all()


def aggiornata_a(ultima, attesa):
    """True se l'ultima estrazione salvata è quella che il sito dovrebbe già mostrare."""
    return ultima is not None and (ultima.data, ultima.ora) >= attesa


@app.route("/million")
def pagina_million():
    estrazioni = ultime_estrazioni(10)
    attesa = million_day.ultima_estrazione_attesa(million_day.adesso_in_italia())
    return render_template(
        "million.html",
        estrazioni=estrazioni,
        aggiornato=aggiornata_a(estrazioni[0] if estrazioni else None, attesa),
        # Esito del clic su "Aggiorna": arriva nell'URL dopo il redirect
        nuove=request.args.get("nuove", type=int),
        errore="errore" in request.args,
    )


@app.post("/million/aggiorna")
def aggiorna_million():
    ultime = ultime_estrazioni(1)
    ultima = ultime[0] if ultime else None
    attesa = million_day.ultima_estrazione_attesa(million_day.adesso_in_italia())
    if aggiornata_a(ultima, attesa):
        # Non può esserci niente di nuovo: inutile interrogare il sito
        return redirect(url_for("pagina_million", nuove=0), code=303)

    # Di solito basta l'anno in corso; a Capodanno serve anche quello prima
    data_attesa = attesa[0]
    primo_anno = ultima.data.year if ultima else data_attesa.year
    try:
        lette = [
            estrazione
            for anno in range(primo_anno, data_attesa.year + 1)
            for estrazione in million_day.scarica_anno(anno)
        ]
    except (requests.RequestException, ValueError):
        app.logger.exception("Aggiornamento MillionDay non riuscito")
        return redirect(url_for("pagina_million", errore=1), code=303)

    # La pagina contiene tutto l'anno: salviamo solo le estrazioni che mancano
    gia_salvate = {
        (riga.data, riga.ora)
        for riga in db.session.execute(
            db.select(Estrazione.data, Estrazione.ora).where(
                Estrazione.data >= date(primo_anno, 1, 1)
            )
        )
    }
    nuove = [
        Estrazione(data=e.data, ora=e.ora, concorso=e.concorso, numeri=e.numeri)
        for e in lette
        if (e.data, e.ora) not in gia_salvate
    ]
    db.session.add_all(nuove)
    try:
        db.session.commit()
    except IntegrityError:
        # Due clic quasi insieme: l'altro le ha già salvate
        db.session.rollback()
        nuove = []
    return redirect(url_for("pagina_million", nuove=len(nuove)), code=303)
