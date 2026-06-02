import streamlit as st
import pandas as pd
import re
import io

# --- CONFIGURATION ---
st.set_page_config(page_title="Smartpush Manager V7", layout="wide")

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
    if pd.isna(val):
        return ""
    return re.sub(r'\D', '', str(val))


def load_df(file_buffer, filename, header_row=0):
    """Charge le dataframe depuis un buffer mémoire (UploadedFile)."""
    # Réinitialise le curseur
    file_buffer.seek(0)
    raw = file_buffer.read()

    # 1. Excel openpyxl
    try:
        return pd.read_excel(io.BytesIO(raw), header=header_row, dtype=str, engine='openpyxl')
    except Exception:
        pass

    # 2. Vieux Excel xlrd
    try:
        return pd.read_excel(io.BytesIO(raw), header=header_row, dtype=str, engine='xlrd')
    except Exception:
        pass

    # 3. CSV point-virgule
    try:
        return pd.read_csv(io.BytesIO(raw), sep=';', encoding='latin1', header=header_row, dtype=str)
    except Exception:
        pass

    # 4. CSV virgule
    try:
        return pd.read_csv(io.BytesIO(raw), sep=',', encoding='latin1', header=header_row, dtype=str)
    except Exception:
        pass

    # 5. CSV tabulation
    try:
        return pd.read_csv(io.BytesIO(raw), sep='\t', encoding='latin1', header=header_row, dtype=str)
    except Exception:
        pass

    # 6. HTML déguisé en xls
    try:
        dfs = pd.read_html(io.BytesIO(raw), header=header_row, encoding='latin1')
        if dfs:
            return dfs[0].astype(str)
    except Exception:
        pass

    st.error(f"❌ Impossible de lire le fichier **{filename}**. Format non reconnu.")
    return None


def get_safe_index(columns, position_type, specific_index=0):
    total_cols = len(columns)
    if total_cols == 0:
        return 0
    if position_type == 'fixed':
        idx = specific_index
    elif position_type == 'last':
        idx = total_cols - 1
    elif position_type == 'penultimate':
        idx = max(total_cols - 2, 0)
    else:
        idx = 0
    return idx if 0 <= idx < total_cols else 0


# --- 1. CHARGEMENT DES FICHIERS ---
st.header("1. Sources de données")
c1, c2, c3 = st.columns(3)

with c1:
    st.subheader("Base RH (Agents)")
    up_agents = st.file_uploader("Fichier RH (En-têtes ligne 3)", type=['xlsx', 'xls', 'csv'], key="up_agents")

with c2:
    st.subheader("Smartpush Actuel")
    up_smart = st.file_uploader("Fichier Smartpush", type=['xlsx', 'xls', 'csv'], key="up_smart")

with c3:
    st.subheader("Forms (Optionnel)")
    up_forms = st.file_uploader("Fichier Forms", type=['xlsx', 'xls', 'csv'], key="up_forms")

# Chargement en mémoire
df_agents = load_df(up_agents, up_agents.name, header_row=2) if up_agents else None
df_smartpush = load_df(up_smart, up_smart.name, header_row=0) if up_smart else None
df_forms = load_df(up_forms, up_forms.name, header_row=0) if up_forms else None

# --- 2. CONFIGURATION ---
if df_agents is not None and df_smartpush is not None:

    st.divider()

    with st.expander("⚙️ 2. Choix des colonnes (Configuration avancée)", expanded=False):
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("**Config RH**")
            col_ag_mat = st.selectbox("Col. Matricule", df_agents.columns,
                                       index=get_safe_index(df_agents.columns, 'fixed', 3), key="a1")
            col_ag_nom = st.selectbox("Col. Nom", df_agents.columns,
                                       index=get_safe_index(df_agents.columns, 'fixed', 1), key="a2")
            col_ag_prenom = st.selectbox("Col. Prénom", df_agents.columns,
                                          index=get_safe_index(df_agents.columns, 'fixed', 2), key="a3")

        with col2:
            st.markdown("**Config Smartpush**")
            col_sp_mat = st.selectbox("Col. Matricule", df_smartpush.columns, index=0, key="s1")
            col_sp_tel = st.selectbox("Col. Téléphone", df_smartpush.columns,
                                       index=get_safe_index(df_smartpush.columns, 'fixed', 1), key="s2")

        with col3:
            st.markdown("**Config Forms**")
            if df_forms is not None:
                col_fo_mat = st.selectbox("Col. Matricule", df_forms.columns,
                                           index=get_safe_index(df_forms.columns, 'penultimate'), key="f1")
                col_fo_tel = st.selectbox("Col. Téléphone", df_forms.columns,
                                           index=get_safe_index(df_forms.columns, 'last'), key="f2")
            else:
                st.info("Mode 'Nettoyage seul' (pas de fichier Forms).")
                col_fo_mat = col_fo_tel = None

    # --- 3. TRAITEMENT ---
    st.divider()
    if st.button("🚀 Lancer le traitement", type="primary"):
        try:
            # A. RÉFÉRENCE RH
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

            if df_forms is not None and col_fo_mat and col_fo_tel:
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

            # D. SUPPRESSION DOUBLONS SMS
            len_final_before = len(df_final)
            df_final = df_final.drop_duplicates(subset=['sms1'], keep='first')
            duplicates_removed = len_final_before - len(df_final)

            # E. ENRICHISSEMENT AFFICHAGE
            df_display = df_final.merge(
                ref_rh[[col_ag_nom, col_ag_prenom]],
                left_on='contactRef',
                right_index=True,
                how='left'
            )
            df_display = df_display.rename(columns={col_ag_nom: 'Nom', col_ag_prenom: 'Prénom'})
            cols_order = ['contactRef', 'Nom', 'Prénom', 'sms1']
            df_display = df_display[[c for c in cols_order if c in df_display.columns]]

            st.session_state['df_display'] = df_display
            st.session_state['df_export'] = df_final[['contactRef', 'sms1']]
            st.session_state['metrics'] = (deleted_count, added_count, rejected_forms, duplicates_removed)
            st.session_state['has_forms'] = df_forms is not None

        except Exception as e:
            st.error(f"❌ Erreur lors du traitement : {e}")

# --- 4. RÉSULTATS ---
if 'df_display' in st.session_state:
    deleted, added, rejected, dups = st.session_state['metrics']

    st.success("✅ Traitement terminé.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Supprimés (RH)", deleted, delta_color="inverse")
    c2.metric("Ajoutés (Forms)", added)
    c3.metric("Doublons SMS supprimés", dups, delta_color="inverse")
    if st.session_state.get('has_forms'):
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

    st.markdown("""
    <style>
    div.stDownloadButton > button:first-child {
        background-color: #28a745 !important;
        color: white !important;
        border: none;
        font-weight: bold;
    }
    div.stDownloadButton > button:first-child:hover {
        background-color: #218838 !important;
        color: white !important;
    }
    </style>
    """, unsafe_allow_html=True)

    today = pd.Timestamp.now().strftime("%Y-%m-%d")
    _, col_centre, _ = st.columns([2, 1, 2])
    with col_centre:
        st.download_button(
            label="📥 Télécharger CSV final",
            data=csv_final,
            file_name=f"smartpush_clean_{today}.csv",
            mime="text/csv",
            use_container_width=True
        )