import os
import random

from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy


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
