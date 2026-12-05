from TYPES_CREER.__parseur import *

class Interpreteur_Tableaux:

    def lire_tableau(self, tableau: list, indices: list[int], ligne: int = -1):
        if len(indices) == 1:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            return tableau[indices[0]]
        elif len(indices) == 2:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            sous_tableau = tableau[indices[0]]
            self.verifier_bornes(sous_tableau, indices[1], len(sous_tableau), ligne)
            return sous_tableau[indices[1]]
        else:
            self.gestion_erreur(f"Tableau : {len(indices)} dimension(s) non supportée(s) (max 2)", ligne)
    
    def ecrire_tableau(self, tableau: list, indices: list[int], valeur, ligne: int = -1) -> None:
        if len(indices) == 1:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            tableau[indices[0]] = valeur
        elif len(indices) == 2:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            sous_tableau = tableau[indices[0]]
            self.verifier_bornes(sous_tableau, indices[1], len(sous_tableau), ligne)
            sous_tableau[indices[1]] = valeur
        else:
            self.gestion_erreur(f"Tableau : {len(indices)} dimension(s) non supportée(s) (max 2)", ligne)
    
    def verifier_bornes(self, tableau: list, indice: int, taille: int, ligne: int = -1) -> None:
        if indice < 0 or indice >= taille:
            self.gestion_erreur(f"Indice {indice} hors bornes à l'exécution (taille : {taille})", ligne)

    def copie_profonde(self, tableau: list) -> list:
        """Copie profonde d'un tableau 1D ou 2D."""
        if tableau and isinstance(tableau[0], list):
            return [ligne.copy() for ligne in tableau]  # 2D
        return tableau.copy()  # 1D

    def tableau_trop_grand(self, nom: str, nbr_case: int, ligne: int) -> None:
        if isinstance(nbr_case, bool) or not isinstance(nbr_case, int) or nbr_case <= 0:
            self.gestion_erreur(f"La dimension du tableau '{nom}' doit être un entier strictement positif // Array dimension must be a positive integer", ligne)

        if nbr_case > 10_000_000 :
            self.gestion_erreur(f"Le tableau '{nom}' est trop grand (maximum 10 000 000 cases) // Array too large", ligne)

