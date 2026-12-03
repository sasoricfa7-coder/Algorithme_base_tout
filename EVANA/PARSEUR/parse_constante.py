from TYPES_CREER.__parseur import *

class Parse_Constante:

    def parse_bloc_constantes(self) -> list[Declaration]:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "constante")
        resultats: list[Declaration] = []
        while self.token_courant()["valeur"] == "tableau" or self.token_courant()["type"] == "identifiant" :
            if self.token_courant()["valeur"] == "tableau" :
                resultats.append(self.aide_constante_tableau())
            else :
                resultats.append(self.parse_aide_constante())

        if not resultats:
            self.erreur("Un bloc 'constante' doit contenir au moins une déclaration 🚫", token_debut["ligne"])

        return resultats

    def parse_aide_constante(self) -> DeclarationConstante:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        valeur: Expression = self.parse_expression()

        self.fin_de_ligne()
        # ✅ Déléguer le type de la constante à l'analyseur sémantique
        return DeclarationConstante(nom, valeur, None, token_debut["ligne"])

    def aide_constante_tableau(self) -> DeclarationTableau:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "tableau")
        nom: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        les_arguments = self.parse_arguments()

        self.fin_de_ligne()
        return DeclarationTableau(nom, None, None, les_arguments, token_debut["ligne"])
        
