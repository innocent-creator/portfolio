"""Filtres du site public : mise en forme des textes saisis dans l'admin et images Cloudinary."""
import re

from django import template
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe

register = template.Library()

_EMPHASIS = re.compile(r'\*(.+?)\*')
_CLD_MARKER = '/image/upload/'


@register.filter(needs_autoescape=True)
def emphasis(value, autoescape=True):
    """« Des *résultats* » → « Des <em>résultats</em> ». Le texte est échappé avant."""
    if not value:
        return ''
    text = conditional_escape(value) if autoescape else value
    return mark_safe(_EMPHASIS.sub(r'<em>\1</em>', str(text)))


@register.filter
def code_lines(value):
    """Découpe un extrait de code en lignes ; les décorateurs/commentaires sont atténués."""
    lines = []
    for raw in (value or '').splitlines():
        stripped = raw.lstrip()
        lines.append({
            'text': stripped,
            'indent': min((len(raw) - len(stripped)) // 4, 3),
            'muted': stripped.startswith(('@', '#', '//', '--')),
        })
    return lines


def cld_transform(url, transform):
    """Ajoute une transformation Cloudinary à une URL ; autre URL : inchangée."""
    if not url or _CLD_MARKER not in url:
        return url
    return url.replace(_CLD_MARKER, f'{_CLD_MARKER}{transform}/', 1)


_cld = cld_transform


def _url(image):
    try:
        return image.url if image else ''
    except ValueError:
        return ''


@register.simple_tag
def img_src(image, width):
    """URL Cloudinary redimensionnée (largeur max, format et qualité auto).
    Hors Cloudinary (stockage local) : URL d'origine. Le recadrage est fait en CSS."""
    return _cld(_url(image), f'w_{width},c_limit,f_auto,q_auto')


@register.simple_tag
def img_srcset(image, widths):
    """srcset Cloudinary, ex. {% img_srcset photo "400,800,1200" %}."""
    url = _url(image)
    if not url or _CLD_MARKER not in url:
        return ''
    return ', '.join(f'{img_src(image, int(w))} {w}w' for w in str(widths).split(','))


@register.simple_tag(takes_context=True)
def absolute_url(context, url):
    """URL absolue sur le domaine principal (SITE_URL) s'il est défini, sinon sur l'hôte demandé."""
    from django.conf import settings
    request = context.get('request')
    if not url or url.startswith(('http://', 'https://')):
        return url or ''
    if settings.SITE_URL:
        return settings.SITE_URL + url
    return request.build_absolute_uri(url) if request else url


_ASSET_VERSIONS = {}


@register.simple_tag
def asset(path):
    """URL statique suivie de « ?v=<empreinte du contenu> ».

    L'URL change dès que le fichier change : le navigateur ne peut plus garder une
    ancienne feuille de style avec un HTML récent. Empreinte recalculée à chaque
    requête en DEBUG, mise en cache sinon.
    """
    from hashlib import md5

    from django.conf import settings
    from django.contrib.staticfiles import finders
    from django.templatetags.static import static

    version = None if settings.DEBUG else _ASSET_VERSIONS.get(path)
    if version is None:
        found = finders.find(path)
        try:
            with open(found, 'rb') as fh:
                version = md5(fh.read(), usedforsecurity=False).hexdigest()[:10]
        except (TypeError, OSError):
            version = ''
        _ASSET_VERSIONS[path] = version
    url = static(path)
    return f'{url}?v={version}' if version else url


@register.filter
def date_fr(value):
    """date → « 1er août 2025 » (le 1er du mois en ordinal, le reste en cardinal)."""
    if not value:
        return ''
    from django.utils.dateformat import format as date_format
    jour = '1er' if value.day == 1 else str(value.day)
    return f'{jour} {date_format(value, "F Y")}'
