"""Build portable offline Windows directory under dist/Paopao. Keeps source models untouched."""

import os
import shutil
import subprocess
import sys

from tools.assets import ROOT, install


def freeze():
    os.chdir(ROOT)
    os.environ["PYINSTALLER_CONFIG_DIR"] = str(ROOT / ".cache" / "pyinstaller")
    stage = ROOT / "build" / "portable"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--log-level",
            "WARN",
            "--windowed",
            "--onedir",
            "--icon",
            str(ROOT / "paopao.ico"),
            "--name",
            "Paopao",
            "--specpath",
            "build",
            "--workpath",
            str(ROOT / ".cache" / "pyinstaller-work"),
            "--distpath",
            str(stage),
            "--exclude-module",
            "tkinter",
            "--exclude-module",
            "pytest",
            "--exclude-module",
            "matplotlib",
            "--exclude-module",
            "onnxruntime.quantization",
            "--exclude-module",
            "onnxruntime.transformers",
            "--exclude-module",
            "sympy",
            "--exclude-module",
            "ctranslate2.converters",
            "--exclude-module",
            "ctranslate2.specs",
            "--collect-binaries",
            "ctranslate2",
            "--collect-binaries",
            "sentencepiece",
            "--collect-binaries",
            "onnxruntime",
            "--add-data",
            str(ROOT / "免译词.txt") + ":defaults",
            "--add-data",
            str(ROOT / "固定翻译词典.txt") + ":defaults",
            "main.py",
        ],
        check=True,
    )
    return stage / "Paopao"


def build():
    stage = freeze()
    output = ROOT / "dist" / "Paopao"
    shutil.copytree(stage, output, dirs_exist_ok=True)
    install(False, output)
    bundle_docs(output)
    print(output / "Paopao.exe")


def bundle_docs(output):
    for name in ("免译词.txt", "固定翻译词典.txt"):
        if not (output / name).exists():
            shutil.copy2(ROOT / name, output / name)
    shutil.copy2(ROOT / "docs" / "portable.md", output / "README.md")
    for name in ("LICENSE", "THIRD_PARTY.md", "requirements.txt", "assets.lock.json"):
        if (ROOT / name).is_file():
            shutil.copy2(ROOT / name, output / name)
    shutil.copytree(ROOT / "notices", output / "notices", dirs_exist_ok=True)


if __name__ == "__main__":
    build()
