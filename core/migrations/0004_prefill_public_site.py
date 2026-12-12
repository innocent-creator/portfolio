"""Pré-remplit les nouveaux champs avec les textes de la maquette validée.

Ne touche qu'aux champs vides : le contenu déjà saisi dans l'admin est conservé.
Tout reste modifiable ensuite depuis l'admin.
"""
from django.db import migrations

SITE_TEXTS = {
    'nom_court': 'Innocent',
    'cta_nav': 'Démarrer un projet',
    'texte_disponibilite': 'Disponible pour de nouveaux projets',
    'hero_titre': 'Je transforme vos idées en *produits web* qui font tourner votre business.',
    'hero_cta_principal': 'Voir mes projets →',
    'hero_cta_secondaire': 'Réserver un appel',
    'label_annees': "ans d'expérience",
    'label_projets': 'projets réalisés',
    'label_clients': 'clients satisfaits',
    'hero_code': '@app.get("/orders")\nasync def list_orders():\n    return await repo.all()',
    'stack_titre': 'Stack principale',
    'apropos_surtitre': 'À propos',
    'apropos_titre': 'Du code, oui. Mais surtout des *résultats*.',
    'services_titre': 'Ce que je fais pour vous',
    'services_intro': 'Six façons concrètes de faire avancer votre activité.',
    'projets_surtitre': 'Projets sélectionnés',
    'projets_titre': 'Des problèmes réels, *des solutions qui tournent.*',
    'methode_titre': 'Comment on travaille ensemble',
    'contact_titre': 'Un projet en tête ? *Parlons-en.*',
    'contact_texte': 'Réponse sous 24 h. Premier appel gratuit, sans engagement.',
    'footer_texte': '© Innocent ATCHA — Développeur fullstack, Bénin',
    'meta_description': (
        'Développeur fullstack Django, FastAPI et React basé au Bénin. '
        'Applications web, API et dashboards pour startups et PME du monde entier.'
    ),
}

STEPS = [
    ('Comprendre', 'Un appel pour cerner votre besoin, vos utilisateurs et vos priorités.'),
    ('Concevoir', 'Une proposition claire : périmètre, architecture, délais et budget.'),
    ('Développer', 'Des livraisons régulières que vous testez au fur et à mesure.'),
    ('Livrer & suivre', 'Mise en ligne, documentation et accompagnement après le lancement.'),
]

MARQUEE = ['python', 'django', 'fastapi', 'react', 'postgresql', 'docker', 'tailwind css', 'tailwind']
STACK = ['django', 'fastapi', 'react', 'postgresql']


def forwards(apps, schema_editor):
    SiteConfig = apps.get_model('core', 'SiteConfig')
    MethodStep = apps.get_model('core', 'MethodStep')
    Skill = apps.get_model('core', 'Skill')

    for config in SiteConfig.objects.all():
        changed = [f for f, v in SITE_TEXTS.items() if not getattr(config, f)]
        for f in changed:
            setattr(config, f, SITE_TEXTS[f])
        if changed:
            config.save(update_fields=changed)

    if not MethodStep.objects.exists():
        MethodStep.objects.bulk_create(
            MethodStep(titre=t, texte=x, ordre=i) for i, (t, x) in enumerate(STEPS, start=1)
        )

    if not Skill.objects.filter(en_bandeau=True).exists():
        for skill in Skill.objects.all():
            if skill.nom.strip().lower() in MARQUEE:
                skill.en_bandeau = True
                skill.save(update_fields=['en_bandeau'])
    if not Skill.objects.filter(stack_principale=True).exists():
        for skill in Skill.objects.all():
            if skill.nom.strip().lower() in STACK:
                skill.stack_principale = True
                skill.save(update_fields=['stack_principale'])


class Migration(migrations.Migration):
    dependencies = [('core', '0003_public_site_fields')]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
