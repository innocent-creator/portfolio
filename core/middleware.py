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
