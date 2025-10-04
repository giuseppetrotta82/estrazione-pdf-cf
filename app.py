# app.py
import io
import os
import re
import zipfile
import tempfile
import pandas as pd
import fitz  # PyMuPDF
import streamlit as st

st.set_page_config(page_title="Estrazione PDF per Codice Fiscale", page_icon="🟢", layout="wide")

st.title("🟢 Estrazione PDF per Codice Fiscale – versione web")
st.write("Carica un **Excel** con i Codici Fiscali e un **PDF** multi-pagina. L'app estrarrà un PDF per ogni CF trovato.")

with st.sidebar:
    st.header("Impostazioni")
    normalize_cf = st.checkbox("Normalizza CF (maiuscole, spazi rimossi)", value=True)
    case_sensitive = st.checkbox("Ricerca **case-sensitive**", value=False)
    save_missing_log = st.checkbox("Crea log dei CF non trovati", value=True)

col1, col2 = st.columns(2)
with col1:
    excel_file = st.file_uploader("Carica file Excel (.xlsx, .xls)", type=["xlsx", "xls"])
with col2:
    pdf_file = st.file_uploader("Carica file PDF", type=["pdf"])

cf_column = None
df = None

def normalize_cf_series(series: pd.Series) -> pd.Series:
    s = series.astype(str)
    s = s.str.strip()
    s = s.str.replace(r"\s+", "", regex=True)
    s = s.str.upper()
    # opzionale: mantieni solo caratteri alfanumerici
    s = s.str.replace(r"[^A-Za-z0-9]", "", regex=True)
    return s

if excel_file is not None:
    try:
        df = pd.read_excel(excel_file)
    except Exception as e:
        st.error(f"Errore nel leggere l'Excel: {e}")
        df = None

if df is not None and len(df.columns) > 0:
    st.subheader("Anteprima Excel")
    st.dataframe(df.head(10), use_container_width=True)

    # prova a individuare automaticamente la colonna "Codice Fiscale"
    default_col = None
    for c in df.columns:
        if str(c).strip().lower() in {"codice fiscale", "cf", "codicefiscale"}:
            default_col = c
            break
    cf_column = st.selectbox("Seleziona la colonna con il Codice Fiscale", options=list(df.columns), index=(list(df.columns).index(default_col) if default_col in df.columns else 0))

    if st.button("📤 Estrai PDF per CF", type="primary", disabled=(pdf_file is None)):
        if pdf_file is None:
            st.warning("Carica prima il PDF.")
        else:
            try:
                # prepara elenco CF
                cf_series = df[cf_column].dropna()
                if normalize_cf:
                    cf_series = normalize_cf_series(cf_series)
                else:
                    cf_series = cf_series.astype(str)

                # filtra eventuali vuoti post-normalizzazione
                cf_list = [c for c in cf_series.tolist() if c]

                if not cf_list:
                    st.error("Nessun Codice Fiscale valido trovato nella colonna selezionata.")
                else:
                    # apri PDF una volta
                    pdf_bytes = pdf_file.read()
                    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
                    st.info(f"PDF caricato: {len(doc)} pagine")

                    # estrai tutti i testi delle pagine una volta sola (performance)
                    st.write("Estrazione testi delle pagine...")
                    page_texts = []
                    for p in range(len(doc)):
                        page = doc.load_page(p)
                        text = page.get_text()
                        page_texts.append(text)

                    # Ricerca CF -> lista pagine
                    st.write("Ricerca dei Codici Fiscali nel PDF...")
                    progress = st.progress(0, text="Ricerca in corso...")
                    missing = []
                    matched_count = 0

                    # Prepara zip in memoria
                    output_zip = io.BytesIO()
                    with zipfile.ZipFile(output_zip, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
                        for idx, cf in enumerate(cf_list):
                            pages_found = []
                            if not case_sensitive:
                                target = cf.lower()
                                for i, txt in enumerate(page_texts):
                                    if target in txt.lower():
                                        pages_found.append(i)
                            else:
                                for i, txt in enumerate(page_texts):
                                    if cf in txt:
                                        pages_found.append(i)

                            if pages_found:
                                # Crea un PDF per il CF
                                new_doc = fitz.open()
                                for pn in pages_found:
                                    new_doc.insert_pdf(doc, from_page=pn, to_page=pn)
                                # salva in bytes
                                buf = new_doc.tobytes()
                                new_doc.close()
                                # aggiungi allo zip come CF.pdf
                                filename = f"{cf}.pdf"
                                zf.writestr(filename, buf)
                                matched_count += 1
                            else:
                                missing.append(cf)

                            progress.progress((idx + 1) / len(cf_list), text=f"Ricerca: {idx+1}/{len(cf_list)}")

                        # log dei mancanti
                        if save_missing_log and missing:
                            zf.writestr("errori_log.txt", "\n".join(missing))

                    progress.empty()
                    doc.close()

                    st.success(f"Operazione completata: creati {matched_count} PDF. CF non trovati: {len(missing)}")
                    if missing:
                        with st.expander("Mostra l'elenco dei CF non trovati"):
                            st.write(missing)

                    output_zip.seek(0)
                    st.download_button(
                        label="⬇️ Scarica ZIP con i PDF estratti",
                        data=output_zip,
                        file_name="pdf_per_codice_fiscale.zip",
                        mime="application/zip"
                    )

            except Exception as e:
                st.error(f"Errore: {e}")
else:
    st.info("Carica l'Excel e il PDF per iniziare.")
