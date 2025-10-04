# Estrazione PDF per Codice Fiscale – versione web (Streamlit)

Questa app ti permette di caricare un **Excel** con i Codici Fiscali e un **PDF** multi-pagina: per ogni CF trovato nel testo delle pagine, crea un PDF dedicato e lo include in uno **ZIP** scaricabile.

## Come eseguire in locale
1. Crea un virtualenv (consigliato) e installa le dipendenze:
   ```bash
   pip install -r requirements.txt
   ```
2. Avvia l'app:
   ```bash
   streamlit run app.py --server.address 0.0.0.0 --server.port 8501
   ```
3. Apri il browser su `http://localhost:8501`.

## Deploy veloce online
- **Streamlit Community Cloud**: carica questi file su un repo GitHub, poi crea una nuova app su Streamlit Cloud puntando a `app.py`.
- **Hugging Face Spaces**: scegli template **Streamlit**, carica i file e imposta `app.py` come entrypoint.
- **Render/Railway**: crea un web service e usa il comando di start:
  ```
  streamlit run app.py --server.address 0.0.0.0 --server.port $PORT
  ```

## Note tecniche
- L'app normalizza opzionalmente i CF (maiuscolo, spazi rimossi) e offre la scelta della colonna CF.
- Estrae il testo di **tutte** le pagine del PDF una volta sola per performance.
- Restituisce uno **ZIP** con i PDF per CF e, se attivo, un file `errori_log.txt` con i CF non trovati.
- Dipendenze principali: `streamlit`, `pandas`, `pymupdf` (PyMuPDF), `openpyxl`.
