import logging
from html import escape

import requests as http_requests
from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import ContactForm
from .models import MethodStep, Project, Service, SiteConfig, Skill, Testimonial

logger = logging.getLogger(__name__)


# ── Email de notification ─────────────────────────────────────────────
def _build_email_bodies(nom, email, budget, message):
    rows = [('Nom', nom), ('Email', email)]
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
    text_body, html_body = _build_email_bodies(msg.nom, msg.email, msg.budget, msg.message)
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


def _page_context(form=None):
    config = get_site_config()
    skills = list(Skill.objects.filter(en_bandeau=True) | Skill.objects.filter(stack_principale=True))
    projects = list(Project.objects.filter(visible=True))
    # Cartes vedettes : lavande / sombre en alternance, dans l'ordre de l'admin.
    for i, project in enumerate(p for p in projects if p.en_vedette):
        project.card_variant = 'tint' if i % 2 == 0 else 'ink'
    testimonials = list(Testimonial.objects.filter(visible=True).select_related('project'))
    featured_testimonial = next((t for t in testimonials if t.en_vedette), testimonials[0] if testimonials else None)
    other_testimonials = [t for t in testimonials if t is not featured_testimonial]
    # Mise en page selon le nombre d'avis : 1 = carte centrée, 2 = deux colonnes,
    # 3+ = vedette à gauche sur 2 rangées, 2 avis empilés à droite, le reste dessous.
    testimonials_layout = {0: '', 1: 'one', 2: 'two'}.get(len(testimonials), 'three')

    stats = [
        (n, label) for n, label in (
            (config.annees_experience, config.label_annees),
            (config.projets_realises, config.label_projets),
            (config.clients_satisfaits, config.label_clients),
        ) if n and label
    ]

    return {
        'config': config,
        'stats': stats,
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
        'featured_testimonial': featured_testimonial,
        'testimonials_layout': testimonials_layout,
        'side_testimonials': other_testimonials[:2],
        'more_testimonials': other_testimonials[2:],
        'form': form or ContactForm(),
    }


def index(request):
    return render(request, 'core/index.html', _page_context())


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
        try:
            _send_contact_email(msg, get_site_config().email)
        except Exception:  # l'enregistrement en base suffit, l'email est un bonus
            logger.exception('Envoi de l’email de contact impossible')

    if _wants_json(request):
        return JsonResponse({'success': True, 'message': success_text})
    messages.success(request, success_text)
    return redirect('/#contact')


def custom_404(request, exception):
    return render(request, 'core/404.html', {'config': get_site_config()}, status=404)
