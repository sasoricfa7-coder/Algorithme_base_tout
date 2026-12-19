import math
from dataclasses import dataclass
from typing import Any, Callable

class ErreurNative(Exception):
    """Erreur d'usage d'une fonction native (message bilingue)."""

@dataclass(frozen=True)
class Native:
    arguments: tuple[str, ...]        # types EVANA attendus, ex. ("chaine", "entier")
    retour: str                       # type EVANA rendu
    fonction: Callable[..., Any]      # la fonction Python

def _sous_chaine(s: str, debut: int, nb: int) -> str:
    if debut > len(s):
        raise ErreurNative(
            f"Le debut du decoupage depasse la chaine entière : longueur={len(s)} : vous voulez commencer a {debut}"
        )
    if debut+nb > len(s):
        raise ErreurNative(
            f"La longueur a extraire depasse la chaine entière: longueur={len(s)} : vous voulez commencer a {debut} et extraire {debut+nb} caractères"
        )
    if debut < 0:
        raise ErreurNative(
            f"Le debut de l'extraction doit être >= 0"
        )
    if nb<=0:
        raise ErreurNative(
"""
La longueur a extraire doit être > 0
"""
        )
    return s[debut:debut+nb]
    
def _remplacer(s: str, ancien: str, nouveau: str) -> str:
    if ancien == nouveau:
        raise ErreurNative(
"""
remplacer : le texte à remplacer et le nouveau texte sont identiques, l'opération est inutile // remplacer: the text to replace and the new text are identical, the operation is useless
"""
        )
    return s.replace(ancien, nouveau)

def _arrondi(x: int | float) -> int:
    from decimal import Decimal, ROUND_HALF_UP
    return int(Decimal(str(x)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

BIBLIOTHEQUE: dict[str, Native] = {
    "longueur":     Native(("chaine",), "entier", len),
    "sous_chaine":  Native(("chaine", "entier", "entier"), "chaine", _sous_chaine),
    "majuscule":    Native(("chaine",), "chaine", str.upper),
    "minuscule":    Native(("chaine",), "chaine", str.lower),
    "nettoyer":     Native(("chaine",), "chaine", str.strip),
    "position":     Native(("chaine", "chaine"), "entier", str.find),
    "contient":     Native(("chaine", "chaine"), "booleen", lambda s, m: m in s),
    "remplacer":    Native(("chaine", "chaine", "chaine"), "chaine", _remplacer),
    "commence_par": Native(("chaine", "chaine"), "booleen", str.startswith),
    "finit_par":    Native(("chaine", "chaine"), "booleen", str.endswith),
    "abs":          Native(("numerique",), "numerique", abs),
    "arrondi":      Native(("numerique",), "entier", _arrondi),
    "plancher":     Native(("numerique",), "entier", math.floor),
    "plafond":      Native(("numerique",), "entier", math.ceil),
    "min":          Native(("numerique", "numerique"), "numerique", min),
    "max":          Native(("numerique", "numerique"), "numerique", max),
}
