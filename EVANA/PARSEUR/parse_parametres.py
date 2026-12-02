from TYPES_CREER.__parseur import *

class Parse_Parametres:

    def parse_aide_parametre(self) -> Parametre:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        self.consommer("declaration_type")
        
        est_tableau = False
        if self.token_courant()["valeur"] == "tableau":
            est_tableau = True
            self.consommer("mots_cles", "tableau")
        
        le_type: str = self.token_courant()["valeur"]
        if self.token_courant()["valeur"] not in LES_TYPES_PRIS :
            self.erreur(f"{self.token_courant()['valeur']} type non pris en charge.", token_debut["ligne"])
        self.consommer("mots_cles")
    
        return Parametre(nom, le_type, est_tableau)

    def parse_parametres(self) -> list[Parametre]:
        self.consommer("PAREN_OUVRANT")
        arguments: list[Parametre] = []
        while(self.token_courant()["type"] != "PAREN_FERMANT") :
            arguments.append(self.parse_aide_parametre())
            if self.token_courant()["type"] == "separateur" :
                self.consommer("separateur")
        self.consommer("PAREN_FERMANT")

        return arguments
        
