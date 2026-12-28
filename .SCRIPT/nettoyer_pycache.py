#!/usr/bin/env python3
"""Supprime tous les dossiers __pycache__ récursivement."""

import os
import shutil
import sys
from pathlib import Path


def nettoyer(racine: Path, dry_run: bool = False) -> int:
    """Supprime tous les __pycache__ sous racine. Retourne le nombre supprimé."""
    compte = 0
    for dossier in racine.rglob("__pycache__"):
        if not dossier.is_dir():
            continue
        if dry_run:
            print(f"[dry-run] {dossier}")
        else:
            shutil.rmtree(dossier)
            print(f"[supprimé] {dossier}")
        compte += 1
    return compte


if __name__ == "__main__":
    racine = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    dry_run = "--dry-run" in sys.argv

    if not racine.exists():
        print(f"❌ Chemin introuvable : {racine}")
        sys.exit(1)

    print(f"🧹 Nettoyage de : {racine.resolve()}")
    if dry_run:
        print("   (mode simulation, rien n'est supprimé)")

    n = nettoyer(racine, dry_run)
    print(f"\n✅ {n} dossier(s) __pycache__ {'à supprimer' if dry_run else 'supprimé(s)'}")
