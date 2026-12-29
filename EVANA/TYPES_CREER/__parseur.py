# EVANA - pseudo-code algorithmique en français
# Copyright (C) 2026 SASORI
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
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Union

MOTS_FIN_BLOC: set[str, ...] = {
    "fin", "fin si", "fin cas", "fin pour", "fin tant que",
    "sinon", "jusqu'a",
}

LES_TYPES_PRIS: set[str, ...] = {
    "entier",
    "reel",
    "caractere",
    "chaine",
    "booleen",
}

Fonctions_Bases: set[str, ...] = {
    "entier",
    "reel",
    "chaine",
}

NATIFS: frozenset[str] = frozenset({"racine", "sqrt"})
from TYPES_CREER.__natifs import BIBLIOTHEQUE, ErreurNative, BIBLIOTHEQUE_LISTES

@dataclass
class MoteurImport:
    moteur: str
    module: str
    nom_externe: str
    nom_evana: str
    parametres: list[str]
    retour: str
    est_fonction: bool
    est_module_entier: bool = False
    ligne: int = -1
    moteur_original: str = ""
    module_original: str = ""

@dataclass
class Algorithme:
    nom: str
    fonctions: list[Fonction]
    procedures: list[Procedure]
    declarations: list[Declaration]
    corps: list[Instruction]
    moteurs: list[MoteurImport] = field(default_factory=list)
    ligne: int = -1
    nom_original: str = ""


@dataclass
class Fonction:
    nom: str
    parametres: list[Parametre]
    type_retour: str
    declarations: list[Declaration]
    corps: list[Instruction]
    retour_est_tableau: bool = False
    ligne: int = -1
    nom_original: str = ""
    retour_est_liste: bool = False

@dataclass
class Procedure:
    nom: str
    parametres: list[Parametre]
    declarations: list[Declaration]
    corps: list[Instruction]
    ligne: int = -1
    nom_original: str = ""

@dataclass
class Parametre:
    nom: str
    type: str
    est_tableau: bool = False
    ligne: int = -1
    nom_original: str = ""
    est_liste: bool = False
    

@dataclass
class DeclarationVariable:
    nom: str
    type: str
    ligne: int = -1
    nom_original: str = ""
    
@dataclass
class DeclarationConstante:
    nom: str
    valeur: Expression
    type: str | None = None
    ligne: int = -1
    nom_original: str = ""

@dataclass
class DeclarationTableau:
    nom: str
    type: str | None = None
    dimensions: list[Expression] | None = None
    valeurs_initiales: list[Expression] | None = None
    ligne: int = -1
    nom_original: str = ""

@dataclass
class DeclarationListe:
    nom: str
    type: str | None = None                 # le type des éléments : "chaine", "entier"…
    ligne: int = -1
    nom_original: str = ""
    valeurs_initiales: list[Expression] | None = None

@dataclass
class ListeLitterale:
    elements: list[Expression]
    ligne: int = -1

@dataclass
class Affectation:
    cible: Identifiant | Indexation
    valeur: Expression
    ligne: int = -1
    

@dataclass
class Ecrire:
    arguments: list[Expression]
    ligne: int = -1
    fin: Expression | None = None

@dataclass
class Lire:
    cibles: list[Identifiant | Indexation]
    ligne: int = -1

@dataclass
class Si:
    condition: Expression
    alors: list[Instruction]
    sinon: list[Instruction] = field(default_factory=list)
    ligne: int = -1

@dataclass
class Cas:
    expression: Identifiant | Indexation
    branches: list[BrancheCas]
    sinon: list[Instruction] = field(default_factory=list)
    ligne: int = -1

@dataclass
class BrancheCas:
    valeur: Expression
    instructions: list[Instruction]
    ligne: int = -1

@dataclass
class Pour:
    indice: Identifiant
    debut: Expression
    fin: Expression
    pas: Expression
    corps: list[Instruction]
    ligne: int = -1

@dataclass
class TantQue:
    condition: Expression
    corps: list[Instruction]
    ligne: int = -1

@dataclass
class Repeter:
    corps: list[Instruction]
    condition: Expression
    ligne: int = -1

@dataclass
class Retourne:
    valeur: Expression
    ligne: int = -1

@dataclass
class AppelInstruction:
    nom: str
    arguments: list[Expression]
    ligne: int = -1
    nom_original: str = ""

@dataclass
class Nombre:
    valeur: int | float
    ligne: int = -1

@dataclass
class ChaineCaractere:
    valeur: str
    ligne: int = -1

@dataclass
class Interpolation:
    parties: list[Expression]
    ligne: int = -1

@dataclass
class Caractere:
    valeur: str
    ligne: int = -1

@dataclass
class Booleen:
    valeur: bool
    ligne: int = -1

@dataclass
class Identifiant:
    nom: str
    ligne: int = -1
    nom_original: str = ""

@dataclass
class OperationBinaire:
    operateur: str #(+, -, *, /, ^, div, mod, =, <, >, <=, >=, <>, et, ou)
    gauche: Expression
    droite: Expression
    ligne: int = -1

@dataclass
class OperationUnaire:
    operateur: str # (non, - pour négation)
    operande: Expression
    ligne: int = -1

@dataclass
class AppelFonction:
    nom: str
    arguments: list[Expression]
    ligne: int = -1
    nom_original: str = ""
    natif: bool = False

@dataclass
class Indexation:
    nom: str
    indices: list[Expression]
    ligne: int = -1
    nom_original: str = ""
    crochets: bool = False


Expression = Union[Nombre, ChaineCaractere, Caractere, Booleen, Identifiant,
                   OperationBinaire, OperationUnaire, AppelFonction, Indexation, Interpolation, ListeLitterale]

Instruction = Union[Affectation, Ecrire, Lire, Si, Cas, Pour, TantQue,
                    Repeter, Retourne, AppelInstruction]

Declaration = Union[DeclarationVariable, DeclarationConstante, DeclarationTableau, DeclarationListe]

Noeud = Union[Expression, Instruction, Declaration] # La pour tout
