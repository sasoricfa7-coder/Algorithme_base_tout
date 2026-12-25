# EVANA - Bibliothèque native — maths
# Copyright (C) 2026 SASORI

import math
from decimal import Decimal, ROUND_HALF_UP
from .natif_base import Native, leve_erreur


# ═══════════════════════════════════════════════════════════════════════════
#   HELPERS — MATHS
# ═══════════════════════════════════════════════════════════════════════════

def _arrondi(x: int | float) -> int:
    if isinstance(x, int):
        return x
    return int(Decimal(str(x)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _signe(x: int | float) -> int:
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


def _puissance(base: int | float, exp: int | float) -> int | float:
    if base < 0 and isinstance(exp, float) and not exp.is_integer():
        leve_erreur(
            "puissance : base négative avec exposant non entier (résultat non réel) // "
            "puissance: negative base with non-integer exponent"
        )
    if base == 0 and exp < 0:
        leve_erreur("puissance : 0 à une puissance négative (division par zéro) // puissance: 0 to a negative power")
    if isinstance(base, int) and isinstance(exp, int) and abs(base) > 1 and exp > 20_000:
        leve_erreur("puissance : résultat trop grand (exposant > 20 000) // puissance: result too large")
    try:
        return base ** exp
    except OverflowError:
        leve_erreur("puissance : résultat trop grand pour être représenté // puissance: result too large")


def _pgcd(a: int, b: int) -> int:
    return math.gcd(a, b)


def _ppcm(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return abs(a * b) // math.gcd(a, b)


def _factorielle(n: int) -> int:
    if n < 0:
        leve_erreur("factorielle : n doit être >= 0 // factorielle: n must be >= 0")
    if n > 10_000:
        leve_erreur("factorielle : n > 10 000, résultat trop grand // factorielle: n > 10 000, result too large")
    return math.factorial(n)


def _est_premier(n: int) -> bool:
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True


def _logarithme(x: int | float) -> float:
    if x <= 0:
        leve_erreur(f"logarithme : l'argument doit être strictement positif (reçu : {x})")
    return math.log(x)


def _sinus(x: int | float) -> float:
    return math.sin(x)


def _cosinus(x: int | float) -> float:
    return math.cos(x)


def _racine(x: int | float) -> float:
    if x < 0:
        leve_erreur(
            f"racine : impossible de calculer la racine carrée d'un nombre négatif (reçu : {x}) // "
            f"racine: cannot compute the square root of a negative number (got: {x})"
        )
    return math.sqrt(x)


# ═══════════════════════════════════════════════════════════════════════════
#   DICTIONNAIRE
# ═══════════════════════════════════════════════════════════════════════════

BIBLIOTHEQUE_MATHS: dict[str, Native] = {
    "abs":          Native(("numerique",), "numerique", abs),
    "arrondi":      Native(("numerique",), "entier", _arrondi),
    "plancher":     Native(("numerique",), "entier", math.floor),
    "plafond":      Native(("numerique",), "entier", math.ceil),
    "min":          Native(("numerique", "numerique"), "numerique", min),
    "max":          Native(("numerique", "numerique"), "numerique", max),
    "signe":        Native(("numerique",), "entier", _signe),
    "puissance":    Native(("numerique", "numerique"), "numerique", _puissance),
    "pgcd":         Native(("entier", "entier"), "entier", _pgcd),
    "ppcm":         Native(("entier", "entier"), "entier", _ppcm),
    "factorielle":  Native(("entier",), "entier", _factorielle),
    "est_premier":  Native(("entier",), "booleen", _est_premier),
    "logarithme":   Native(("numerique",), "reel", _logarithme),
    "sinus":        Native(("numerique",), "reel", _sinus),
    "cosinus":      Native(("numerique",), "reel", _cosinus),
    "racine":       Native(("numerique",), "reel", _racine),
    "sqrt":         Native(("numerique",), "reel", _racine),
}
