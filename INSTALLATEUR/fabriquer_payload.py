#!/usr/bin/env python3
# EVANA - pseudo-code algorithmique en français
# Copyright (C) 2026 SASORI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""fabriquer_payload.py -- assemble payload/payload.tar.gz (Python embarqué + EVANA).

Usage : python3 fabriquer_payload.py RACINE_DU_DEPOT PYTHON_STANDALONE.tar.gz
Le tar.gz de Python est celui de python-build-standalone (variante install_only).
"""
import os, shutil, sys, tarfile, tempfile
from pathlib import Path

depot, py_tgz = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sortie = Path(__file__).resolve().parent / "payload" / "payload.tar.gz"
sortie.parent.mkdir(exist_ok=True)

A_COPIER = ["EVANA", "SYNTAXE", "LICENSE", "lance_test.py", ".TEST", "helloWorld.algo"]
A_ELAGUER = ["test", "idlelib", "turtledemo", "tkinter", "lib2to3", "ensurepip", "turtle.py"]

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    with tarfile.open(py_tgz) as t:
        t.extractall(tmp, filter="tar")
    py = tmp / "python"
    assert (py / "bin").is_dir() or (py / "python.exe").is_file(), "archive Python inattendue"
    libs = list((py / "lib").glob("python3.*")) + ([py / "Lib"] if (py / "Lib").is_dir() else [])
    for lib in libs:
        for nom in A_ELAGUER:
            cible = lib / nom
            if cible.is_dir():
                shutil.rmtree(cible)
            elif cible.exists():
                cible.unlink()
        shutil.rmtree(lib / "site-packages", ignore_errors=True)
        (lib / "site-packages").mkdir(exist_ok=True)
    for dossier in ("include", "share", "tcl", "libs"):
        shutil.rmtree(py / dossier, ignore_errors=True)

    def sans_cache(info):
        return None if "__pycache__" in info.name or info.name.endswith(".pyc") else info

    with tarfile.open(sortie, "w:gz", compresslevel=9) as out:
        out.add(py, arcname="python", filter=sans_cache)
        for nom in A_COPIER:
            src = depot / nom
            if src.exists():
                out.add(src, arcname=f"evana/{nom}", filter=sans_cache)

import re
version = "inconnue"
al = depot / "EVANA" / "AVANT_TOUS" / "avant_lexer.py"
if al.is_file():
    m = re.search(r"v\d+\.\d+\.\d+[\w.\-]*", al.read_text(encoding="utf-8"))
    if m:
        version = m.group(0)
(sortie.parent / "version.txt").write_text(version, encoding="utf-8")
print("Version EVANA :", version)
print(f"{sortie} : {sortie.stat().st_size / 1_048_576:.1f} Mo")
