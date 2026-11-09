"""Tests des contraintes impératives via src.feasibility (P2).

Plan de non-régression (à implémenter un à un, cf. Plan.md §5.5) :
1. exactement 1 pré-soutenance / étudiant ; 1 finale ssi eligible_final ;
2. rôles habilités + domaine de l'examinateur (président sans contrainte de domaine) ;
3. jurys distincts (préférence : 2 ; finale : 3, encadrant inclus) ;
4. continuité du couple président/examinateur ;
5. séance dans sa période commune ;
6. disponibilité (participant + salle en finale) ;
7. non-chevauchement (étudiant, enseignant présent, salle) ;
8. plafonds journaliers enseignants (2 phases) / salles (finale seulement) ;
9. pré-soutenance sans salle (room_id null), finale en salle.
Tant que src.feasibility est un stub, tout est sauté (suite verte + S).
"""
import unittest


class FeasibilityTests(unittest.TestCase):
    def test_stub_in_progress(self):
        self.skipTest("TODO P2 : matrice des contraintes en cours d'implémentation")


if __name__ == "__main__":
    unittest.main()
