"""Journalisation des actions cles (connexions, decisions, gestion des
comptes, imports...), consultable par les administrateurs/superviseurs."""


def _ip_depuis_requete(request):
    """L'IP reelle du client passe par le reverse proxy (X-Forwarded-For) ;
    a defaut, on retombe sur l'adresse de connexion directe."""
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def journaliser(type_action, description=None, utilisateur=None, request=None, details=None):
    from apurement.models import JournalEvenement

    JournalEvenement.objects.create(
        type_action=type_action,
        description=description,
        utilisateur=utilisateur,
        role_acteur=getattr(utilisateur, "role", None),
        ip_source=_ip_depuis_requete(request) if request is not None else None,
        details=details,
    )
