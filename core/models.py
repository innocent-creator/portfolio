from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class SiteConfig(models.Model):
    nom_complet = models.CharField(max_length=100, default='Innocent ATCHA')
    titre = models.CharField(max_length=150, default='Développeur Web Fullstack')
    phrase_accroche = models.TextField(default="Je construis des applications web performantes et élégantes.")
    bio = models.TextField(default='Passionné par le développement web, je crée des solutions digitales sur mesure depuis le Bénin.')
    localisation = models.CharField(max_length=100, default='Cotonou, Bénin 🇧🇯')
    langues = models.CharField(max_length=200, default='Français, Anglais')
    fuseau_horaire = models.CharField('Fuseau horaire', max_length=40, blank=True, help_text='Ex. « GMT+1 ». Vide = ligne masquée.')
    photo = models.ImageField(upload_to='profile/', blank=True, null=True)
    email = models.EmailField(default='innocentatcha32@gmail.com')
    github = models.URLField(blank=True, default='https://github.com')
    linkedin = models.URLField(blank=True, default='https://linkedin.com')
    twitter = models.URLField(blank=True)
    cv = models.FileField(upload_to='cv/', blank=True, null=True)
    annees_experience = models.PositiveIntegerField(default=3)
    projets_realises = models.PositiveIntegerField(default=20)
    clients_satisfaits = models.PositiveIntegerField(default=15)

    # ── Identité & navigation ──
    nom_court = models.CharField('Logo (nom court)', max_length=40, blank=True,
                                 help_text='Texte du logo, ex. « Innocent ». Le point est ajouté automatiquement.')
    cta_nav = models.CharField('Bouton de la navigation', max_length=60, blank=True,
                               help_text='Ex. « Démarrer un projet ». Vide = bouton masqué.')
    disponible = models.BooleanField('Disponible pour de nouveaux projets', default=True)
    texte_disponibilite = models.CharField('Texte du badge de disponibilité', max_length=120, blank=True)

    # ── Hero ──
    hero_titre = models.CharField('Grand titre', max_length=200, blank=True,
                                  help_text='Entourez un mot d’astérisques pour le mettre en italique : *produits web*.')
    hero_cta_principal = models.CharField('Bouton principal', max_length=60, blank=True,
                                          help_text='Mène à la section Projets. Ex. « Voir mes projets → ».')
    hero_cta_secondaire = models.CharField('Bouton secondaire', max_length=60, blank=True,
                                           help_text='Ex. « Réserver un appel ».')
    lien_appel = models.URLField('Lien du bouton secondaire', blank=True,
                                 help_text='Ex. lien Calendly. Vide = mène au formulaire de contact.')
    label_annees = models.CharField('Libellé — années', max_length=60, blank=True, help_text='Ex. « ans d’expérience »')
    label_projets = models.CharField('Libellé — projets', max_length=60, blank=True, help_text='Ex. « projets réalisés »')
    label_clients = models.CharField('Libellé — clients', max_length=60, blank=True, help_text='Ex. « clients satisfaits »')
    photo_alt = models.CharField('Texte alternatif de la photo', max_length=150, blank=True)
    hero_code = models.TextField('Extrait de code (carte flottante)', blank=True,
                                 help_text='Quelques lignes. Vide = carte masquée.')
    stack_titre = models.CharField('Titre de la carte « Stack »', max_length=60, blank=True,
                                   help_text='Les technologies viennent des compétences cochées « Stack principale ».')

    # ── Sections ──
    apropos_surtitre = models.CharField('À propos — surtitre', max_length=60, blank=True)
    apropos_titre = models.CharField('À propos — titre, ligne 1', max_length=200, blank=True,
                                     help_text='Ex. « Du code, oui. » *mot* = italique. '
                                               'Le texte de présentation vient du champ « bio ».')
    apropos_titre_ligne2 = models.CharField('À propos — titre, ligne 2', max_length=200, blank=True,
                                            help_text='Ex. « Mais surtout des *résultats*. » '
                                                      'Le mot entre astérisques passe en italique bleu.')
    apropos_legende_annees = models.CharField('Carte Expérience — légende', max_length=120, blank=True,
                                              help_text='Sous le nombre d’années. Ex. « ans à livrer des projets '
                                                        'web en production ». Vide = libellé « années » des statistiques.')
    dispo_titre = models.CharField('Carte Disponibilité — titre (disponible)', max_length=120, blank=True,
                                   help_text='Ex. « Prêt pour votre prochain projet. »')
    dispo_bouton = models.CharField('Carte Disponibilité — bouton (disponible)', max_length=60, blank=True,
                                    help_text='Mène au formulaire de contact. Ex. « Réserver un appel → »')
    indispo_titre = models.CharField('Carte Disponibilité — titre (complet)', max_length=120, blank=True,
                                     help_text='Affiché quand « Disponible » est décoché. Ex. « Actuellement complet »')
    indispo_bouton = models.CharField('Carte Disponibilité — bouton (complet)', max_length=60, blank=True,
                                      help_text='Ex. « Me laisser un message »')
    lieu_titre = models.CharField('Carte Localisation — titre', max_length=120, blank=True,
                                  help_text='Ex. « Basé au Bénin, je travaille avec le monde »')
    services_surtitre = models.CharField('Services — surtitre', max_length=60, blank=True)
    services_titre = models.CharField('Services — titre', max_length=200, blank=True, help_text='*mot* = italique.')
    services_intro = models.CharField('Services — introduction', max_length=250, blank=True)
    services_lien = models.CharField('Services — texte du lien des cartes', max_length=40, blank=True,
                                     help_text='Ex. « En discuter → ». Mène au formulaire, sujet pré-rempli. '
                                               'Vide = lien masqué.')
    projets_surtitre = models.CharField('Projets — surtitre', max_length=60, blank=True)
    projets_titre = models.CharField('Projets — titre', max_length=200, blank=True, help_text='*mot* = italique.')
    methode_titre = models.CharField('Méthode — titre', max_length=200, blank=True)
    avis_surtitre = models.CharField('Avis — surtitre', max_length=60, blank=True)
    avis_titre = models.CharField('Avis — titre', max_length=200, blank=True, help_text='*mot* = italique.')
    contact_titre = models.CharField('Contact — titre', max_length=200, blank=True, help_text='*mot* = italique.')
    contact_texte = models.CharField('Contact — texte', max_length=250, blank=True)
    whatsapp = models.URLField('Lien WhatsApp', blank=True, help_text='Ex. https://wa.me/229XXXXXXXX. Vide = masqué.')
    footer_accroche = models.CharField('Pied de page — phrase de positionnement', max_length=200, blank=True)
    footer_texte = models.CharField('Pied de page — ligne de copyright', max_length=200, blank=True,
                                    help_text='Affiché après « © année ». Ex. « Innocent ATCHA — Développeur fullstack, Bénin ». '
                                              'Vide = nom complet.')

    # ── Plateformes freelance ──
    upwork = models.URLField(blank=True)
    malt = models.URLField(blank=True)
    fiverr = models.URLField(blank=True)

    # ── SEO ──
    meta_titre = models.CharField('Titre de la page (SEO)', max_length=70, blank=True)
    meta_description = models.CharField('Meta description (SEO)', max_length=170, blank=True)
    og_image = models.ImageField('Image de partage (Open Graph)', upload_to='seo/', blank=True, null=True,
                                 help_text='1200×630 conseillé. Vide = image par défaut (logo + nom).')

    class Meta:
        verbose_name = 'Configuration du site'
        verbose_name_plural = 'Configuration du site'

    def __str__(self):
        return self.nom_complet

    def save(self, *args, **kwargs):
        if not self.pk and SiteConfig.objects.exists():
            return
        super().save(*args, **kwargs)


class Skill(models.Model):
    CATEGORY_CHOICES = [
        ('backend', 'Backend'),
        ('frontend', 'Frontend'),
        ('database', 'Base de données'),
        ('devops', 'DevOps & Outils'),
    ]
    nom = models.CharField(max_length=50)
    pourcentage = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    categorie = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='backend')
    icone = models.CharField(max_length=100, blank=True, help_text='Classe CSS ou emoji')
    ordre = models.PositiveIntegerField(default=0)
    en_bandeau = models.BooleanField('Dans le bandeau', default=False)
    stack_principale = models.BooleanField('Stack principale', default=False,
                                           help_text='Affichée dans le hero et dans la bande « Stack principale » '
                                                     'de la section À propos, dans l’ordre ci-dessus.')

    class Meta:
        ordering = ['ordre', 'nom']
        verbose_name = 'Compétence'
        verbose_name_plural = 'Compétences'

    def __str__(self):
        return f'{self.nom} ({self.pourcentage}%)'


class Project(models.Model):
    titre = models.CharField(max_length=200)
    description = models.TextField()
    image = models.ImageField(upload_to='projects/', blank=True, null=True)
    stack = models.CharField(max_length=300, help_text='Ex: Django, React, PostgreSQL')
    lien_github = models.URLField(blank=True)
    lien_demo = models.URLField(blank=True)
    ordre = models.PositiveIntegerField(default=0)
    visible = models.BooleanField(default=True)
    date_creation = models.DateField(auto_now_add=True)
    en_vedette = models.BooleanField(default=False)
    lien_etude_de_cas = models.URLField('Lien étude de cas', blank=True)
    image_alt = models.CharField('Texte alternatif de l’image', max_length=150, blank=True)
    extrait_code = models.TextField('Extrait de code (si pas d’image)', blank=True,
                                    help_text='Projet vedette sans image : rempli = illustration « code », vide = illustration « interface ».')

    class Meta:
        ordering = ['ordre', '-date_creation']
        verbose_name = 'Projet'
        verbose_name_plural = 'Projets'

    def __str__(self):
        return self.titre

    def get_stack_list(self):
        return [s.strip() for s in self.stack.split(',') if s.strip()]


SERVICE_DESCRIPTION_MAX = 110


class Service(models.Model):
    # Chaque icône est un SVG en trait : core/templates/core/partials/icons/<valeur>.html
    ICON_CHOICES = [
        ('code', 'Code — développement web'),
        ('api', 'API — back-end, connexions'),
        ('chart', 'Graphique — dashboards, analytics'),
        ('apps', 'Applications — outils métier'),
        ('compass', 'Boussole — conseil, architecture'),
        ('shield', 'Bouclier — maintenance, sécurité'),
    ]

    titre = models.CharField('Titre', max_length=100)
    # TextField : la limite est appliquée par le formulaire de l'admin, sans
    # contrainte en base (les descriptions plus longues existantes restent lisibles).
    description = models.TextField('Description courte', max_length=SERVICE_DESCRIPTION_MAX,
                                   help_text=f'1 à 2 lignes sur la carte : {SERVICE_DESCRIPTION_MAX} caractères maximum.')
    icone = models.CharField('Icône', max_length=10, choices=ICON_CHOICES, default='code')
    ordre = models.PositiveIntegerField('Ordre', default=0)
    visible = models.BooleanField('Publié', default=True)

    class Meta:
        ordering = ['ordre']
        verbose_name = 'Service'
        verbose_name_plural = 'Services'

    def __str__(self):
        return self.titre

    @property
    def icon_template(self):
        valides = {value for value, _label in self.ICON_CHOICES}
        return f'core/partials/icons/{self.icone if self.icone in valides else "code"}.html'


TESTIMONIAL_MAX = 260


class Testimonial(models.Model):
    nom_client = models.CharField(max_length=100)
    poste = models.CharField(max_length=150)
    photo = models.ImageField(upload_to='testimonials/', blank=True, null=True,
                              help_text='Facultative. Sans photo, les initiales du client sont affichées.')
    texte = models.TextField('Citation', max_length=TESTIMONIAL_MAX,
                             help_text=f'{TESTIMONIAL_MAX} caractères max, sans guillemets (ajoutés à l’affichage).')
    note = models.IntegerField(
        'Note (1 à 5)', default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    visible = models.BooleanField('Publié', default=True)
    date_ajout = models.DateField(auto_now_add=True)
    date = models.DateField('Date de l’avis', default=timezone.localdate,
                            help_text='Affichée sous le nom, ex. « 1er août 2025 ».')
    is_loyal_client = models.BooleanField('Client fidèle', default=False,
                                          help_text='Affiche le badge « Client fidèle ».')
    entreprise = models.CharField(max_length=150, blank=True)
    company_url = models.URLField('Site de l’entreprise', blank=True,
                                  help_text='Facultatif : le nom de l’entreprise devient un lien.')
    project = models.ForeignKey('Project', verbose_name='Projet lié', on_delete=models.SET_NULL,
                                null=True, blank=True, related_name='testimonials',
                                help_text='Facultatif : affiche « Projet : … » sous l’avis.')
    # Plus utilisé par le carrousel (conservé en base).
    en_vedette = models.BooleanField('En vedette (grand format)', default=False)
    ordre = models.PositiveIntegerField('Ordre', default=0)

    class Meta:
        ordering = ['ordre', '-date']
        verbose_name = 'Témoignage'
        verbose_name_plural = 'Témoignages'

    def __str__(self):
        return f'{self.nom_client} — {self.note}★'

    def clean(self):
        super().clean()
        if self.texte and len(self.texte) > TESTIMONIAL_MAX:
            raise ValidationError({'texte': f'{len(self.texte)} caractères : {TESTIMONIAL_MAX} maximum.'})

    @property
    def initiale(self):
        return self.nom_client.strip()[:1].upper()

    @property
    def project_url(self):
        p = self.project
        if not p or not p.visible:
            return ''
        return p.lien_etude_de_cas or p.lien_demo or '#work'

    def get_stars(self):
        return range(self.note)

    def get_empty_stars(self):
        return range(5 - self.note)


class MethodStep(models.Model):
    titre = models.CharField(max_length=100)
    texte = models.TextField()
    ordre = models.PositiveIntegerField(default=0)
    visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['ordre', 'pk']
        verbose_name = 'Étape de méthode'
        verbose_name_plural = 'Étapes de méthode'

    def __str__(self):
        return self.titre


class BudgetRange(models.Model):
    libelle = models.CharField('Libellé', max_length=100, help_text='Ex. « 1 000 – 3 000 € »')
    ordre = models.PositiveIntegerField(default=0)
    visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['ordre', 'pk']
        verbose_name = 'Fourchette de budget'
        verbose_name_plural = 'Fourchettes de budget'

    def __str__(self):
        return self.libelle


class ContactMessage(models.Model):
    nom = models.CharField(max_length=100)
    email = models.EmailField()
    sujet = models.CharField(max_length=200, blank=True)
    budget = models.CharField(max_length=100, blank=True)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
    lu = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date']
        verbose_name = 'Message de contact'
        verbose_name_plural = 'Messages de contact'

    def __str__(self):
        return f'{self.nom} <{self.email}> — {self.date.strftime("%d/%m/%Y")}'
