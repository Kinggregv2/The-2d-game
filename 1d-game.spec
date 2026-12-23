# PyInstaller settings, used by build_linux.sh
a = Analysis(["main.py"], datas=[("sounds", "sounds")], excludes=["numpy", "tkinter"])
# These come from the computer that builds the game and would stop it from
# starting on older systems. Every desktop has its own copy.
SYSTEM = ("libstdc++.so", "libgcc_s.so", "libz.so")
a.binaries = [b for b in a.binaries if not b[0].startswith(SYSTEM)]
exe = EXE(PYZ(a.pure), a.scripts, a.binaries, a.datas, name="1d-game", console=False)
