// Service worker della PWA. Non salva niente in cache: le pagine sono dinamiche
// (contatore, estrazioni) e devono arrivare sempre dal server.
// Esiste perché Chrome su Android mostra il banner "Installa app" solo se il
// service worker gestisce le richieste. Senza connessione fetch() fallisce e il
// browser mostra il suo normale errore di rete.
self.addEventListener("fetch", (event) => {
  if (event.request.mode === "navigate") {
    event.respondWith(fetch(event.request));
  }
});
