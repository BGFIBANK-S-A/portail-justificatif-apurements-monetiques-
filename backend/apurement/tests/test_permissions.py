from django.test import TestCase

from apurement.models import AcrcCrc, Dossier, Utilisateur
from apurement.permissions import EstAdmin, EstPersonnelBanque, EstSuperviseurOuAdmin, autorise_dossier


class _RequeteFactice:
    def __init__(self, utilisateur):
        self.user = utilisateur


def _creer_utilisateur(email, role, **extra):
    return Utilisateur.objects.create_user(
        email=email, password="motdepasse123", nom="Nom", prenom="Prenom",
        role=role, actif=True, **extra,
    )


class PermissionsRBACTests(TestCase):
    def setUp(self):
        self.admin = _creer_utilisateur("admin@bgfi.ga", "admin")
        self.superviseur = _creer_utilisateur("superviseur@bgfi.ga", "superviseur")
        self.crc_a = _creer_utilisateur("crc.a@bgfi.ga", "crc")
        self.crc_b = _creer_utilisateur("crc.b@bgfi.ga", "crc")
        self.acrc = _creer_utilisateur("acrc@bgfi.ga", "acrc")
        self.client_a = _creer_utilisateur("client.a@mail.ga", "client", crc=self.crc_a)
        AcrcCrc.objects.create(acrc=self.acrc, crc=self.crc_a)

        self.dossier_a = Dossier.objects.create(
            reference="DJ-TEST-0001", type_dossier="ligne", montant=1_500_000, client=self.client_a,
        )

    def test_admin_et_superviseur_acces_global(self):
        self.assertTrue(autorise_dossier(self.admin, self.dossier_a))
        self.assertTrue(autorise_dossier(self.superviseur, self.dossier_a))

    def test_crc_titulaire_autorise(self):
        self.assertTrue(autorise_dossier(self.crc_a, self.dossier_a))

    def test_crc_non_titulaire_refuse(self):
        self.assertFalse(autorise_dossier(self.crc_b, self.dossier_a))

    def test_acrc_assistant_du_crc_titulaire_autorise(self):
        self.assertTrue(autorise_dossier(self.acrc, self.dossier_a))

    def test_client_jamais_autorise_via_cette_fonction(self):
        # autorise_dossier() sert au personnel bancaire ; un client passe par
        # la verification d'appartenance (dossier.client == request.user) faite
        # cote vue, pas par cette fonction.
        self.assertFalse(autorise_dossier(self.client_a, self.dossier_a))

    def test_est_admin(self):
        self.assertTrue(EstAdmin().has_permission(_RequeteFactice(self.admin), None))
        self.assertFalse(EstAdmin().has_permission(_RequeteFactice(self.superviseur), None))

    def test_est_superviseur_ou_admin(self):
        permission = EstSuperviseurOuAdmin()
        self.assertTrue(permission.has_permission(_RequeteFactice(self.admin), None))
        self.assertTrue(permission.has_permission(_RequeteFactice(self.superviseur), None))
        self.assertFalse(permission.has_permission(_RequeteFactice(self.crc_a), None))

    def test_est_personnel_banque_exclut_le_client(self):
        permission = EstPersonnelBanque()
        for utilisateur in (self.admin, self.superviseur, self.crc_a, self.acrc):
            self.assertTrue(permission.has_permission(_RequeteFactice(utilisateur), None))
        self.assertFalse(permission.has_permission(_RequeteFactice(self.client_a), None))
