# What goes into the packaged app. Run by build.py.
from pathlib import Path

ROOT = Path(SPECPATH).parent
# OpenCV's reader for video files and pywebview's part for Android: large, and not used here.
UNUSED = "opencv_videoio_ffmpeg", "pywebview-android.jar"

found = Analysis([str(ROOT / "main.py")], pathex=[str(ROOT)], datas=[(str(ROOT / "ui"), "ui")],
                 excludes=["tkinter", "unittest", "pydoc", "setuptools", "pip"])
wanted = [[file for file in files if not Path(file[0]).name.startswith(UNUSED)]
          for files in (found.binaries, found.datas)]
app = EXE(PYZ(found.pure), found.scripts, exclude_binaries=True, name="Paimon TV",
          icon=str(ROOT / "package" / "icon.ico"), console=False, upx=False)
COLLECT(app, *wanted, name="Paimon TV", upx=False)
