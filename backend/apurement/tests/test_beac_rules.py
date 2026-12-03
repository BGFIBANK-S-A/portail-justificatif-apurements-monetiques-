from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apurement.models import Document, Dossier, JournalEvenement, Utilisateur
from apurement.services.dossiers import (
    DELAI_JUSTIFICATION_JOURS,
    DELAI_MISE_EN_DEMEURE_JOURS,
    preuve_voyage_manquante,
    verifier_delais_dossiers,
)


def _creer_client(email):
    return Utilisateur.objects.create_user(
        email=email, password="motdepasse123", nom="Nom", prenom="Prenom", role="client", actif=True,
    )


class PremiereTransactionHorsCemacTests(TestCase):
    """LC BEAC 004/GR/2022 : la preuve de voyage (passeport + billet) est
    obligatoire des la 1ere operation hors CEMAC, quel que soit le montant."""

    def setUp(self):
        self.client_voyage = _creer_client("voyageur@mail.ga")
        self.dossier = Dossier.objects.create(
            reference="DJ-TEST-0100", type_dossier="voyage", montant=2_400_000, client=self.client_voyage,
        )

    def test_aucune_piece_preuve_manquante(self):
        self.assertTrue(preuve_voyage_manquante(self.dossier))

    def test_passeport_et_billet_aller_suffisent(self):
        Document.objects.create(nom_fichier="p.pdf", type_document="passeport", chemin="/tmp/p.pdf", dossier=self.dossier)
        Document.objects.create(nom_fichier="b.pdf", type_document="billet_aller", chemin="/tmp/b.pdf", dossier=self.dossier)
        self.assertFalse(preuve_voyage_manquante(self.dossier))

    def test_billet_refuse_sans_alternative_reste_manquant(self):
        Document.objects.create(nom_fichier="p.pdf", type_document="passeport", chemin="/tmp/p.pdf", dossier=self.dossier)
        Document.objects.create(
            nom_fichier="b.pdf", type_document="billet_aller", chemin="/tmp/b.pdf",
            statut="refuse", dossier=self.dossier,
        )
        self.assertTrue(preuve_voyage_manquante(self.dossier))

    def test_sans_montant_depassant_le_seuil_la_preuve_reste_exigee(self):
        # Montant (2 400 000) sous le seuil voyage (5 000 000 par defaut) :
        # la preuve de voyage reste obligatoire, independamment du montant.
        self.assertEqual(self.dossier.montant, 2_400_000)
        self.assertTrue(preuve_voyage_manquante(self.dossier))

    def test_dossier_ligne_non_concerne(self):
        dossier_ligne = Dossier.objects.create(
            reference="DJ-TEST-0101", type_dossier="ligne", montant=1_200_000, client=self.client_voyage,
        )
        self.assertFalse(preuve_voyage_manquante(dossier_ligne))


class EcheancesAutomatiquesTests(TestCase):
    """Mise en demeure a J+30, suspension automatique a J+38 (30+8)."""

    def test_mise_en_demeure_declenchee_apres_30_jours(self):
        client = _creer_client("retard30@mail.ga")
        dossier = Dossier.objects.create(
            reference="DJ-TEST-0200", type_dossier="ligne", montant=1_200_000, client=client,
        )
        Dossier.objects.filter(id=dossier.id).update(
            date_creation=timezone.now() - timedelta(days=DELAI_JUSTIFICATION_JOURS + 1)
        )

        resume = verifier_delais_dossiers()

        dossier.refresh_from_db()
        self.assertIn(dossier.reference, resume["mises_en_demeure"])
        self.assertIsNotNone(dossier.date_mise_en_demeure)
        self.assertTrue(
            JournalEvenement.objects.filter(type_action="mise_en_demeure_automatique").exists()
        )

    def test_suspension_automatique_apres_mise_en_demeure_non_regularisee(self):
        client = _creer_client("retard38@mail.ga")
        dossier = Dossier.objects.create(
            reference="DJ-TEST-0201", type_dossier="ligne", montant=1_200_000, client=client,
        )
        Dossier.objects.filter(id=dossier.id).update(
            date_creation=timezone.now() - timedelta(days=DELAI_JUSTIFICATION_JOURS + DELAI_MISE_EN_DEMEURE_JOURS + 1),
            date_mise_en_demeure=timezone.now() - timedelta(days=DELAI_MISE_EN_DEMEURE_JOURS + 1),
        )

        resume = verifier_delais_dossiers()

        client.refresh_from_db()
        self.assertIn(client.email, resume["suspensions"])
        self.assertTrue(client.suspendu)
        self.assertIsNotNone(client.date_suspension)
        self.assertTrue(
            JournalEvenement.objects.filter(type_action="suspension_automatique").exists()
        )

    def test_pas_de_double_suspension(self):
        client = _creer_client("dejasuspendu@mail.ga")
        client.suspendu = True
        client.save()
        dossier = Dossier.objects.create(
            reference="DJ-TEST-0202", type_dossier="ligne", montant=1_200_000, client=client,
        )
        Dossier.objects.filter(id=dossier.id).update(
            date_creation=timezone.now() - timedelta(days=DELAI_JUSTIFICATION_JOURS + DELAI_MISE_EN_DEMEURE_JOURS + 1),
            date_mise_en_demeure=timezone.now() - timedelta(days=DELAI_MISE_EN_DEMEURE_JOURS + 1),
        )

        resume = verifier_delais_dossiers()

        self.assertNotIn(client.email, resume["suspensions"])

    def test_dossier_valide_ignore(self):
        client = _creer_client("valide@mail.ga")
        dossier = Dossier.objects.create(
            reference="DJ-TEST-0203", type_dossier="ligne", montant=1_200_000, client=client, statut="valide",
        )
        Dossier.objects.filter(id=dossier.id).update(
            date_creation=timezone.now() - timedelta(days=DELAI_JUSTIFICATION_JOURS + 10)
        )

        resume = verifier_delais_dossiers()

        dossier.refresh_from_db()
        self.assertNotIn(dossier.reference, resume["mises_en_demeure"])
        self.assertIsNone(dossier.date_mise_en_demeure)
