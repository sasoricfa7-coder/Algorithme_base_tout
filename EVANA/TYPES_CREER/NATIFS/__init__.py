# EVANA - Bibliothèque native — point d'entrée
# Copyright (C) 2026 SASORI
#
# Assemble les 3 blocs (chaînes + maths + aléatoire) en un seul BIBLIOTHEQUE.
# BIBLIOTHEQUE_LISTES reste séparé (choix selon le type du 1er argument).

from .natif_base import Native, ErreurNative, leve_erreur
from .natifs_chaines import BIBLIOTHEQUE_CHAINES
from .natifs_maths import BIBLIOTHEQUE_MATHS
from .natifs_aleatoire import BIBLIOTHEQUE_ALEATOIRE
from .natifs_listes import BIBLIOTHEQUE_LISTES
from .natif_horaires import BIBLIOTHEQUE_HORAIRE

BIBLIOTHEQUE: dict[str, Native] = {}
BIBLIOTHEQUE.update(BIBLIOTHEQUE_CHAINES)
BIBLIOTHEQUE.update(BIBLIOTHEQUE_MATHS)
BIBLIOTHEQUE.update(BIBLIOTHEQUE_ALEATOIRE)
BIBLIOTHEQUE.update(BIBLIOTHEQUE_HORAIRE)
