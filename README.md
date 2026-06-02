# Smartpush Manager V7 — Streamlit Cloud

## Déploiement sur Streamlit Community Cloud

1. **Pusher ce dossier** sur un dépôt GitHub (public ou privé).
2. Aller sur [share.streamlit.io](https://share.streamlit.io) et connecter le repo.
3. Sélectionner `app.py` comme fichier principal.
4. Cliquer **Deploy** — Streamlit installe automatiquement `requirements.txt`.

## Structure du projet

```
smartpush_streamlit/
├── app.py            ← Application principale
├── requirements.txt  ← Dépendances Python
└── README.md
```

## Différences avec la version PyInstaller

| Élément | Version desktop | Version Streamlit Cloud |
|---|---|---|
| Launcher `run()` | ✅ Nécessaire | ❌ Supprimé |
| Cache fichiers sur disque | `data_cache/` | `st.session_state` (mémoire) |
| `subprocess.Popen()` | Utilisé | ❌ Supprimé |
| `requirements.txt` | Non requis | ✅ Obligatoire |

## Notes

- Les fichiers uploadés ne persistent **pas** entre sessions (comportement normal sur cloud).
- Le data editor reste modifiable avant l'export CSV.
- Compatible formats : `.xlsx`, `.xls`, `.csv` (séparateurs `;` `,` `\t`).
