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

def leve_erreur(m: str="")->None:
    raise ErreurNative(
        m,
    )

def _sous_chaine(s: str, debut: int, nb: int) -> str:
    if debut > len(s):
        leve_erreur(
            f"Le debut du decoupage depasse la chaine entière : longueur={len(s)} : vous voulez commencer a {debut}"
        )
    if debut+nb > len(s):
        leve_erreur(
            f"La longueur a extraire depasse la chaine entière: longueur={len(s)} : vous voulez commencer a {debut} et extraire {debut+nb} caractères"
        )
    if debut < 0:
        leve_erreur(
            f"Le debut de l'extraction doit être >= 0"
        )
    if nb<=0:
        leve_erreur(
"""
La longueur a extraire doit être > 0
"""
        )
    return s[debut:debut+nb]
    
def _remplacer(s: str, ancien: str, nouveau: str) -> str:
    if ancien == nouveau:
        leve_erreur(
"""
remplacer : le texte à remplacer et le nouveau texte sont identiques, l'opération est inutile // remplacer: the text to replace and the new text are identical, the operation is useless
"""
        )
    return s.replace(ancien, nouveau)

def _arrondi(x: int | float) -> int:
    from decimal import Decimal, ROUND_HALF_UP
    return int(Decimal(str(x)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

def verifie_bornes(L: list, i: int)->None:
    if len(L) < abs(i): #Car ici je veux supporter les indices negatifs avec la meme phylosophie que python
        leve_erreur(
            f"position {i} invalide, la liste a {len(L)} élément(s) (valeurs permises : {-len(L)} à {len(L)-1}) // supprimer: invalid position {i}, the list has {len(L)} element(s) (allowed: {-len(L)} to {len(L)-1}) 🚫",
        )

def _inserer(L: list, i: int, x)->None:
    verifie_bornes(L, i)
    L.insert(i, x)

def _supprimer(L: list, i: int)->None:
    if not L:
        leve_erreur(
            "supprimer : la liste est vide // supprimer: the list is empty"
        )
    verifie_bornes(L, i)
    if (i>=0 and len(L) == i):
        leve_erreur(
            f"supprimer : position {i} invalide, la liste a {len(L)} élément(s) (valeurs permises : {-len(L)} à {len(L)-1}) // supprimer: invalid position {i}, the list has {len(L)} element(s) (allowed: {-len(L)} to {len(L)-1}) 🚫"
        )
    del L[i]

def _position(L: list, x)->int:
    if x not in L:
        leve_erreur(
            f"position : l'élément {x} est absent de la liste (utilisez contient avant) // position: element {x} is not in the list (use contient first)"
        )
    return L.index(x)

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

BIBLIOTHEQUE_LISTES: dict[str, Native] = {
    # --- instructions (retour "rien") ---
    "ajouter":   Native(("liste", "element"),            "rien", list.append),
    "inserer":   Native(("liste", "entier", "element"),  "rien", _inserer),
    "supprimer": Native(("liste", "entier"),             "rien", _supprimer),
    "vider":     Native(("liste",),                      "rien", list.clear),
    "trier":     Native(("liste",),                      "rien", list.sort),

    # --- expressions (retournent une valeur) ---
    "longueur":  Native(("liste",),                      "entier",  len),
    "contient":  Native(("liste", "element"),            "booleen", lambda L, x: x in L),
    "position":  Native(("liste", "element"),            "entier",  _position),
}
