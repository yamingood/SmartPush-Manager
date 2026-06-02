import streamlit as st
import pandas as pd
import re
import os
import shutil
import sys

# ---- LAUNCHER ----
def run():
    import subprocess
    import threading
    import webbrowser
    import time

    if getattr(sys, "frozen", False):
        script_path = os.path.join(sys._MEIPASS, "app_fusion.py")
    else:
        script_path = os.path.abspath("app_fusion.py")
    
    port = 8501

    cmd = [sys.executable, "-m", "streamlit", "run", script_path, "--server.port", str(port), "--server.headless", "true", "--browser.gatherUsageStats", "false"]

    proc = subprocess.Popen()

    def open_browser():
        time.sleep(2)
        webbrowser.open(f"http://localhost:{port}")
    threading.Thread(target=open_browser, daemon=True).start()

    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
if __name__ == "__main__" and not getattr(sys, "frozen", False):
    run()
    sys.exit()
# --- CONFIGURATION ---
st.set_page_config(page_title="Smartpush Manager V7", layout="wide")
DATA_DIR = "data_cache" 
os.makedirs(DATA_DIR, exist_ok=True)

st.title("💾 Smartpush Manager - V7")
st.markdown("""
**Sécurités actives :**
- Suppression des agents partis.
- Vérification RH pour les nouveaux entrants.
- **Suppression des doublons de numéros de téléphone.**
""")

# --- FONCTIONS UTILITAIRES ---

def clean_only_digits(val):
    """Ne garde que les chiffres."""
    if pd.isna(val): return ""
    return re.sub(r'\D', '', str(val))

def save_and_load(uploaded_file, filename, label):
    file_path = os.path.join(DATA_DIR, filename)
    if uploaded_file is not None:
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        st.success(f"✅ {label} mis à jour !")
        return load_df(file_path, uploaded_file.name)
    elif os.path.exists(file_path):
        st.info(f"📂 {label} chargé (mémoire).")
        return load_df(file_path, filename)
    else:
        return None

def load_df(path, original_name):
    """Charge le dataframe en testant tous les formats possibles."""
    # Détection de la ligne d'en-tête
    header_row = 2 if "agents" in path else 0
    
    # 1. Tentative EXCEL STANDARD (openpyxl)
    try:
        return pd.read_excel(path, header=header_row, dtype=str, engine='openpyxl')
    except Exception:
        pass # On continue si ça échoue

    # 2. Tentative VIEUX EXCEL (xlrd)
    try:
        return pd.read_excel(path, header=header_row, dtype=str, engine='xlrd')
    except Exception:
        pass

    # 3. Tentative CSV / TEXTE (Le cas le plus probable pour votre erreur)
    # Souvent les exports sont des CSV déguisés en XLSX
    try:
        # On essaie avec point-virgule
        return pd.read_csv(path, sep=';', encoding='latin1', header=header_row, dtype=str)
    except Exception:
        try:
            # On essaie avec virgule
            return pd.read_csv(path, sep=',', encoding='latin1', header=header_row, dtype=str)
        except Exception:
            try:
                 # On essaie avec Tabulation
                return pd.read_csv(path, sep='\t', encoding='latin1', header=header_row, dtype=str)
            except Exception:
                pass

    # 4. Tentative HTML (Parfois les exports sont du HTML renommé en .xls)
    try:
        dfs = pd.read_html(path, header=header_row, encoding='latin1')
        if len(dfs) > 0:
            # On convertit tout en string pour éviter les erreurs
            return dfs[0].astype(str)
    except Exception:
        pass

    # Si tout échoue
    st.error(f"❌ Impossible de lire le fichier {original_name}. Le format n'est pas reconnu.")
    return None

def get_safe_index(columns, position_type, specific_index=0):
    total_cols = len(columns)
    if total_cols == 0: return 0
    idx = 0
    if position_type == 'fixed': idx = specific_index
    elif position_type == 'last': idx = total_cols - 1
    elif position_type == 'penultimate': idx = total_cols - 2
    if 0 <= idx < total_cols: return idx
    return 0

# --- 1. GESTION DES FICHIERS ---
st.header("1. Sources de données")
c1, c2, c3 = st.columns(3)

with c1:
    st.subheader("Base RH (Agents)")
    up_agents = st.file_uploader("Fichier RH (En-têtes ligne 3)", type=['xlsx', 'csv'])
    df_agents = save_and_load(up_agents, "agents_data.xlsx", "Agents")

with c2:
    st.subheader("Smartpush Actuel")
    up_smart = st.file_uploader("Fichier Smartpush", type=['xlsx', 'csv'])
    df_smartpush = save_and_load(up_smart, "smartpush_data.xlsx", "Smartpush")

with c3:
    st.subheader("Forms (Optionnel)")
    up_forms = st.file_uploader("Fichier Forms", type=['xlsx', 'csv'])
    df_forms = save_and_load(up_forms, "forms_data.xlsx", "Forms")

# --- 2. CONFIGURATION ---
if df_agents is not None and df_smartpush is not None:
    
    st.divider()
    
    # On utilise st.expander pour créer le menu dépliant
    # expanded=False signifie qu'il est fermé par défaut
    with st.expander("⚙️ 2. Choix des colonnes (Configuration avancée)", expanded=False):
    
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**Config RH**")
            idx_mat = get_safe_index(df_agents.columns, 'fixed', 3)
            idx_nom = get_safe_index(df_agents.columns, 'fixed', 1)
            idx_pren = get_safe_index(df_agents.columns, 'fixed', 2)

            col_ag_mat = st.selectbox("Col. Matricule", df_agents.columns, index=idx_mat, key="a1")
            col_ag_nom = st.selectbox("Col. Nom", df_agents.columns, index=idx_nom, key="a2")
            col_ag_prenom = st.selectbox("Col. Prénom", df_agents.columns, index=idx_pren, key="a3")
            
        with col2:
            st.markdown("**Config Smartpush**")
            idx_sp_tel = get_safe_index(df_smartpush.columns, 'fixed', 1)
            col_sp_mat = st.selectbox("Col. Matricule", df_smartpush.columns, index=0, key="s1")
            col_sp_tel = st.selectbox("Col. Téléphone", df_smartpush.columns, index=idx_sp_tel, key="s2")
            
        with col3:
            st.markdown("**Config Forms**")
            if df_forms is not None:
                idx_fo_mat = get_safe_index(df_forms.columns, 'penultimate')
                idx_fo_tel = get_safe_index(df_forms.columns, 'last')
                col_fo_mat = st.selectbox("Col. Matricule", df_forms.columns, index=idx_fo_mat, key="f1")
                col_fo_tel = st.selectbox("Col. Téléphone", df_forms.columns, index=idx_fo_tel, key="f2")
            else:
                st.info("Mode 'Nettoyage seul'.")

    # --- 3. TRAITEMENT ---
    st.divider()
    if st.button("🚀 Lancer le traitement", type="primary"):
        try:
            # A. PREPARATION REFERENCE RH
            df_agents['clean_mat'] = df_agents[col_ag_mat].apply(clean_only_digits)
            ref_rh = df_agents.drop_duplicates(subset=['clean_mat']).set_index('clean_mat')
            valid_matricules = set(ref_rh.index)

            # B. SMARTPUSH
            df_sp_clean = pd.DataFrame()
            df_sp_clean['contactRef'] = df_smartpush[col_sp_mat].apply(clean_only_digits)
            df_sp_clean['sms1'] = df_smartpush[col_sp_tel].astype(str)
            
            len_before = len(df_sp_clean)
            df_sp_clean = df_sp_clean[df_sp_clean['contactRef'].isin(valid_matricules)]
            deleted_count = len_before - len(df_sp_clean)
            
            # C. FORMS
            added_count = 0
            rejected_forms = 0
            
            if df_forms is not None:
                df_fo_clean = pd.DataFrame()
                df_fo_clean['contactRef'] = df_forms[col_fo_mat].apply(clean_only_digits)
                df_fo_clean['sms1'] = df_forms[col_fo_tel].astype(str)
                
                len_fo_before = len(df_fo_clean)
                df_fo_valid = df_fo_clean[df_fo_clean['contactRef'].isin(valid_matricules)]
                rejected_forms = len_fo_before - len(df_fo_valid)
                
                existing_ids = set(df_sp_clean['contactRef'])
                df_to_add = df_fo_valid[~df_fo_valid['contactRef'].isin(existing_ids)]
                
                df_final = pd.concat([df_sp_clean, df_to_add], ignore_index=True)
                added_count = len(df_to_add)
            else:
                df_final = df_sp_clean.copy()

            # Suppression des doublons de numéros
            len_final_before = len(df_final)
            df_final = df_final.drop_duplicates(subset=['sms1'], keep='first')
            duplicates_removed = len_final_before - len(df_final)

            # D. ENRICHISSEMENT (Affichage)
            df_display = df_final.merge(ref_rh[[col_ag_nom, col_ag_prenom]], left_on='contactRef', right_index=True, how='left')
            df_display = df_display.rename(columns={col_ag_nom: 'Nom', col_ag_prenom: 'Prénom'})
            
            cols_order = ['contactRef', 'Nom', 'Prénom', 'sms1']
            final_cols = [c for c in cols_order if c in df_display.columns]
            df_display = df_display[final_cols]

            st.session_state['df_display'] = df_display
            st.session_state['df_export'] = df_final[['contactRef', 'sms1']]
            st.session_state['metrics'] = (deleted_count, added_count, rejected_forms, duplicates_removed)
            
            # Sauvegarde dernier résultat
            export_path = os.path.join(DATA_DIR, "dernier_resultat.csv")
            st.session_state['df_export'].to_csv(export_path, index=False, sep=';', encoding='utf-8-sig')

        except Exception as e:
            st.error(f"Erreur : {e}")

# --- 4. RESULTATS ---
if 'df_display' in st.session_state:
    deleted, added, rejected, dups = st.session_state['metrics']
    
    st.success("Traitement terminé.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Supprimés (RH)", deleted, delta_color="inverse")
    c2.metric("Ajoutés (Forms)", added)
    c3.metric("Doublons SMS supprimés", dups, delta_color="inverse")
    if df_forms is not None:
        c4.metric("Rejetés (Inconnus)", rejected, delta_color="inverse")

    st.subheader("👁️ Contrôle (avec Noms)")
    edited_display = st.data_editor(
        st.session_state['df_display'],
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        key="editor"
    )

    csv_final = edited_display[['contactRef', 'sms1']].to_csv(index=False, sep=';', encoding='utf-8-sig')
    
# --- STYLE CSS POUR BOUTON VERT ---
    st.markdown("""
    <style>
    /* Force la couleur verte sur les boutons de téléchargement */
    div.stDownloadButton > button:first-child {
        background-color: #28a745 !important; /* Vert */
        color: white !important;
        border: none;
        font-weight: bold;
    }
    div.stDownloadButton > button:first-child:hover {
        background-color: #218838 !important; /* Vert plus foncé au survol */
        color: white !important;
    }
    </style>
    """, unsafe_allow_html=True)

    col_gauche, col_centre, col_droite = st.columns([2, 1, 2])

    today = pd.Timestamp.now().strftime("%Y-%m-%d")
    default_filename = f"smartpush_clean_{today}.csv"
    
    with col_centre:
        st.download_button(
            label="📥 Télécharger CSV final",
            data=csv_final,
            file_name=default_filename,
            mime="text/csv",
            use_container_width=True # Le bouton prend toute la largeur de la colonne centrale
        )