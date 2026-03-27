import streamlit as st
import pandas as pd
import os
from datetime import datetime, timedelta

st.set_page_config(page_title="Gestore Fitti Totale", layout="wide")
# Forza la chiusura della sidebar su mobile per lasciare spazio al calendario
st.markdown("""
    <style>
        [data-testid="stSidebar"][aria-expanded="false"] {
            margin-left: -250px;
        }
    </style>
    """, unsafe_allow_html=True)

DB_FILE = "database_prenotazioni.csv"
SETTINGS_FILE = "settings.txt"

# --- FUNZIONI DI SISTEMA ---
def carica_appartamenti():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r") as f:
            return [a.strip() for a in f.read().split(",") if a.strip()]
    return ["Appartamento A"]

def salva_appartamenti(lista):
    with open(SETTINGS_FILE, "w") as f:
        f.write(",".join(lista))

def carica_dati():
    if os.path.exists(DB_FILE):
        df = pd.read_csv(DB_FILE)
        # Assicuriamoci che le colonne temporali esistano
        df['dt_in'] = pd.to_datetime(df['Check-in'], format='%d/%m/%Y %H:%M', errors='coerce')
        df['dt_out'] = pd.to_datetime(df['Check-out'], format='%d/%m/%Y %H:%M', errors='coerce')
        return df.sort_values(by='dt_in').reset_index(drop=True)
    return pd.DataFrame(columns=["Appartamento", "Ospite", "Check-in", "Check-out", "Orario Pulizie"])

def salva_dati(df):
    # Salviamo solo le colonne pulite
    cols_to_save = ["Appartamento", "Ospite", "Check-in", "Check-out", "Orario Pulizie"]
    df[cols_to_save].to_csv(DB_FILE, index=False)

def genera_calendario_completo(df_prenotazioni, lista_apt):
    oggi = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    fine_stagione = datetime(2026, 9, 30)
    rows = []
    for apt in lista_apt:
        corrente = oggi
        p_apt = df_prenotazioni[df_prenotazioni['Appartamento'] == apt].sort_values(by='dt_in')
        for _, row in p_apt.iterrows():
            if row['dt_in'] > corrente + timedelta(minutes=30):
                rows.append({"STATO": "🟢 LIBERO", "Appartamento": apt, "Ospite": "-", "Dal": corrente.strftime('%d/%m/%Y'), "Al": row['dt_in'].strftime('%d/%m/%Y'), "Info": "Disponibile"})
            rows.append({"STATO": "🔴 OCCUPATO", "Appartamento": apt, "Ospite": row['Ospite'], "Dal": row['dt_in'].strftime('%d/%m/%Y %H:%M'), "Al": row['dt_out'].strftime('%d/%m/%Y %H:%M'), "Info": f"Pulizie: {row['Orario Pulizie']}"})
            corrente = row['dt_out']
        if corrente < fine_stagione:
            rows.append({"STATO": "🟢 LIBERO", "Appartamento": apt, "Ospite": "-", "Dal": corrente.strftime('%d/%m/%Y'), "Al": fine_stagione.strftime('%d/%m/%Y'), "Info": "Disponibile"})
    return pd.DataFrame(rows)

# --- INIZIALIZZAZIONE ---
lista_apt = carica_appartamenti()
# Carichiamo sempre i dati freschi dal file all'inizio del giro
st.session_state.df_p = carica_dati()

if 'edit_idx' not in st.session_state: st.session_state.edit_idx = None

# --- SIDEBAR ---
st.sidebar.header("⚙️ Configurazione")
nomi_in = st.sidebar.text_input("Appartamenti", value=",".join(lista_apt))
if st.sidebar.button("Salva Nomi"):
    salva_appartamenti([a.strip() for a in nomi_in.split(",") if a.strip()])
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.header("📝 Gestione Prenotazione")

# Valori di default
val_apt, val_ospite, val_pulizie = lista_apt[0], "", "10:30 - 14:30"
val_in, val_out = datetime.now(), datetime.now() + timedelta(days=7)

# Se siamo in modalità modifica, carichiamo i dati della riga selezionata
if st.session_state.edit_idx is not None:
    try:
        r = st.session_state.df_p.iloc[st.session_state.edit_idx]
        val_apt, val_ospite, val_pulizie = r['Appartamento'], r['Ospite'], r['Orario Pulizie']
        val_in, val_out = r['dt_in'], r['dt_out']
        st.sidebar.warning(f"Modifica: {val_ospite}")
    except:
        st.session_state.edit_idx = None

apt_s = st.sidebar.selectbox("Appartamento", lista_apt, index=lista_apt.index(val_apt) if val_apt in lista_apt else 0)
ospite_s = st.sidebar.text_input("Nome Ospite", value=val_ospite)
d_in = st.sidebar.date_input("Inizio", value=val_in, format="DD/MM/YYYY")
t_in = st.sidebar.time_input("Ora In", value=val_in.time())
d_out = st.sidebar.date_input("Fine", value=val_out, format="DD/MM/YYYY")
t_out = st.sidebar.time_input("Ora Out", value=val_out.time())
pulizie_s = st.sidebar.text_input("Orario Pulizie", value=val_pulizie)

col_b1, col_b2 = st.sidebar.columns(2)

if col_b1.button("✅ SALVA"):
    nuova_riga = {
        "Appartamento": apt_s, "Ospite": ospite_s,
        "Check-in": f"{d_in.strftime('%d/%m/%Y')} {t_in.strftime('%H:%M')}",
        "Check-out": f"{d_out.strftime('%d/%m/%Y')} {t_out.strftime('%H:%M')}",
        "Orario Pulizie": pulizie_s
    }
    # Se stavo modificando, tolgo la vecchia riga prima di aggiungere la nuova
    if st.session_state.edit_idx is not None:
        st.session_state.df_p = st.session_state.df_p.drop(st.session_state.edit_idx)
    
    st.session_state.df_p = pd.concat([st.session_state.df_p, pd.DataFrame([nuova_riga])], ignore_index=True)
    salva_dati(st.session_state.df_p)
    st.session_state.edit_idx = None
    st.rerun()

if col_b2.button("Annulla"):
    st.session_state.edit_idx = None
    st.rerun()

# --- MAIN PAGE ---
st.title("📅 Quadro Disponibilità Estiva 2026")
df_completo = genera_calendario_completo(st.session_state.df_p, lista_apt)

tabs = st.tabs(lista_apt)
for i, apt in enumerate(lista_apt):
    with tabs[i]:
        df_display = df_completo[df_completo['Appartamento'] == apt]
        st.table(df_display[["STATO", "Ospite", "Dal", "Al", "Info"]])

# --- SEZIONE AZIONI (ELIMINA/MODIFICA) ---
st.markdown("---")
if not st.session_state.df_p.empty:
    st.subheader("🛠️ Azioni su prenotazioni esistenti")
    
    # Creiamo una lista di opzioni con un indice reale
    opzioni = {f"{idx}: {r['Appartamento']} - {r['Ospite']} ({r['Check-in']})": idx 
               for idx, r in st.session_state.df_p.iterrows()}
    
    scelta_label = st.selectbox("Seleziona una prenotazione dal registro:", list(opzioni.keys()))
    id_reale = opzioni[scelta_label]

    c_act1, c_act2 = st.columns(2)
    
    if c_act1.button("✏️ MODIFICA SELEZIONATA"):
        st.session_state.edit_idx = id_reale
        st.rerun()
        
    if c_act2.button("🗑️ ELIMINA DEFINITIVAMENTE", type="primary"):
        # Eliminiamo direttamente dal dataframe caricato
        nuovo_df = st.session_state.df_p.drop(id_reale).reset_index(drop=True)
        salva_dati(nuovo_df)
        st.success("Prenotazione eliminata con successo!")
        st.rerun()