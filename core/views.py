import json
import logging
import re
from datetime import timedelta
from html import escape
from urllib.parse import urlsplit

import requests as http_requests
from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import number_format
from django.views.decorators.cache import cache_control, never_cache
from django.views.decorators.http import require_GET
from django.utils.translation import get_language, get_language_from_request, gettext as _, gettext_lazy
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import seo
from .forms import ContactForm
from .models import (CVDownload, ContactMessage, LegalPage, MethodStep, Project, Service, SiteConfig, Skill,
                     Testimonial, service_title_q)

logger = logging.getLogger(__name__)


# ── Email de notification ─────────────────────────────────────────────
def _build_email_bodies(nom, email, budget, message, sujet=''):
    rows = [('Nom', nom), ('Email', email)]
    if sujet:
        rows.append(('Sujet', sujet))
    if budget:
        rows.append(('Budget', budget))

    text_body = '\n'.join(
        ['Nouveau message — Portfolio', '']
        + [f'{label:<8}: {value}' for label, value in rows]
        + ['', 'Message :', message, '', f'Répondre à : {email}']
    )

    rows_html = ''.join(
        f'<tr><td class="label">{escape(label)}</td><td>{escape(value)}</td></tr>' for label, value in rows
    )
    html_body = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"/>
<style>
  body{{font-family:Inter,Arial,sans-serif;background:#fafafb;margin:0;padding:24px;color:#17191c}}
  .card{{background:#fff;border:1px solid #ececee;border-radius:24px;max-width:600px;margin:0 auto;overflow:hidden}}
  .header{{background:#eef1fb;color:#17191c;padding:24px 28px}}
  .header h2{{margin:0;font-family:Georgia,serif;font-weight:400;font-size:26px}}
  .body{{padding:28px}}
  table{{width:100%;border-collapse:collapse;margin-bottom:20px}}
  td{{padding:6px 4px;font-size:15px;vertical-align:top}}
  .label{{color:#555963;width:90px}}
  .message{{background:#f2f2f3;border-radius:14px;padding:16px;font-size:15px;line-height:1.6;white-space:pre-wrap}}
  .btn{{display:inline-block;margin-top:20px;padding:12px 22px;background:#17191c;color:#fff;border-radius:9999px;text-decoration:none;font-size:14px}}
</style></head>
<body><div class="card">
  <div class="header"><h2>Nouveau message — Portfolio</h2></div>
  <div class="body">
    <table>{rows_html}</table>
    <div class="message">{escape(message)}</div>
    <a href="mailto:{escape(email)}" class="btn">Répondre</a>
  </div>
</div></body></html>"""
    return text_body, html_body


def _send_contact_email(msg, recipient):
    api_key = getattr(settings, 'RESEND_API_KEY', '')
    if not api_key or not recipient:
        return
    text_body, html_body = _build_email_bodies(msg.nom, msg.email, msg.budget, msg.message, msg.sujet)
    http_requests.post(
        'https://api.resend.com/emails',
        headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
        json={
            'from': 'Portfolio Contact <onboarding@resend.dev>',
            'to': [recipient],
            'reply_to': msg.email,
            'subject': f'[Portfolio] Nouveau message de {msg.nom}' + (f' — {msg.budget}' if msg.budget else ''),
            'text': text_body,
            'html': html_body,
        },
        timeout=10,
    )


# ── Pages ─────────────────────────────────────────────────────────────
def get_site_config():
    config, _created = SiteConfig.objects.get_or_create(pk=1)
    return config


def _about_cards(config):
    """Données des cartes « À propos » : une valeur vide masque sa ligne ou sa carte."""
    counts = [
        (n, label) for n, label in (
            (config.projets_realises, config.label_projets),
            (config.clients_satisfaits, config.label_clients),
        ) if n and label
    ]
    if config.disponible:
        availability = {'titre': config.dispo_titre, 'bouton': config.dispo_bouton}
    else:
        availability = {'titre': config.indispo_titre, 'bouton': config.indispo_bouton}
    place = [
        (label, value) for label, value in (
            (gettext_lazy('Localisation'), config.localisation),
            (gettext_lazy('Fuseau'), config.fuseau_horaire),
            (gettext_lazy('Langues'), config.langues),
        ) if value
    ]
    return {
        'about_counts': counts,
        'about_availability': availability if availability['titre'] else None,
        'about_place': place,
    }


def _page_context(form=None):
    config = get_site_config()
    skills = list(Skill.objects.filter(en_bandeau=True) | Skill.objects.filter(stack_principale=True))
    projects = list(Project.objects.filter(visible=True))
    # Cartes vedettes : lavande / sombre en alternance, dans l'ordre de l'admin.
    for i, project in enumerate(p for p in projects if p.en_vedette):
        project.card_variant = 'tint' if i % 2 == 0 else 'ink'
    testimonials = list(Testimonial.objects.filter(visible=True))
    # Titre chiffré seulement à partir de 3 avis, et uniquement avec les vraies données.
    testimonials_summary = None
    if len(testimonials) >= 3:
        moyenne = sum(t.note for t in testimonials) / len(testimonials)
        # 4,7 en français, 4.7 en anglais
        testimonials_summary = {'count': len(testimonials), 'average': number_format(round(moyenne, 1), 1)}

    stats = [
        (n, label) for n, label in (
            (config.annees_experience, config.label_annees),
            (config.projets_realises, config.label_projets),
            (config.clients_satisfaits, config.label_clients),
        ) if n and label
    ]

    return {
        'config': config,
        'cv': config.cv_download(),  # langue active ; None = boutons « CV » masqués
        'home_url': '',  # préfixe des ancres du menu : /fr/ ou /en/ hors de la page d'accueil
        'stats': stats,
        **_about_cards(config),
        'marquee_skills': [s for s in skills if s.en_bandeau],
        'stack_skills': [s for s in skills if s.stack_principale],
        'services': Service.objects.filter(visible=True),
        'featured_projects': [p for p in projects if p.en_vedette],
        'other_projects': [p for p in projects if not p.en_vedette],
        'has_projects': bool(projects),
        'projects': projects,
        # Carrousel infini à partir de 3 projets ; en dessous, grille classique.
        'projects_loop': len(projects) >= 3,
        'steps': MethodStep.objects.filter(visible=True),
        'testimonials': testimonials,
        'testimonials_summary': testimonials_summary,
        'form': form or ContactForm(),
        'legal_links': _legal_links(),
    }


LEGAL_LINK_LABELS = {
    LegalPage.PRIVACY: gettext_lazy('Confidentialité'),
    LegalPage.TERMS: gettext_lazy('Conditions'),
    LegalPage.LEGAL_NOTICE: gettext_lazy('Mentions légales'),
}


def _legal_links():
    """Pages légales publiées, pour le pied de page et le formulaire : {kind: (libellé, url)}."""
    published = LegalPage.objects.filter(is_published=True).values_list('kind', flat=True)
    return {kind: (LEGAL_LINK_LABELS[kind], reverse(LegalPage.URL_NAMES[kind]))
            for kind in LEGAL_LINK_LABELS if kind in set(published)}


def _home_seo(request, context):
    config = context['config']
    meta = seo.page_meta(request, config, path=reverse('index'))
    meta['json_ld'] = seo.json_ld(seo.home_graph(request, config, context['stack_skills'] or context['marquee_skills'],
                                                 context['services']))
    return meta


def index(request):
    # « En discuter » sur une carte Service : ?service=<titre> pré-remplit le sujet.
    service = request.GET.get('service', '').strip()
    form = None
    if service and Service.objects.filter(visible=True).filter(service_title_q(service)).exists():
        form = ContactForm(initial={'sujet': service})
    context = _page_context(form)
    context['seo'] = _home_seo(request, context)
    return render(request, 'core/index.html', context)


def project_detail(request, slug):
    project = get_object_or_404(Project, slug=slug, visible=True)
    if not project.has_page:
        raise Http404
    context = _page_context()
    config = context['config']
    images = list(project.captures.all())
    projects = [p for p in context['projects'] if p.has_page]
    i = next((n for n, p in enumerate(projects) if p.pk == project.pk), 0)
    meta = seo.page_meta(request, config, title=f'{project.titre} — {config.nom_complet}',
                         description=project.seo_description, image=project.image or (images[0].image if images else None),
                         og_type='article', path=project.get_absolute_url())
    meta['json_ld'] = seo.json_ld(seo.project_graph(request, config, project, images))
    context.update({
        'project': project,
        'captures': images,
        'previous_project': projects[i - 1] if i > 0 else None,
        'next_project': projects[i + 1] if i + 1 < len(projects) else None,
        'home_url': reverse('index'),
        'seo': meta,
    })
    return render(request, 'core/project_detail.html', context)


def cv_redirect(request):
    """Ancienne adresse /cv/ : vers /fr/cv/ ou /en/cv/ (cookie de langue, puis navigateur)."""
    from django.utils import translation
    lang = request.GET.get('lang') or get_language_from_request(request)
    lang = lang if lang in ('fr', 'en') else 'fr'
    with translation.override(lang):
        return redirect(reverse('cv'))


_BOTS = re.compile(r'bot|crawl|spider|slurp|preview|monitor|lighthouse', re.I)


@require_GET
@never_cache
def cv(request):
    """/fr/cv/ et /en/cv/ : redirige vers le PDF de la langue de l'adresse.

    ?lang=fr|en force une langue ; sans version anglaise, la française est proposée.
    Chaque téléchargement est compté (date, langue, page d'origine), sans donnée personnelle.
    """
    config = get_site_config()
    lang = request.GET.get('lang', '')
    found = config.cv_download(lang if lang in ('fr', 'en') else None)
    if not found:
        raise Http404
    if request.method == 'GET' and not _BOTS.search(request.headers.get('User-Agent', '')):
        referer = urlsplit(request.headers.get('Referer', ''))
        CVDownload.objects.create(langue=found['lang'],
                                  referent=f'{referer.netloc}{referer.path}'[:200] if referer.netloc else '')
    url = found['file'].url
    if '://res.cloudinary.com/' in url and '/upload/' in url:
        # Cloudinary envoie le fichier en pièce jointe, sous ce nom (l'extension .pdf est ajoutée).
        attachment = found['filename'].removesuffix('.pdf')
        return redirect(url.replace('/upload/', f'/upload/fl_attachment:{attachment}/', 1))
    # Développement hors ligne (fichier dans MEDIA_ROOT) : lecture seule, aucune écriture.
    return FileResponse(found['file'].open('rb'), as_attachment=True, filename=found['filename'],
                        content_type='application/pdf')


@require_GET
@cache_control(max_age=86400, public=True)
def robots_txt(request):
    lines = [
        'User-agent: *',
        'Allow: /',
        'Disallow: /admin/',
        '',
        f'Sitemap: {seo.absolute(request, reverse("sitemap"))}',
    ]
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain; charset=utf-8')


# Durée de conservation annoncée dans la politique de confidentialité.
CONTACT_RETENTION_DAYS = 3 * 365


def purge_old_contact_messages():
    """Supprime les messages de contact reçus il y a plus de 3 ans (à chaque nouveau message)."""
    limit = timezone.now() - timedelta(days=CONTACT_RETENTION_DAYS)
    return ContactMessage.objects.filter(date__lt=limit).delete()[0]


def _wants_json(request):
    return 'application/json' in request.headers.get('Accept', '')


@require_POST
def contact(request):
    form = ContactForm(request.POST)
    success_text = _('Merci, votre message est bien parti. Je vous réponds très vite.')

    if not form.is_valid():
        if _wants_json(request):
            errors = {field: [str(e) for e in errs] for field, errs in form.errors.items()}
            return JsonResponse({
                'success': False,
                'error': _('Merci de corriger les champs indiqués.'),
                'errors': errors,
            }, status=400)
        response = render(request, 'core/index.html', _page_context(form))
        response.status_code = 400
        return response

    if not form.is_spam:
        msg = form.save()
        purge_old_contact_messages()
        try:
            _send_contact_email(msg, get_site_config().email)
        except Exception:  # l'enregistrement en base suffit, l'email est un bonus
            logger.exception('Envoi de l’email de contact impossible')

    if _wants_json(request):
        return JsonResponse({'success': True, 'message': success_text})
    messages.success(request, success_text)
    return redirect(reverse('index') + '#contact')


def custom_404(request, exception):
    config = get_site_config()
    title = _('Page introuvable')
    meta = seo.page_meta(request, config, title=f'{title} — {config.nom_complet}')
    meta['noindex'] = True
    return render(request, 'core/404.html', {'config': config, 'seo': meta}, status=404)


# ── Pages légales ─────────────────────────────────────────────────────
def render_markdown(text):
    """Markdown → HTML, avec les titres « ## » pour le sommaire : (html, [(id, titre)])."""
    import markdown
    md = markdown.Markdown(extensions=['toc', 'tables', 'sane_lists', 'nl2br'],
                           extension_configs={'toc': {'toc_depth': '2'}}, output_format='html')
    html = md.convert(text or '')
    toc = [(t['id'], t['name']) for t in md.toc_tokens if t['level'] == 2]
    return html, toc


def legal_page(request, kind):
    page = get_object_or_404(LegalPage, kind=kind, is_published=True)
    html, toc = render_markdown(page.contenu)
    context = _page_context()
    config = context['config']
    first_paragraph = re.sub(r'<[^>]+>', '', html.split('</p>', 1)[0]) if html.startswith('<p>') else ''
    meta = seo.page_meta(request, config, title=f'{page.titre} — {config.nom_complet}',
                         description=first_paragraph or page.titre, path=page.get_absolute_url())
    context.update({
        'page': page,
        'content_html': html,
        'toc': toc,
        'home_url': reverse('index'),
        'seo': meta,
    })
    return render(request, 'core/legal_page.html', context)


# ── Rapports de Content-Security-Policy ───────────────────────────────
csp_logger = logging.getLogger('core.csp')


@csrf_exempt  # envoyé par le navigateur lui-même, sans jeton
@require_POST
def csp_report(request):
    """Le navigateur signale ici ce que la CSP a bloqué (ou aurait bloqué en Report-Only).

    Une ligne par rapport dans les journaux (Vercel → Logs), sans rien enregistrer en base.
    """
    body = request.body[:8192]
    try:
        report = json.loads(body or b'{}').get('csp-report', {})
        summary = {k: report.get(k) for k in ('document-uri', 'violated-directive', 'blocked-uri')}
    except (ValueError, AttributeError):
        summary = {'raw': body[:300].decode('utf-8', 'replace')}
    csp_logger.warning('CSP : %s', summary)
    return HttpResponse(status=204)
