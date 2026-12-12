# PyInstaller recipe for the Windows build. Used by build_windows.bat (do not run this on Linux/WSL
# if you want a Windows .exe: PyInstaller builds for the system it runs on).
# "onedir" mode: produces a folder containing RelicRunner.exe, which starts faster and is
# flagged by antivirus programs less often than a single-file .exe.

a = Analysis(
    ["main.py"],
    pathex=["."],
    datas=[("levels", "levels"), ("assets", "assets")],     # game data that must travel with the .exe
    hiddenimports=[],
    excludes=["tkinter", "numpy", "unittest", "pydoc"],      # numpy is only needed by tools/generate_audio.py
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="RelicRunner",
    console=False,          # no black console window. Change to True when debugging a crash.
)
coll = COLLECT(exe, a.binaries, a.datas, name="RelicRunner")
