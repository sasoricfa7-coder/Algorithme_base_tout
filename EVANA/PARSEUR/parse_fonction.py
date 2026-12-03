from TYPES_CREER.__parseur import *

class Parse_Fonction:

    def parse_fonction(self) -> Fonction:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "fonction")
        nom: str = str(self.token_courant()["valeur"])
        self.consommer("identifiant")
        parametre: list[Parametre] = self.parse_parametres()
        self.consommer("declaration_type")
        
        retour_est_tableau = False
        if self.token_courant()["valeur"] == "tableau":
            retour_est_tableau = True
            self.consommer("mots_cles", "tableau")
        
        type_retour: str = str(self.token_courant()["valeur"])
        if type_retour not in LES_TYPES_PRIS :
            self.erreur(f"Type de retour '{type_retour}' non pris en charge.")
            
        self.consommer("mots_cles")
        declaration: list[Declaration] = self.parse_declaration()
        corps_complet: list[Instruction] = self.parse_corps()
    
        return Fonction(nom, parametre, type_retour, declaration, corps_complet, retour_est_tableau, token_debut["ligne"])

    def parse_retourne(self) -> Retourne:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "retourne")
        valeur: Expression = self.parse_expression()
        return Retourne(valeur, token_debut["ligne"])
