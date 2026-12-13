"""Un seul domaine pour Google : redirection 301 vers https://<SITE_DOMAIN>."""
import os

from django.conf import settings
from django.http import HttpResponse, HttpResponsePermanentRedirect
from django.utils.html import escape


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



# Vercel refuse toute requête de plus de 4,5 Mo (« 413 FUNCTION_PAYLOAD_TOO_LARGE », page
# brute en anglais). Sous cette limite, on répond nous-mêmes, en clair, dès 4 Mo.
MAX_REQUEST_BYTES = 4 * 1024 * 1024


class RequestTooLargeMiddleware:
    """Envoi trop lourd : page d'erreur lisible et immédiate, sans lire le corps de la requête.

    L'admin envoie normalement ses fichiers directement à Cloudinary (core/direct_upload.py) ;
    ceci ne sert que si un formulaire envoie quand même des fichiers au serveur.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            length = int(request.META.get('CONTENT_LENGTH') or 0)
        except ValueError:
            length = 0
        if length > MAX_REQUEST_BYTES:
            back = escape(request.META.get('HTTP_REFERER') or request.path)
            mo = f'{length / 1048576:.1f}'.replace('.', ',')
            html = (
                '<!doctype html><html lang="fr"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>Envoi trop lourd</title>'
                '<body style="font-family:system-ui,sans-serif;max-width:36rem;margin:3rem auto;padding:0 1rem;'
                'line-height:1.5;color:#17191c">'
                '<h1 style="font-size:1.4rem">Envoi trop lourd</h1>'
                f'<p>Ce formulaire envoie {mo} Mo de données ; le serveur accepte 4 Mo au maximum '
                'par enregistrement. Rien n’a été enregistré.</p>'
                '<p>Envoyez les fichiers un par un, ou réduisez leur taille, puis réessayez.</p>'
                f'<p><a href="{back}">← Revenir au formulaire</a></p></body></html>'
            )
            response = HttpResponse(html, status=413)
            response['Connection'] = 'close'
            return response
        return self.get_response(request)
