from TYPES_CREER.__parseur import *
from TYPES_CREER.__lexer import Token

#Methodes reliées au parseur
from PARSEUR.methode_base import Methode_Base
#inchangé
from PARSEUR.parse_structure import Parse_Structure
#algorithme, fonction, procedure, parametres
from PARSEUR.parse_declarations import Parse_Declarations
#declaration, constante, variable
from PARSEUR.parse_instructions import Parse_Instructions
#instruction, affectation, ecrire, lire
from PARSEUR.parse_controle import Parse_Controle
#si, cas, pour, tant_que, repeter
from PARSEUR.parse_logique import Parse_Logique
#ou, et, non, comparaison
from PARSEUR.parse_arithmetique import Parse_Arithmetique
#additif, multiplicatif, unaire, puissance, primaire

#------------PARSEUR-------------------------------------------
class Parseur(
    Methode_Base,
    Parse_Structure,
    Parse_Declarations,
    Parse_Instructions,
    Parse_Controle,
    Parse_Logique,
    Parse_Arithmetique,
):

    def __init__(self, tokens: list[Token]) -> None :
        self.tokens: list[Token] = tokens
        self.position: int = 0
        self.ast: Algorithme = self.parse_programme()

    def parse_programme(self) -> Algorithme:
        return self.parse_algorithme()

    def parse_instructions(self) -> list[Instruction]:
        resultats: list[Instruction] = []
        while not self.est_fin_bloc():
            resultats.append(self.parse_instruction())
            self.fin_de_ligne()
        return resultats

    def parse_corps(self) : # Lui ne gère que les cas ou on est entourer debut ... fin
        self.consommer("mots_cles", "debut")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "fin")
        return corps

    def parse_expression(self) -> Expression:
        return self.parse_ou_expr()
