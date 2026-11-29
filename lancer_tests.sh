#!/bin/bash
# Lance tous les exercices et signale les plantages Python bruts
cd "$(dirname "$0")/EVANA" || exit 1
ok=0; ko=0
for f in ../.TEST/*/exo*.algo; do
  sortie=$(printf '6\n3\n8\n2\n5\n4\n7\n9\n1\n10\n12\n3\n6\n3\n8\n2\n5\n4\n7\n9\n1\n10\n12\n3\n' | timeout 10 python3 main.py "$f" 2>&1)
  if [ $? -eq 124 ]; then echo "TIMEOUT   $f"; ko=$((ko+1))
  elif echo "$sortie" | grep -q Traceback; then echo "TRACEBACK $f"; ko=$((ko+1))
  else ok=$((ok+1)); fi
done
echo "$ok sans problème, $ko à regarder"
