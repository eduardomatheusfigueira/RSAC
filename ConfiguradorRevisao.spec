# -*- mode: python ; coding: utf-8 -*-
"""
ConfiguradorRevisao.spec — PyInstaller build specification for RSAC.

Produces a single-file Windows executable that bundles:
- The Tkinter GUI (config_app/main.py)
- All 5 harvesters (BDTD, SciELO, OpenAlex, PubMed, Scopus)
- The support library in src/ (theme, typography, AI response parser,
  local AI server manager, LRU cache — see src/__init__.py)
- Embedded fonts (assets/fonts/)
- All Python dependencies (pandas, requests, pypdf, bs4, openpyxl, etc.)
"""

import os

# Absolute path to the workspace root
WORKSPACE = os.path.abspath('.')

a = Analysis(
    ['config_app\\main.py'],
    pathex=[WORKSPACE],
    binaries=[],
    datas=[
        # Embed fonts and app assets
        (os.path.join('assets', 'fonts', '*.ttf'), os.path.join('assets', 'fonts')),
        (os.path.join('assets'), 'assets'),
        # Embed harvester default config JSONs (used as templates)
        (os.path.join('bdtd_harvester', 'bdtd_config.json'), 'bdtd_harvester'),
        (os.path.join('scielo_harvester', 'scielo_config.json'), 'scielo_harvester'),
        (os.path.join('openalex_harvester', 'openalex_config.json'), 'openalex_harvester'),
        (os.path.join('pubmed_harvester', 'pubmed_config.json'), 'pubmed_harvester'),
        (os.path.join('scopus_harvester', 'scopus_config.json'), 'scopus_harvester'),
    ],
    hiddenimports=[
        # ── Harvesters ──────────────────────────────────────────────
        'bdtd_harvester',
        'bdtd_harvester.bdtd_harvester',
        'scielo_harvester',
        'scielo_harvester.scielo_harvester',
        'openalex_harvester',
        'openalex_harvester.openalex_harvester',
        'pubmed_harvester',
        'pubmed_harvester.pubmed_harvester',
        'scopus_harvester',
        'scopus_harvester.scopus_harvester',
        # ── config_app internals ────────────────────────────────────
        'config_app',
        'config_app.main',
        'config_app.utils',
        'config_app.utils.path_resolver',
        'config_app.utils.platform_compat',
        'config_app.core',
        # Importado lazily (dentro de função) por dentro de cada um dos 5
        # harvesters — a análise estática do PyInstaller não enxerga esses
        # imports condicionais, por isso precisa estar aqui explicitamente.
        'config_app.core.config_schemas',
        'pydantic',
        # ── src/ support library (ver src/__init__.py) ───────────────
        'src',
        'src.infrastructure',
        'src.infrastructure.ai',
        'src.infrastructure.ai.response_parser',
        'src.infrastructure.ai.local_server_manager',
        'src.infrastructure.utils',
        'src.infrastructure.utils.lru_cache',
        'src.presentation',
        'src.presentation.theme',
        'src.presentation.typography',
        # ── Third-party dynamic imports ─────────────────────────────
        'windnd',
        'openpyxl',
        'bs4',
        'requests',
        'pypdf',
        'pandas',
        'pandas.io.formats.excel',
        # Fallback opcional do call_gemini_api (SDK google-genai); a via
        # primária é REST puro via requests, então a ausência do pacote
        # não impede o build — mas se estiver instalado, precisa ser
        # descoberto explicitamente pois é importado dentro de um try/except.
        'google.genai',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Remove heavy packages not needed at runtime
        'matplotlib',
        'scipy',
        'numpy.testing',
        'pytest',
        '_pytest',
        'IPython',
        'notebook',
        'docutils',
        'sphinx',
        'setuptools',
        'pip',
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='RSAC',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    icon=os.path.join('assets', 'app_icon.ico'),
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
