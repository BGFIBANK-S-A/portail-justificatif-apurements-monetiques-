import io
import os
import tempfile

from django.test import SimpleTestCase

from apurement.services.crypto import (
    est_image,
    extension_valide,
    lire_fichier_dechiffre,
    sauvegarder_fichier_chiffre,
)


class _FichierDjangoFactice:
    """Imite juste assez l'API d'un UploadedFile Django (.read())."""

    def __init__(self, contenu: bytes):
        self._flux = io.BytesIO(contenu)

    def read(self):
        return self._flux.read()


class ChiffrementFernetTests(SimpleTestCase):
    def test_roundtrip_chiffrement_dechiffrement(self):
        contenu_clair = b"contenu confidentiel du justificatif"
        with tempfile.TemporaryDirectory() as tmp:
            chemin = os.path.join(tmp, "sous_dossier", "document.pdf")
            sauvegarder_fichier_chiffre(_FichierDjangoFactice(contenu_clair), chemin)

            with open(chemin, "rb") as f:
                contenu_sur_disque = f.read()
            # Le fichier ecrit sur disque ne doit jamais contenir le texte en clair.
            self.assertNotEqual(contenu_sur_disque, contenu_clair)
            self.assertNotIn(contenu_clair, contenu_sur_disque)

            self.assertEqual(lire_fichier_dechiffre(chemin), contenu_clair)

    def test_extension_valide(self):
        self.assertTrue(extension_valide("passeport.pdf"))
        self.assertTrue(extension_valide("billet.PNG"))
        self.assertFalse(extension_valide("script.exe"))
        self.assertFalse(extension_valide("sans_extension"))

    def test_est_image(self):
        self.assertTrue(est_image("photo.jpg"))
        self.assertFalse(est_image("document.pdf"))
