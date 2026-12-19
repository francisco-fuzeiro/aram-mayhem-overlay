# PyInstaller spec for the Windows installer build (see packaging/README.md).
# Run from the repository root:  pyinstaller packaging/aram-oracle.spec
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent

datas = [
    (str(ROOT / "frontend"), "frontend"),
    (str(ROOT / "build_info.json"), "."),
]
for sub in sorted((ROOT / "data").iterdir()):
    if sub.is_dir() and sub.name not in {"cache", "screenshots"}:
        datas.append((str(sub), f"data/{sub.name}"))
for extra in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
    if (ROOT / extra).is_file():
        datas.append((str(ROOT / extra), "."))
# Non-Python files that live inside the backend package (JSON tables, etc.).
for path in (ROOT / "backend").rglob("*"):
    if path.is_file() and path.suffix in {".json", ".txt", ".csv"}:
        datas.append((str(path), str(path.parent.relative_to(ROOT))))

hiddenimports = collect_submodules("backend") + [
    "uvicorn.logging", "uvicorn.loops.auto", "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets.auto", "uvicorn.lifespan.on",
]

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "matplotlib", "pytest", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="ARAM Oracle",
    icon=str(ROOT / "frontend" / "brand" / "aram-oracle.ico"),
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="ARAM Oracle", upx=False)
