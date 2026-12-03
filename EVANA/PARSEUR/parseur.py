from TYPES_CREER.__parseur import *
from TYPES_CREER.__lexer import Token

#Methodes reliées au parseur
from PARSEUR.methode_base import Methode_Base
from PARSEUR.parse_algorithme import Parse_Algorithme
from PARSEUR.parse_fonction import Parse_Fonction
from PARSEUR.parse_procedure import Parse_Procedure
from PARSEUR.parse_parametres import Parse_Parametres
from PARSEUR.parse_declaration import Parse_Declaration
from PARSEUR.parse_constante import Parse_Constante
from PARSEUR.parse_variable import Parse_Variable
from PARSEUR.parse_affectation import Parse_Affectation
from PARSEUR.parse_instruction import Parse_Instruction
from PARSEUR.parse_ecrire import Parse_Ecrire
from PARSEUR.parse_lire import Parse_Lire
from PARSEUR.parse_si import Parse_Si
from PARSEUR.parse_cas import Parse_Cas
from PARSEUR.parse_pour import Parse_Pour
from PARSEUR.parse_tant_que import Parse_Tant_Que
from PARSEUR.parse_repeter import Parse_Repeter
from PARSEUR.parse_ou import Parse_Ou_Expr
from PARSEUR.parse_et import Parse_Et_Expr
from PARSEUR.parse_non import Parse_Non_Expr
from PARSEUR.parse_comparaison import Parse_Comparaison
from PARSEUR.parse_additif import Parse_Additif
from PARSEUR.parse_multiplicatif import Parse_Multiplicatif
from PARSEUR.parse_puissance import Parse_Puissance
from PARSEUR.parse_unaire import Parse_Unaire
from PARSEUR.parse_primaire import Parse_Primaire

#------------PARSEUR-------------------------------------------
class Parseur(
    Methode_Base,
    Parse_Algorithme,
    Parse_Fonction,
    Parse_Procedure,
    Parse_Parametres,
    Parse_Declaration,
    Parse_Constante,
    Parse_Variable,
    Parse_Affectation,
    Parse_Instruction,
    Parse_Ecrire,
    Parse_Lire,
    Parse_Si,
    Parse_Cas,
    Parse_Pour,
    Parse_Tant_Que,
    Parse_Repeter,
    Parse_Ou_Expr,
    Parse_Et_Expr,
    Parse_Non_Expr,
    Parse_Comparaison,
    Parse_Additif,
    Parse_Multiplicatif,
    Parse_Puissance,
    Parse_Unaire,
    Parse_Primaire,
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
