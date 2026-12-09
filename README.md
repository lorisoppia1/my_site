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

## Estrazioni MillionDay

La pagina `/million` mostra le ultime 10 estrazioni salvate nel database.
Il bottone "Aggiorna" scarica l'archivio dell'anno da
`https://milliondaylotto.it/archivio/<anno>` e salva solo le estrazioni mancanti:
la prima volta tutte, poi quelle nuove (2 al giorno, alle 13:00 e alle 20:30).
Se l'ultima estrazione uscita è già salvata, il sito non viene nemmeno contattato.
Il sito ha 30 minuti dall'estrazione per pubblicare i numeri
(`MARGINE_PUBBLICAZIONE` in `million_day.py`).

## App sul telefono (PWA)

Il sito si può installare come app ("Mio Sito"): l'icona apre la home `/` a
schermo intero, senza la barra del browser. Serve l'indirizzo HTTPS di Railway.

- **Android (Chrome):** banner "Installa app", oppure menu ⋮ → *Installa app*.
- **iPhone (Safari):** tasto Condividi → *Aggiungi alla schermata Home*.

Non c'è niente in cache: senza connessione il browser mostra il normale errore di rete.
Le icone in `static/icons/` sono PNG già pronti.

## File

- `app.py`: app Flask, collegamento al database, modelli e pagine `/`, `/random`, `/million` e `/sw.js`
- `million_day.py`: scarica e legge l'archivio delle estrazioni da milliondaylotto.it
- `templates/index.html`: la pagina Hello World, con i bottoni "Random" e "Million"
- `templates/random.html`: il generatore di sequenze casuali
- `templates/million.html`: le ultime estrazioni MillionDay e il bottone "Aggiorna"
- `templates/_pwa.html`: i tag della PWA, inclusi nell'`<head>` di ogni pagina
- `static/manifest.webmanifest`: nome, icone e colori dell'app installata
- `static/sw.js`: il service worker, servito dalla radice come `/sw.js`
- `static/icons/`: le icone dell'app
- `requirements.txt`: le dipendenze
- `railway.toml`: il comando di avvio su Railway (`gunicorn app:app`)
- `.python-version`: la versione di Python
