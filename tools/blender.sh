#!/bin/zsh
# tools/blender.sh <script.py> [args] — run a script from blender/ in headless Blender, from the repo root; prints only the useful lines
#   tools/blender.sh render.py hero,room --size 1280x720      tools/blender.sh bake.py near,far,env,glb --spp 512
cd "$(dirname "$0")/.."
s=$1; shift
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P blender/$s -- "$@" 2>&1 | grep -E "Error|error|Traceback|File|RENDER|BUILD|!!|ATLAS"
