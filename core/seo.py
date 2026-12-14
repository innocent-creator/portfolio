"""Balises SEO et données structurées (JSON-LD) du site public.

Tout le texte vient de l'admin (SiteConfig, Service, Skill, Project). Les URL absolues
utilisent le domaine principal (settings.SITE_URL) dès qu'il est défini, sinon l'hôte
de la requête.
"""
import json
import mimetypes
from urllib.parse import urlsplit

from django.conf import settings
from django.templatetags.static import static
from django.utils.safestring import mark_safe

from .models import SEO_DESCRIPTION_MAX, SEO_TITLE_MAX
from .templatetags.site_extras import cld_transform

OG_WIDTH, OG_HEIGHT = 1200, 630


def absolute(request, path):
    """URL absolue d'un chemin (« /projets/x/ ») ou URL déjà complète (Cloudinary)."""
    if not path:
        return ''
    if path.startswith(('http://', 'https://')):
        return path
    if settings.SITE_URL:
        return settings.SITE_URL + path
    return request.build_absolute_uri(path) if request else path


def _clip(text, limit):
    text = ' '.join((text or '').split())
    return text if len(text) <= limit else text[:limit - 1].rsplit(' ', 1)[0] + '…'


def default_title(config):
    return config.meta_titre or _clip(' — '.join(filter(None, [config.nom_complet, config.titre])), SEO_TITLE_MAX)


def og_image(request, config, image=None, fmt='f_auto'):
    """Image de partage 1200×630 : image donnée, sinon celle de l'admin, sinon l'image par défaut.

    fmt='f_jpg' pour og:image / twitter:image : certains robots de partage ne lisent pas le WebP/AVIF de f_auto.
    """
    image = image or config.og_image
    url = ''
    if image:
        try:
            url = image.url
        except ValueError:
            url = ''
    if url:
        # Cloudinary recadre en 1200×630 ; en stockage local, l'image d'origine.
        return absolute(request, cld_transform(url, f'w_{OG_WIDTH},h_{OG_HEIGHT},c_fill,g_auto,{fmt},q_auto'))
    return absolute(request, static('img/og-image.png'))


def image_mime(url):
    """Type MIME de l'image de partage : JPEG pour Cloudinary (f_jpg), sinon d'après l'extension."""
    if '/f_jpg,' in url or ',f_jpg,' in url:
        return 'image/jpeg'
    return mimetypes.guess_type(urlsplit(url).path)[0] or ''


def hreflang_links(request, path):
    """Balises hreflang, uniquement quand plusieurs langues sont publiées (SEO_LANGUAGES=fr,en)."""
    langs = [lang.strip() for lang in settings.SEO_LANGUAGES if lang.strip()]
    if len(langs) < 2:
        return []
    default = langs[0]
    links = [(lang, absolute(request, path if lang == default else f'/{lang}{path}')) for lang in langs]
    return links + [('x-default', absolute(request, path))]


def page_meta(request, config, *, title=None, description=None, image=None, og_type='website', path=None):
    path = path or request.path
    return {
        'title': _clip(title, SEO_TITLE_MAX) if title else default_title(config),
        'description': _clip(description or config.meta_description or config.phrase_accroche, SEO_DESCRIPTION_MAX),
        'canonical': absolute(request, path),
        'image': (share_image := og_image(request, config, image, fmt='f_jpg')),
        'image_type': image_mime(share_image),
        'image_alt': ' — '.join(filter(None, [config.nom_complet, config.titre])),
        'og_type': og_type,
        'hreflang': hreflang_links(request, path),
    }


def _person(request, config, skills):
    home = absolute(request, '/')
    same_as = [u for u in (config.github, config.linkedin, config.malt, config.upwork, config.fiverr, config.twitter) if u]
    person = {
        '@type': 'Person',
        '@id': f'{home}#person',
        'name': config.nom_complet,
        'url': home,
        'jobTitle': config.titre or None,
        'description': _clip(config.phrase_accroche, 300) or None,
        'image': absolute(request, _url(config.photo)) or None,
        'email': f'mailto:{config.email}' if config.email else None,
        'sameAs': same_as or None,
        'knowsAbout': [s.nom for s in skills] or None,
        'address': _address(config),
    }
    return _clean(person)


def _address(config):
    if not config.seo_pays:
        return None
    return _clean({'@type': 'PostalAddress', 'addressLocality': config.seo_ville or None,
                   'addressCountry': config.seo_pays.upper()})


def _url(image):
    try:
        return image.url if image else ''
    except ValueError:
        return ''


def _clean(data):
    return {k: v for k, v in data.items() if v not in (None, '', [])}


def home_graph(request, config, skills, services):
    home = absolute(request, '/')
    business = _clean({
        '@type': 'ProfessionalService',
        '@id': f'{home}#service',
        'name': ' — '.join(filter(None, [config.nom_complet, config.titre])),
        'url': home,
        'description': _clip(config.meta_description or config.phrase_accroche, 300) or None,
        'image': og_image(request, config),
        'email': config.email or None,
        'areaServed': 'Worldwide',
        'address': _address(config),
        'founder': {'@id': f'{home}#person'},
        'hasOfferCatalog': _clean({
            '@type': 'OfferCatalog',
            'name': config.services_titre.replace('*', '') if config.services_titre else 'Services',
            'itemListElement': [
                {'@type': 'Offer', 'itemOffered': _clean({'@type': 'Service', 'name': s.titre,
                                                          'description': s.description or None})}
                for s in services
            ] or None,
        }) if services else None,
    })
    website = {'@type': 'WebSite', '@id': f'{home}#website', 'url': home, 'name': config.nom_complet,
               'inLanguage': 'fr', 'publisher': {'@id': f'{home}#person'}}
    return [_person(request, config, skills), business, website]


def project_graph(request, config, project, images):
    home = absolute(request, '/')
    url = absolute(request, project.get_absolute_url())
    work = _clean({
        '@type': 'CreativeWork',
        '@id': f'{url}#projet',
        'name': project.titre,
        'url': url,
        'description': project.seo_description,
        'image': [absolute(request, _url(i.image)) for i in images if _url(i.image)] or None,
        'keywords': ', '.join(project.get_stack_list()) or None,
        'creator': {'@id': f'{home}#person'},
        'dateModified': project.date_maj.isoformat() if project.date_maj else None,
    })
    breadcrumb = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': config.nom_complet, 'item': home},
        {'@type': 'ListItem', 'position': 2, 'name': 'Projets', 'item': f'{home}#work'},
        {'@type': 'ListItem', 'position': 3, 'name': project.titre, 'item': url},
    ]}
    return [_person(request, config, []), work, breadcrumb]


def json_ld(graph):
    """<script type="application/ld+json"> sûr : « < » échappé pour ne jamais fermer la balise."""
    data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, indent=None)
    data = data.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return mark_safe(f'<script type="application/ld+json">{data}</script>')
