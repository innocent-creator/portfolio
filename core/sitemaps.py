"""/sitemap.xml : la page d'accueil et chaque projet qui a sa propre page."""
from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Project


class _CanonicalSitemap(Sitemap):
    """URL sur le domaine principal (SITE_DOMAIN) dès qu'il est défini."""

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


SITEMAPS = {'home': HomeSitemap, 'projects': ProjectSitemap}
