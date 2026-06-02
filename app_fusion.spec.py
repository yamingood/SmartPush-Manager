# app_fusion.spec
from PyInstaller.utils.hooks import copy_metadata, collect_data_files
import os

block_cipher = None

# Chemin du .spec = dossier du projet (dynamique)
HERE = os.path.dirname(os.path.abspath(SPECPATH))

datas = []
for pkg in ['streamlit', 'plotly', 'altair', 'pandas', 'pyarrow', 'packaging', 'requests']:
    try:
        datas += copy_metadata(pkg)
    except Exception:
        pass

for pkg in ['streamlit', 'plotly', 'altair']:
    try:
        datas += collect_data_files(pkg)
    except Exception:
        pass

# data_cache relatif au .spec
datas += [(os.path.join(SPECPATH, "data_cache"), "data_cache")]

a = Analysis(
    [os.path.join(SPECPATH, 'app_fusion.py')],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'plotly.validators',
        'streamlit.elements.plotly_chart',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='app_fusion',
    debug=False,
    strip=False,
    upx=True,
    runtime_tmpdir=None,
    console=False,
)