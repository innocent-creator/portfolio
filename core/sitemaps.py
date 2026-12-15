"""/sitemap.xml : l'accueil, le CV (s'il est chargé), chaque projet qui a sa propre page et les pages légales publiées."""
from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import LegalPage, Project, SiteConfig


class _CanonicalSitemap(Sitemap):
    """URL sur le domaine principal (SITE_DOMAIN) dès qu'il est défini.

    Chaque page est listée en français et en anglais (/fr/…, /en/…), avec ses versions
    alternatives (xhtml:link hreflang) et x-default = la version française.
    """
    i18n = True
    alternates = True
    x_default = True

    def _urls(self, page, protocol, domain):
        # Django retire le préfixe de langue de x-default (« / ») ; ici le français a son
        # préfixe (prefix_default_language=True) : x-default = la version /fr/, comme dans <head>.
        urls = super()._urls(page, protocol, domain)
        for url in urls:
            french = next((a['location'] for a in url.get('alternates', []) if a['lang_code'] == settings.LANGUAGE_CODE), None)
            for alternate in url.get('alternates', []):
                if alternate['lang_code'] == 'x-default' and french:
                    alternate['location'] = french
        return urls

    @property
    def protocol(self):
        return 'https' if settings.SITE_DOMAIN else None

    def get_domain(self, site=None):
        return settings.SITE_DOMAIN or super().get_domain(site)


class HomeSitemap(_CanonicalSitemap):
    changefreq = 'monthly'
    priority = 1.0

    def items(self):
        return ['index']

    def location(self, item):
        return reverse(item)

    def lastmod(self, item):
        latest = Project.objects.filter(visible=True).order_by('-date_maj').values_list('date_maj', flat=True).first()
        return latest


class ProjectSitemap(_CanonicalSitemap):
    changefreq = 'monthly'
    priority = 0.8

    def items(self):
        return [p for p in Project.objects.filter(visible=True) if p.has_page]

    def lastmod(self, project):
        return project.date_maj


class CVSitemap(_CanonicalSitemap):
    changefreq = 'monthly'
    priority = 0.6

    def items(self):
        config = SiteConfig.objects.first()
        return [config] if config and config.cv_fr else []

    def location(self, config):
        return reverse('cv')

    def lastmod(self, config):
        return config.cv_updated_at


class LegalSitemap(_CanonicalSitemap):
    changefreq = 'yearly'
    priority = 0.3

    def items(self):
        return list(LegalPage.objects.filter(is_published=True))

    def lastmod(self, page):
        return page.mis_a_jour


SITEMAPS = {'home': HomeSitemap, 'cv': CVSitemap, 'projects': ProjectSitemap, 'legal': LegalSitemap}
