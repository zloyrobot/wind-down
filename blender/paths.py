"""Where things live. The scripts sit in blender/; everything they read and write is relative to the repo root.
Which watch: --watch chrono among a script's arguments (tools/blender.sh dirt.py --watch chrono) — the vintage chronograph (chrono.py), --watch compass — the antique
pocket compass (compass.py), --watch console — the retro handheld game console (console.py; not a watch, but it takes a watch's place), without it — the diver (watch.py).
The flag is taken out of sys.argv here, so the scripts' own argument parsers never see it."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, 'tex')                    # textures and dirt masks: textures.py, dirt.py (not in git)
OUT = os.path.join(ROOT, 'out')                    # renders: render.py (not in git)
ASSETS = os.path.join(ROOT, 'web', 'assets')       # what the page loads: models, baked light, dirt layers (in git)

WATCHES = ('diver', 'chrono', 'compass', 'console')
WATCH = 'diver'
if '--watch' in sys.argv:
    i = sys.argv.index('--watch'); WATCH = sys.argv[i + 1]; del sys.argv[i:i + 2]
    if WATCH not in WATCHES: raise SystemExit('!! --watch: one of ' + ', '.join(WATCHES))
SUB = '' if WATCH == 'diver' else WATCH
DIRT = os.path.join(TEX, SUB)                      # the watch's dirt masks: tex/ for the diver, tex/chrono/ for the chronograph, tex/compass/ …
WATCH_ASSETS = os.path.join(ASSETS, SUB)           # its model and dirt layers on the page: web/assets/, web/assets/chrono/, web/assets/compass/


def model():
    """The module that builds the chosen watch: its build() → (materials, {name: object})."""
    import importlib
    return importlib.import_module(dict(diver='watch').get(WATCH, WATCH))
