"""Un seul domaine pour Google : redirection 301 vers https://<SITE_DOMAIN>."""
import os

from django.conf import settings
from django.http import HttpResponsePermanentRedirect


class CanonicalDomainMiddleware:
    """Redirige www.<domaine> et l'URL *.vercel.app de production vers le domaine principal.

    Inactif tant que SITE_DOMAIN est vide. Les déploiements de prévisualisation Vercel
    (VERCEL_ENV=preview) ne sont pas redirigés, mais marqués « noindex » pour que Google
    n'indexe jamais deux copies du site.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        domain = settings.SITE_DOMAIN
        if not domain:
            return self.get_response(request)
        host = request.META.get('HTTP_HOST', '').split(':')[0].lower()
        is_vercel = host.endswith('.vercel.app')
        production = os.environ.get('VERCEL_ENV', 'production') == 'production'
        if host == f'www.{domain}' or (is_vercel and production):
            return HttpResponsePermanentRedirect(settings.SITE_URL + request.get_full_path())
        response = self.get_response(request)
        if host != domain:
            response['X-Robots-Tag'] = 'noindex'
        return response


class RememberLanguageMiddleware:
    """Mémorise la langue de la dernière page vue (cookie django_language).

    « / » et « /cv/ » s'en servent pour rediriger vers /fr/ ou /en/ (le cookie passe avant
    l'en-tête Accept-Language du navigateur). Le cookie n'est envoyé que s'il change.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        from django.conf import settings
        from django.utils.translation import get_language_from_path
        lang = get_language_from_path(request.path_info)
        if (lang and response.status_code == 200
                and request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME) != lang):
            response.set_cookie(
                settings.LANGUAGE_COOKIE_NAME, lang,
                max_age=settings.LANGUAGE_COOKIE_AGE, path=settings.LANGUAGE_COOKIE_PATH,
                samesite=settings.LANGUAGE_COOKIE_SAMESITE, secure=request.is_secure() or None,
            )
        return response


class AdminInFrenchMiddleware:
    """L'admin reste en français, quelle que soit la langue choisie sur le site (cookie).

    À placer après LocaleMiddleware, qui activerait sinon l'anglais pour /admin/ après une
    visite sur /en/. Les champs traduits restent éditables séparément (onglets FR / EN).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.conf import settings
        from django.utils import translation
        if request.path_info.startswith('/admin/'):
            translation.activate(settings.LANGUAGE_CODE)
            request.LANGUAGE_CODE = settings.LANGUAGE_CODE
        return self.get_response(request)

