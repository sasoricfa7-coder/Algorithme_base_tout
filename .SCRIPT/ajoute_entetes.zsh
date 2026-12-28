#!/usr/bin/env zsh
# ajoute_entetes.zsh : ajoute l'en-tête AGPL v3+ à chaque fichier .py
# Usage : ./ajoute_entetes.zsh [-n] [dossier_racine]
#   -n  simulation : affiche les fichiers à modifier sans rien écrire
# Sûr à relancer : un fichier qui a déjà un en-tête n'est jamais modifié.

projet="EVANA"
auteur="SASORI"
annee="2026"

dry=0
[[ $1 == -n ]] && { dry=1; shift; }
racine=${1:-.}

ENTETE="# ${projet} - pseudo-code algorithmique en français
# Copyright (C) ${annee} ${auteur}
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
# along with this program.  If not, see <https://www.gnu.org/licenses/>."

ajoutes=0
deja=0

while IFS= read -r -d '' f; do
  # déjà un en-tête ? on ne touche pas
  if head -n 30 "$f" | grep -qE "Copyright \(C\)|GNU Affero General Public License"; then
    (( deja++ ))
    continue
  fi

  # lignes à garder tout en haut : shebang et/ou déclaration d'encodage
  garde=0
  l1=$(sed -n 1p "$f")
  l2=$(sed -n 2p "$f")
  [[ $l1 == '#!'* ]] && garde=1
  if [[ $l1 == *coding:* || $l1 == *coding=* ]]; then
    garde=1
  elif (( garde == 1 )) && [[ $l2 == *coding:* || $l2 == *coding=* ]]; then
    garde=2
  fi

  if (( dry )); then
    echo "[à modifier] $f"
    (( ajoutes++ ))
    continue
  fi

  tmp=$(mktemp) || exit 1
  sauv=$(mktemp) || exit 1
  cp -p "$f" "$sauv"
  {
    (( garde > 0 )) && head -n "$garde" "$f"
    print -r -- "$ENTETE"
    print
    tail -n +$(( garde + 1 )) "$f"
  } > "$tmp"
  cat "$tmp" > "$f"      # conserve les droits du fichier
  rm -f "$tmp"
  # contrôle : le fichier doit rester du Python valide, sinon on restaure l'original
  if command -v python3 >/dev/null 2>&1 && \
     ! python3 -c 'import ast,sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "$f" 2>/dev/null; then
    cat "$sauv" > "$f"
    echo "[ERREUR, original restauré] $f"
  else
    echo "[ok] $f"
    (( ajoutes++ ))
  fi
  rm -f "$sauv"
done < <(find "$racine" \( -name .git -o -name .pijul -o -name __pycache__ -o -name target -o -name payload -o -name .venv -o -name node_modules \) -prune -o -type f -name '*.py' -print0)

if (( dry )); then
  echo "Simulation : $ajoutes fichier(s) à modifier, $deja déjà en règle."
else
  echo "Terminé : $ajoutes fichier(s) modifié(s), $deja déjà en règle."
fi
