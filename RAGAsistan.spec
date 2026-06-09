# ============================================================
# RAGAsistan.spec  -  PyInstaller Packaging Config
# Run: pyinstaller RAGAsistan.spec --clean --noconfirm
# Out: dist\RAGAsistan\RAGAsistan.exe
# ============================================================

from PyInstaller.utils.hooks import collect_all, collect_submodules
from pathlib import Path
ROOT = Path(SPECPATH)

block_cipher = None

# -- Dynamic package collection --------------------------------
# collect_all() gathers ALL submodules + data files + binaries.
# This prevents "ModuleNotFoundError" for dynamically imported packages.

datas_c,  bins_c,  hidden_c  = collect_all('chromadb')
datas_st, bins_st, hidden_st = collect_all('sentence_transformers')
datas_lc, bins_lc, hidden_lc = collect_all('langchain_community')
datas_lo, bins_lo, hidden_lo = collect_all('langchain_ollama')
datas_sk, bins_sk, hidden_sk = collect_all('sklearn')
datas_pil, bins_pil, hidden_pil = collect_all('PIL')
datas_tf, bins_tf, hidden_tf   = collect_all('transformers')
datas_hf, bins_hf, hidden_hf   = collect_all('huggingface_hub')

# -- jsonschema / chromadb schema-validation chain -------------
# chromadb -> jsonschema -> rfc3987_syntax needs a .lark GRAMMAR
# DATA FILE (syntax_rfc3987.lark) that PyInstaller does NOT collect
# automatically. Without it the .exe crashes on startup with:
#   FileNotFoundError: ...\rfc3987_syntax\syntax_rfc3987.lark
# rpds is a COMPILED extension (rpds.HashTrieMap) that jsonschema/
# referencing rely on. We collect each one defensively so the build
# still works even if a package is renamed or absent in some envs.

def safe_collect_all(name):
    """collect_all that returns empty lists instead of raising if the
    package is not installed in the current environment."""
    try:
        return collect_all(name)
    except Exception as exc:  # noqa: BLE001
        print("UYARI: '%s' toplanamadi (%s) - atlaniyor." % (name, exc))
        return [], [], []

datas_extra, bins_extra, hidden_extra = [], [], []
for _pkg in (
    'rfc3987',             # <- PRIMARY FIX: pure-python, jsonschema prefers it
    'jsonschema',
    'jsonschema_specifications',
    'referencing',
    'rfc3987_syntax',      # bundled as backup; rag/_compat.py neutralises it
    'lark',                # rfc3987_syntax parses the .lark grammar with lark
    'rpds',                # compiled rpds.HashTrieMap used by jsonschema
):
    _d, _b, _h = safe_collect_all(_pkg)
    datas_extra  += _d
    bins_extra   += _b
    hidden_extra += _h

# local rag package
hidden_rag = collect_submodules('rag')

a = Analysis(
    ['app.py'],
    pathex=[str(ROOT)],

    binaries=(
        bins_c + bins_st + bins_lc + bins_lo
        + bins_sk + bins_pil + bins_tf + bins_hf
        + bins_extra
    ),

    datas=(
        [('rag', 'rag')]
        + datas_c + datas_st + datas_lc + datas_lo
        + datas_sk + datas_pil + datas_tf + datas_hf
        + datas_extra
    ),

    hiddenimports=(
        hidden_c + hidden_st + hidden_lc + hidden_lo
        + hidden_sk + hidden_pil + hidden_tf + hidden_hf
        + hidden_extra
        + hidden_rag
        + [
            # chromadb schema-validation chain
            'rfc3987',
            'jsonschema', 'jsonschema_specifications', 'referencing',
            'rfc3987_syntax', 'lark', 'rpds', 'rpds.rpds',
            # local rag
            'rag', 'rag._compat', 'rag.pipeline', 'rag.loader',
            # LangChain
            'langchain_core',
            'langchain_core.prompts',
            'langchain_core.prompts.prompt',
            'langchain_core.output_parsers',
            'langchain_core.output_parsers.string',
            'langchain_core.runnables',
            'langchain_core.runnables.base',
            'langchain_core.documents',
            'langchain_core.documents.base',
            'langchain_text_splitters',
            'langchain_text_splitters.character',
            'langchain_community.embeddings',
            'langchain_community.embeddings.huggingface',
            'langchain_community.vectorstores',
            'langchain_community.vectorstores.chroma',
            'langchain_community.document_loaders',
            'langchain_community.document_loaders.pdf',
            'langchain_community.document_loaders.word_document',
            'langchain_community.document_loaders.text',
            'langchain_community.document_loaders.markdown',
            # document reading
            'pypdf', 'pypdf._reader', 'pypdf._writer', 'docx2txt',
            # PyQt6
            'PyQt6.QtWidgets', 'PyQt6.QtCore', 'PyQt6.QtGui',
            # sentence_transformers deps
            'huggingface_hub', 'huggingface_hub.file_download',
            'transformers', 'tokenizers',
            # sklearn/scipy deps
            'sklearn', 'sklearn.metrics', 'sklearn.metrics._ranking',
            'sklearn.utils', 'sklearn.utils.validation', 'sklearn.preprocessing',
            'scipy', 'scipy.sparse', 'scipy.stats',
            # PIL/Pillow (CLIPModel uses it)
            'PIL', 'PIL.Image', 'PIL.ImageOps', 'PIL.ImageFilter',
            # misc
            'tqdm', 'tqdm.auto', 'filelock', 'packaging', 'packaging.version',
            'importlib_metadata', 'joblib', 'threadpoolctl', 'numpy',
        ]
    ),

    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],

    # MINIMAL excludes -- ONLY Qt binding conflicts.
    # Do NOT exclude PIL, scipy, sklearn, pandas etc.
    # sentence_transformers and its dependencies need them.
    excludes=[
        'PySide6',
        'PySide2',
        'PyQt5',
        'tkinter',
        '_tkinter',
    ],

    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='RAGAsistan',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='RAGAsistan',
)
