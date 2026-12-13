"""Contrôles « manage.py check » propres au site."""
from django.conf import settings
from django.core.checks import Error, Tags, register


@register(Tags.files, deploy=True)
def cloudinary_configured(app_configs, **kwargs):
    """Production sans identifiants Cloudinary : tout envoi de fichier depuis l'admin échouerait.

    Signalé par « manage.py check --deploy » seulement, pour ne bloquer aucune autre commande
    (migrate…) lancée avec DEBUG=False.
    """
    if settings.DEBUG or getattr(settings, 'USE_CLOUDINARY', False):
        return []
    return [Error(
        'Identifiants Cloudinary manquants : les fichiers envoyés depuis l’admin ne peuvent pas être '
        'enregistrés (le disque de Vercel est en lecture seule).',
        hint='Définissez CLOUDINARY_URL (cloudinary://<api_key>:<api_secret>@<cloud_name>) ou '
             'CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY et CLOUDINARY_API_SECRET dans les variables '
             'd’environnement.',
        id='core.E001',
    )]
