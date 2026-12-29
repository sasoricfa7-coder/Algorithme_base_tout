# EVANA - Bibliothèque native — base
# Copyright (C) 2026 SASORI
#
# Types partagés par toutes les catégories de natifs.

from dataclasses import dataclass
from typing import Any, Callable


class ErreurNative(Exception):
    """Erreur d'usage d'une fonction native (message bilingue)."""


@dataclass(frozen=True)
class Native:
    arguments: tuple[str, ...]
    retour: str
    fonction: Callable[..., Any]
    mute: tuple[int, ...] = ()   # ✅ indices des arguments mutés (0 = 1er argument)

def leve_erreur(m: str = "") -> None:
    raise ErreurNative(m)
