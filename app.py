import os

from flask import Flask, render_template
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
