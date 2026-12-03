"""Commande quotidienne (cron) : applique les echeances reglementaires de la
Lettre Circulaire BEAC 004/GR/2022 (mise en demeure a J+30, suspension a
J+38), envoie les notifications SMTP et journalise chaque evenement.

Usage (cron, une fois par jour) :
    0 2 * * * cd /app && python manage.py verifier_echeances_beac >> /var/log/beac.log 2>&1
"""
from django.core.management.base import BaseCommand

from apurement.services.dossiers import verifier_delais_dossiers


class Command(BaseCommand):
    help = "Applique les echeances BEAC 004/GR/2022 (mise en demeure, suspension automatique)."

    def handle(self, *args, **options):
        resume = verifier_delais_dossiers()

        nb_demeure = len(resume["mises_en_demeure"])
        nb_suspensions = len(resume["suspensions"])
        nb_erreurs = len(resume["erreurs_notification"])

        self.stdout.write(f"Mises en demeure declenchees : {nb_demeure}")
        for ref in resume["mises_en_demeure"]:
            self.stdout.write(f"  - {ref}")

        self.stdout.write(f"Suspensions automatiques : {nb_suspensions}")
        for email in resume["suspensions"]:
            self.stdout.write(f"  - {email}")

        if nb_erreurs:
            self.stdout.write(self.style.WARNING(f"Erreurs d'envoi de notification : {nb_erreurs}"))
            for erreur in resume["erreurs_notification"]:
                self.stdout.write(self.style.WARNING(f"  - {erreur}"))

        self.stdout.write(self.style.SUCCESS(
            f"Verification terminee : {nb_demeure} mise(s) en demeure, {nb_suspensions} suspension(s)."
        ))
