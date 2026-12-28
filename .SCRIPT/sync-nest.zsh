#!/usr/bin/env zsh
# -*- coding: utf-8 -*-
#
# Déclenche le workflow "sync-nest.yml" sur GitHub, attend qu'il
# apparaisse, puis suit son exécution jusqu'à la fin.
#
# Usage : ./sync-nest.zsh
#
# Prérequis : gh (GitHub CLI) installé et authentifié (gh auth status)

set -euo pipefail

REPO="sasoricfa7-coder/Algorithme_base_tout"
WORKFLOW="sync-nest.yml"

# --- Vérifications préalables ------------------------------------------------
if ! command -v gh >/dev/null 2>&1; then
  echo "❌ 'gh' introuvable. Installe-le : https://cli.github.com"
  exit 1
fi
if ! gh auth status >/dev/null 2>&1; then
  echo "❌ Non authentifié. Lance : gh auth login"
  exit 1
fi

# --- 1. Déclenchement du workflow -------------------------------------------
echo "🚀 Déclenchement du workflow '$WORKFLOW' sur $REPO..."
gh workflow run "$WORKFLOW" -R "$REPO"

# --- 2. Attente de l'apparition du run (jusqu'à ~60 s) ----------------------
echo "⏳ Recherche du run..."
RUN_ID=""
for i in {1..30}; do
  RUN_ID=$(gh run list \
      --workflow="$WORKFLOW" \
      -R "$REPO" \
      --limit 1 \
      --json databaseId \
      --jq '.[0].databaseId // empty' 2>/dev/null || true)
  [[ -n "$RUN_ID" ]] && break
  sleep 2
done

if [[ -z "$RUN_ID" ]]; then
  echo "❌ Aucun run trouvé après 60 s."
  echo "   Vérifie manuellement : gh run list -R $REPO --workflow=$WORKFLOW"
  exit 1
fi

echo "✅ Run ID : $RUN_ID"

# --- 3. Suivi en direct jusqu'à la fin --------------------------------------
echo "👀 Suivi de l'exécution (Ctrl+C pour arrêter le suivi ; le workflow continue côté GitHub)"
echo ""

# --exit-status : le script renvoie le code de sortie du workflow
# (0 = succès, non-zéro = échec). Combiné à 'set -e', le script s'arrête
# immédiatement si le workflow échoue.
gh run watch "$RUN_ID" -R "$REPO" --exit-status

echo ""
echo "🎉 Workflow terminé avec succès."
