# my_site

Sito Flask minimale con un contatore di visite salvato nel database.
In locale usa un file SQLite, su Railway usa PostgreSQL.

## In locale

Serve Python 3.13.12 (la versione è indicata in `.python-version`, letto da pyenv e da Railway).

```bash
pyenv install 3.13.12          # solo la prima volta
python -m venv .venv           # solo la prima volta
source .venv/bin/activate
pip install -r requirements.txt
flask --app app run --debug
```

Poi apri http://127.0.0.1:5000. Il database locale è in `instance/locale.db`.

## Su Railway

1. Carica il repository su GitHub.
2. Su Railway: **New Project → Deploy from GitHub repo** e scegli il repository.
3. Nello stesso progetto aggiungi un database: **+ New → Database → PostgreSQL**.
4. Nel servizio dell'app, in **Variables**, aggiungi `DATABASE_URL` con valore
   `${{Postgres.DATABASE_URL}}`.
5. In **Settings → Networking → Generate Domain** ottieni l'indirizzo pubblico.

Ogni push su `main` fa un nuovo deploy. I dati restano nel servizio PostgreSQL,
quindi il contatore non si azzera.

## File

- `app.py`: app Flask, collegamento al database, modello e pagine `/` e `/random`
- `templates/index.html`: la pagina Hello World, con il bottone "Random"
- `templates/random.html`: il generatore di sequenze casuali
- `requirements.txt`: le dipendenze
- `railway.toml`: il comando di avvio su Railway (`gunicorn app:app`)
- `.python-version`: la versione di Python
