"""Première version des pages légales (core/legal_defaults/*.md) et liens passés en https://.

Pages : créées seulement si elles n'existent pas (un texte déjà modifié dans l'admin n'est
jamais écrasé). Liens : « http:// » remplacé par « https:// » dans les champs URL.
"""
from pathlib import Path

from django.db import migrations

DEFAULTS = Path(__file__).resolve().parent.parent / 'legal_defaults'
TITLES = {
    'privacy': ('Politique de confidentialité', 'Privacy policy'),
    'terms': ('Conditions générales d’utilisation', 'Terms of use'),
    'legal': ('Mentions légales', 'Legal notice'),
}
URL_FIELDS = {
    'SiteConfig': ('github', 'linkedin', 'twitter', 'lien_appel', 'whatsapp', 'upwork', 'malt', 'fiverr'),
    'Project': ('lien_github', 'lien_demo', 'lien_etude_de_cas'),
    'Testimonial': ('company_url',),
}


def _read(kind, lang):
    path = DEFAULTS / f'{kind}.{lang}.md'
    return path.read_text(encoding='utf-8').strip() if path.exists() else ''


def forwards(apps, schema_editor):
    LegalPage = apps.get_model('core', 'LegalPage')
    for kind, (title_fr, title_en) in TITLES.items():
        if LegalPage.objects.filter(kind=kind).exists():
            continue
        fr, en = _read(kind, 'fr'), _read(kind, 'en')
        LegalPage.objects.create(kind=kind, titre=title_fr, titre_fr=title_fr, titre_en=title_en,
                                 contenu=fr, contenu_fr=fr, contenu_en=en)

    for model_name, fields in URL_FIELDS.items():
        Model = apps.get_model('core', model_name)
        for obj in Model.objects.all():
            changed = [f for f in fields if (getattr(obj, f) or '').lower().startswith('http://')]
            for f in changed:
                setattr(obj, f, 'https://' + getattr(obj, f)[len('http://'):])
            if changed:
                obj.save(update_fields=changed)


class Migration(migrations.Migration):
    dependencies = [('core', '0016_legal_pages_https_links')]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
