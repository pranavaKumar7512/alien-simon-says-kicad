"""Create ../wokwi: a ready-to-run Wokwi project for VS Code.

It holds a copy of the game sketch from ../alien-simon-says, the simulator
chips, the circuit generated from the stripboard build tables, and a compiled
build. Re-run after changing the game or the wiring.

Run from anywhere:  python sim/make_wokwi_project.py
Needs arduino-cli with the game's libraries, and bash on PATH (Git Bash).
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GAME = ROOT.parent / "alien-simon-says"
OUT = ROOT / "wokwi"

subprocess.run([sys.executable, str(HERE / "gen_wokwi.py")], check=True)
OUT.mkdir(exist_ok=True)
for name in ("alien-simon-says", "chips", "build"):
    shutil.rmtree(OUT / name, ignore_errors=True)
shutil.copytree(GAME / "alien-simon-says", OUT / "alien-simon-says")
shutil.copytree(GAME / "chips", OUT / "chips")
(OUT / "scripts").mkdir(exist_ok=True)
shutil.copy2(GAME / "scripts" / "build-arduino.sh", OUT / "scripts" / "build-arduino.sh")
shutil.copy2(GAME / "wokwi.toml", OUT / "wokwi.toml")
shutil.copy2(HERE / "run" / "diagram.json", OUT / "diagram.json")

bash = shutil.which("bash")
assert bash, "bash not found: run this from Git Bash"
subprocess.run([bash, "scripts/build-arduino.sh"], cwd=OUT, check=True)

missing = [c for c in OUT.glob("chips/*.chip.c") if not c.with_suffix(".wasm").exists()]
if missing:
    print("Compile these chips first (wokwi-cli chip compile):", [m.name for m in missing])
print("ready:", OUT)
