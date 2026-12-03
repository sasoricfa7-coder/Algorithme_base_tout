from TYPES_CREER.__parseur import *

class Parse_Primaire:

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
