"""Jeu de données de démonstration pour tester le site public en local.

    python manage.py seed_demo            # jeu complet (textes de la maquette)
    python manage.py seed_demo --minimal  # cas « admin presque vide »

⚠ Remplace les compétences, projets, services, étapes, témoignages et budgets.
Refuse de tourner hors SQLite sauf avec --force.
"""
import datetime

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from core.models import (
    BudgetRange, MethodStep, Project, Service, SiteConfig, Skill, Testimonial,
)

SITE = {
    'nom_complet': 'Innocent ATCHA',
    'nom_court': 'Innocent',
    'titre': 'Développeur fullstack',
    'disponible': True,
    'texte_disponibilite': 'Disponible pour de nouveaux projets',
    'cta_nav': 'Démarrer un projet',
    'hero_titre': 'Je transforme vos idées en *produits web* qui font tourner votre business.',
    'phrase_accroche': (
        "Développeur fullstack basé au Bénin. J'accompagne startups et PME, partout dans le monde, "
        "de l'idée au déploiement avec Django, FastAPI et React."
    ),
    'hero_cta_principal': 'Voir mes projets →',
    'hero_cta_secondaire': 'Réserver un appel',
    'lien_appel': '',
    'annees_experience': 3, 'label_annees': "ans d'expérience",
    'projets_realises': 20, 'label_projets': 'projets réalisés',
    'clients_satisfaits': 15, 'label_clients': 'clients satisfaits',
    'hero_code': '@app.get("/orders")\nasync def list_orders():\n    return await repo.all()',
    'stack_titre': 'Stack principale',
    'apropos_surtitre': 'À propos',
    'apropos_titre': 'Du code, oui.',
    'apropos_titre_ligne2': 'Mais surtout des *résultats*.',
    'apropos_legende_annees': 'ans à livrer des projets web en production',
    'dispo_titre': 'Prêt pour votre prochain projet.',
    'dispo_bouton': 'Réserver un appel →',
    'indispo_titre': 'Actuellement complet',
    'indispo_bouton': 'Me laisser un message',
    'lieu_titre': 'Basé au Bénin, je travaille avec le monde',
    'bio': (
        "Je ne livre pas seulement des fonctionnalités : je cherche d'abord à comprendre votre problème "
        "métier, puis je construis l'outil le plus simple qui le résout vraiment.\n\n"
        "Plateformes e-commerce, API, tableaux de bord, outils internes : je conçois des solutions solides, "
        "rapides et faciles à faire évoluer, avec une expertise forte sur Django, FastAPI et React."
    ),
    'localisation': 'Cotonou, Bénin',
    'langues': 'Français · Anglais',
    'fuseau_horaire': 'GMT+1',
    'services_surtitre': 'Services',
    'services_titre': 'Ce que je fais *pour vous*',
    'services_lien': 'En discuter →',
    'services_intro': 'Six façons concrètes de faire avancer votre activité.',
    'projets_surtitre': 'Projets sélectionnés',
    'projets_titre': 'Des problèmes réels, *des solutions qui tournent.*',
    'methode_titre': 'Comment on travaille ensemble',
    'avis_surtitre': 'Ce qu’ils en disent',
    'avis_titre': 'Ce qu’en disent mes *clients*',
    'contact_titre': 'Un projet en tête ? *Parlons-en.*',
    'contact_texte': 'Réponse sous 24 h. Premier appel gratuit, sans engagement.',
    'email': 'contact@example.com',
    'github': 'https://github.com/',
    'linkedin': 'https://www.linkedin.com/',
    'twitter': '',
    'upwork': 'https://www.upwork.com/',
    'fiverr': '',
    'whatsapp': '',
    'footer_accroche': 'Des applications web solides pour startups et PME, conçues depuis le Bénin.',
    'footer_texte': 'Innocent ATCHA — Développeur fullstack, Bénin',
    'meta_titre': 'Innocent ATCHA — Développeur Django, FastAPI & React | Bénin',
    'seo_ville': 'Cotonou',
    'seo_pays': 'BJ',
    'malt': 'https://www.malt.fr/',
    'meta_description': (
        'Développeur fullstack basé au Bénin : applications web, API et dashboards '
        'pour startups et PME du monde entier.'
    ),
}

SKILLS = [  # nom, catégorie, bandeau, stack principale
    ('Python', 'backend', True, False), ('Django', 'backend', True, True),
    ('FastAPI', 'backend', True, True), ('React', 'frontend', True, True),
    ('PostgreSQL', 'database', True, True), ('Docker', 'devops', True, False),
    ('Tailwind', 'frontend', True, False), ('Redis', 'database', False, False),
]

SERVICES = [  # titre, description, icône
    ('Développement web sur mesure', 'Sites et applications pensés pour vos utilisateurs et vos objectifs.', 'code'),
    ('API REST & microservices', 'Des back-ends rapides et sécurisés qui connectent vos outils.', 'api'),
    ('Dashboards & analytics', 'Vos données transformées en décisions claires.', 'chart'),
    ('Applications métier', 'CRM, ERP, RH, gestion de stock adaptés à votre façon de travailler.', 'apps'),
    ('Conseil & architecture', "Les bons choix techniques avant d'écrire la première ligne.", 'compass'),
    ('Maintenance & optimisation', 'Un produit qui reste rapide, à jour et fiable dans le temps.', 'shield'),
]

# Étude de cas du 1er projet : il a sa propre page (/projets/plateforme-e-commerce-b2b/).
CASE_STUDY = {
    'probleme': "Les commandes des revendeurs arrivaient par WhatsApp et tableur : erreurs de stock, "
                "relances manuelles et 3 jours en moyenne pour confirmer une commande.",
    'solution': "Un catalogue B2B avec prix par client, panier en gros, paiement Stripe et synchronisation "
                "du stock en temps réel. Back-end Django + DRF, interface React.",
    'resultat': "Commandes confirmées en quelques minutes, zéro rupture non signalée depuis le lancement "
                "et 40 % de temps administratif en moins.",
}

PROJECTS = [  # titre, description, stack, vedette, extrait_code, étude de cas, démo, github
    ('Plateforme e-commerce B2B',
     'Catalogue, commandes en gros et paiement en ligne pour des clients professionnels.',
     'Django, DRF, React, PostgreSQL, Stripe, Redis', True, '', 'https://example.com/b2b', '', ''),
    ('API de gestion RH',
     'Gestion des employés, des congés et des rôles, sécurisée par JWT.',
     'FastAPI, PostgreSQL, SQLAlchemy, JWT, Celery, Docker', True,
     'GET /api/v1/employees?team=sales\n# 200 OK\n{ "id": 42, "name": "…", "role": "…" }',
     'https://example.com/rh', '', 'https://github.com/'),
    ('Dashboard analytics', '', 'Django, Chart.js, Celery Beat, Tailwind', False, '', '', 'https://example.com/', ''),
    ('Application de livraison', '', 'Django Channels, WebSocket, React Native', False, '', '', '', 'https://github.com/'),
    ('Portail éducatif LMS', '', 'DRF, Vue.js, PostgreSQL, AWS S3', False, '', 'https://example.com/lms', '', ''),
    ('Système de réservation', '', 'Laravel, Vue.js, MySQL, Stripe', False, '', '', '', ''),
]

STEPS = [
    ('Comprendre', 'Un appel pour cerner votre besoin, vos utilisateurs et vos priorités.'),
    ('Concevoir', 'Une proposition claire : périmètre, architecture, délais et budget.'),
    ('Développer', 'Des livraisons régulières que vous testez au fur et à mesure.'),
    ('Livrer & suivre', 'Mise en ligne, documentation et accompagnement après le lancement.'),
]

TESTIMONIALS = [  # Citations factices : à remplacer par les vraies dans l'admin.
    ('Kofi Asante', 'CEO', 'TechBenin Solutions', True,
     '[Citation de démonstration — remplacez-la par le vrai témoignage dans l’admin.]'),
    ('Fatou Diallo', 'Directrice digitale', 'AfricaTech', False, '[Citation de démonstration.]'),
    ('Emmanuel Mensah', 'CTO', 'StartupGhana', False, '[Citation de démonstration.]'),
]

BUDGETS = ['Moins de 1 000 €', '1 000 – 3 000 €', '3 000 – 8 000 €', 'Plus de 8 000 €']


class Command(BaseCommand):
    help = 'Charge un jeu de données de démonstration (ou --minimal) pour tester le site public.'

    def add_arguments(self, parser):
        parser.add_argument('--minimal', action='store_true', help='Admin presque vide.')
        parser.add_argument('--force', action='store_true', help='Autoriser hors SQLite.')

    @transaction.atomic
    def handle(self, *args, minimal=False, force=False, **options):
        if connection.vendor != 'sqlite' and not force:
            raise CommandError('Base non SQLite : ajoutez --force si vous êtes sûr (les données seront remplacées).')
        # Textes de démonstration en français : écrits dans les champs _fr, quelle que soit
        # la langue active (sinon `config.titre = …` remplirait titre_en).
        from django.utils import translation
        with translation.override('fr'):
            self._seed(minimal=minimal, **options)

    def _seed(self, *, minimal, **options):

        for model in (Skill, Project, Service, MethodStep, Testimonial, BudgetRange):
            model.objects.all().delete()

        config, _ = SiteConfig.objects.get_or_create(pk=1)
        if minimal:
            for field in SiteConfig._meta.concrete_fields:
                if field.name in ('id', 'nom_complet', 'email'):
                    continue
                if field.get_internal_type() == 'BooleanField':
                    setattr(config, field.name, False)
                elif field.get_internal_type() == 'PositiveIntegerField':
                    setattr(config, field.name, 0)
                elif field.null:
                    setattr(config, field.name, None)
                else:
                    setattr(config, field.name, '')
            config.nom_complet, config.email = 'Innocent ATCHA', 'contact@example.com'
            config.save()
            Project.objects.create(titre='Projet seul', description='', stack='Django', ordre=1)
            if options['verbosity']:
                self.stdout.write(self.style.SUCCESS('Jeu minimal chargé.'))
            return

        for field, value in SITE.items():
            setattr(config, field, value)
        config.save()

        Skill.objects.bulk_create(
            Skill(nom=n, categorie=c, pourcentage=80, en_bandeau=b, stack_principale=s, ordre=i)
            for i, (n, c, b, s) in enumerate(SKILLS, 1)
        )
        Service.objects.bulk_create(
            Service(titre=t, description=d, icone=icon, ordre=i) for i, (t, d, icon) in enumerate(SERVICES, 1)
        )
        for i, (titre, desc, stack, vedette, code, cas, demo, gh) in enumerate(PROJECTS, 1):
            Project.objects.create(
                titre=titre, description=desc, stack=stack, en_vedette=vedette, extrait_code=code,
                lien_etude_de_cas=cas, lien_demo=demo, lien_github=gh, ordre=i,
                **(CASE_STUDY if i == 1 else {}),
            )
        MethodStep.objects.bulk_create(MethodStep(titre=t, texte=x, ordre=i) for i, (t, x) in enumerate(STEPS, 1))
        for i, (nom, poste, ent, vedette, texte) in enumerate(TESTIMONIALS, 1):
            Testimonial.objects.create(
                nom_client=nom, poste=poste, entreprise=ent, en_vedette=vedette, texte=texte, ordre=i,
                company_url='https://example.com/' if i == 1 else '',
                project=Project.objects.filter(en_vedette=True).first() if i == 1 else None,
                note=5 if i != 3 else 4, date=datetime.date(2025, 8, i), is_loyal_client=(i == 1),
            )
        BudgetRange.objects.bulk_create(BudgetRange(libelle=b, ordre=i) for i, b in enumerate(BUDGETS, 1))
        if options['verbosity']:
            self.stdout.write(self.style.SUCCESS('Jeu de démonstration complet chargé.'))
