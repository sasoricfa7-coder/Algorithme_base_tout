#!/usr/bin/env python3
import subprocess
import sys

if len(sys.argv) < 3 or len(sys.argv) != 3:
    print("Usage : rechercher <référence> <chemin>")
    print("Exemple : rechercher EVANA ~/EVANA")
    sys.exit(1)

phrase = sys.argv[1]
chemin = sys.argv[2]

subprocess.run(["grep", "-rn", "--color=always", "--", phrase, chemin])
