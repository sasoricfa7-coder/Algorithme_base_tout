from UTILS.erreur import erreur
from TYPES_CREER.__parseur import *
from TYPES_CREER.__lexer import Token

class Methode_Base:

    def token_courant(self) -> Token:
        return self.tokens[self.position]

    def token_suivant(self) -> Token:
        if self.position + 1 >= len(self.tokens) :
            self.erreur("Fin de fichier inattendue // Unexpected end of file")
        return self.tokens[self.position + 1]

    def avancer(self) -> None:
        self.position += 1

    def verifier(self, type_: str, valeur = None) -> None:
        if self.tokens[self.position]["type"] != type_ :
            self.erreur(f"type : {type_} : c'est ce qui était attendu.")
        elif (valeur != None) and (self.tokens[self.position]["valeur"] != valeur) :
            self.erreur(f"valeur : {valeur} : c'est ce qui était attendu.")

    def consommer(self, type_, valeur=None) -> None:
        self.verifier(type_, valeur)
        self.avancer()

    def est_fin_bloc(self) -> bool:
        if self.tokens[self.position]["valeur"] in MOTS_FIN_BLOC :
            return True
        return False

    def erreur(self, message, ligne: int | None = None) -> None:
        message = f"Parseur → {message}"
        if ligne is None:
            ligne = self.tokens[self.position]["ligne"]
        erreur(message, ligne)

    def fin_de_ligne(self) -> None:
        """Vérifie que le token courant est sur une autre ligne que le précédent."""
        if self.tokens[self.position - 1]["ligne"] == self.tokens[self.position]["ligne"]:
            self.erreur("Rien ne doit suivre un marqueur de fin de bloc sur la même ligne")

