"""Variables disponibles dans tous les gabarits (sans requête en base)."""
from django.conf import settings
from django.urls import NoReverseMatch, reverse


def site_extras(request):
    try:
        privacy_url = reverse('legal_privacy')
    except NoReverseMatch:
        privacy_url = ''
    return {
        # Nonce CSP de la requête : <script nonce="{{ csp_nonce }}"> pour un script en ligne.
        'csp_nonce': getattr(request, 'csp_nonce', ''),
        # Catégories de cookies non essentielles actives (vide : bandeau jamais affiché).
        'consent_categories': settings.COOKIE_CONSENT_CATEGORIES,
        'consent_max_age_days': settings.COOKIE_CONSENT_MAX_AGE_DAYS,
        'privacy_url': privacy_url,
    }
