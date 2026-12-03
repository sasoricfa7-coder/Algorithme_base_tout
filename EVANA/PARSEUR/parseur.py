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

    def parse_repeter(self) -> Repeter:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "repeter")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "jusqu'a")
        condition: Expression = self.parse_expression()
        return Repeter(corps, condition, token_debut["ligne"])

    def parse_retourne(self) -> Retourne:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "retourne")
        valeur: Expression = self.parse_expression()
        return Retourne(valeur, token_debut["ligne"])

    def parse_expression(self) -> Expression:
        return self.parse_ou_expr()

    def parse_ou_expr(self) :
        token_debut = self.token_courant()
        gauche: Expression = self.parse_et_expr()
        
        while self.token_courant()["type"] == "operateurs_logiques" and self.token_courant()["valeur"] == "ou" :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_logiques", "ou") # je veux rester coherent
            droite: Expression = self.parse_et_expr()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])

        return gauche

    def parse_et_expr(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_non_expr()
        
        while  self.token_courant()["type"] == "operateurs_logiques" and self.token_courant()["valeur"] == "et" :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_logiques", "et") # je veux rester coherent
            droite: Expression = self.parse_non_expr()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])

        return gauche

    def parse_non_expr(self) -> Expression:
        token_debut = self.token_courant()
        if  self.token_courant()["type"] == "operateurs_logiques" and self.token_courant()["valeur"] == "non" :
            self.consommer("operateurs_logiques", "non")
            operande: Expression = self.parse_non_expr()
            return OperationUnaire("non", operande, token_debut["ligne"])
        return self.parse_comparaison()

    def parse_comparaison(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_additif()
        if self.token_courant()["type"] == "operateurs_comparaison" :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_comparaison")
            droite: Expression = self.parse_additif()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche

    def parse_additif(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_multiplicatif()
        while  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("+", "-") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            droite: Expression = self.parse_multiplicatif()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche
        
    def parse_multiplicatif(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_unaire()
        while  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("*", "/", "mod", "div") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            droite: Expression = self.parse_unaire()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche
        
    def parse_puissance(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_primaire()
        if  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] == "^" :
            operateur: str = str(self.token_courant()["valeur"])
            self.consommer("operateurs_arihmetiques", "^")
            droite: Expression = self.parse_unaire()  # exposant : accepte 2^-1, récursion à droite
            return OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche

    def parse_unaire(self) -> Expression:
        token_debut = self.token_courant()
        if  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("+", "-") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            operande: Expression = self.parse_unaire()
            return OperationUnaire(operateur, operande, token_debut["ligne"])
        return self.parse_puissance()

    def parse_primaire(self) -> Expression:
        token: Token = self.token_courant()
        type_token: str = token["type"]
        valeur_token = token["valeur"]

        if type_token == "NOMBRE" :
            self.consommer("NOMBRE")
            return Nombre(valeur_token, token["ligne"])
        elif type_token == "CHAINE_CARACTERE" :
            self.consommer("CHAINE_CARACTERE")
            return ChaineCaractere(str(valeur_token), token["ligne"])
        elif type_token == "CARACTERE" :
            self.consommer("CARACTERE")
            return Caractere(str(valeur_token), token["ligne"])
        elif type_token == "valeur_booleen" :
            self.consommer("valeur_booleen")
            return Booleen(valeur_token == "vrai", token["ligne"])
        elif type_token == "identifiant" :
            nom: str = str(valeur_token)
            self.consommer("identifiant")
            if self.token_courant()["type"] == "PAREN_OUVRANT" :
                les_arguments: list[Expression] = self.parse_arguments()
                return AppelFonction(nom, les_arguments, token["ligne"])
            return Identifiant(nom, token["ligne"])
        elif type_token == "PAREN_OUVRANT" :
            self.consommer("PAREN_OUVRANT")
            expr: Expression = self.parse_expression()
            self.consommer("PAREN_FERMANT")
            return expr
        else :
            self.erreur(f"Expression inattendue : token '{type_token}' ({valeur_token})")
