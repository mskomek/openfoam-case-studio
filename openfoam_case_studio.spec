# PyInstaller Windows one-directory build

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

a = Analysis(
    ["src/openfoam_case_studio/gui/app.py"],
    pathex=["src"],
    binaries=[],
    datas=collect_data_files("openfoam_case_studio", includes=["locales/*.json", "data/*.json", "templates/*"]),
    hiddenimports=["wx", "wx.stc", "wx.aui"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="OpenFOAMCaseStudio", console=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=True, name="OpenFOAMCaseStudio")
