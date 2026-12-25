# EVANA - Bibliothèque native — aléatoire
# Copyright (C) 2026 SASORI

import random
from .natif_base import Native, leve_erreur


def _aleatoire(a: int, b: int) -> int:
    if a > b:
        leve_erreur(f"aleatoire : borne min ({a}) > borne max ({b}) // aleatoire: min > max")
    return random.randint(a, b)


def _graine(n: int) -> None:
    random.seed(n)


BIBLIOTHEQUE_ALEATOIRE: dict[str, Native] = {
    "aleatoire": Native(("entier", "entier"), "entier", _aleatoire),
    "graine":    Native(("entier",), "rien", _graine),
}
