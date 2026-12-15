import re
import unicodedata

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import pre_save
from django.utils import timezone
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.urls import reverse
from django.utils.text import slugify
from django.utils.translation import get_language

from .direct_upload import upload_meta
from .links import clean_alt, https_url, whatsapp_url
from .storage import get_raw_storage

CV_MAX_MB = 5
CV_LANGUAGES = ('fr', 'en')


def validate_https(url):
    """Liens externes (réseaux, WhatsApp, démos…) : https:// uniquement."""
    if url and not url.lower().startswith('https://'):
        raise ValidationError('Utilisez une adresse sécurisée, qui commence par https://.')


def validate_whatsapp(url):
    """Après normalisation (core/links.py), seul https://wa.me/<chiffres> est accepté."""
    if url and not re.fullmatch(r'https://wa\.me/\d{6,15}', url):
        raise ValidationError('Indiquez un numéro WhatsApp avec l’indicatif du pays, ex. +229 01 23 45 67 89.')


def normalize_links(obj):
    """Liens externes de l'objet (champs URL en https://) normalisés en place :
    https:// forcé, WhatsApp réduit à https://wa.me/<chiffres>. Champs non chargés ignorés."""
    for field in obj._meta.concrete_fields:
        if not (isinstance(field, models.URLField) and validate_https in field.validators):
            continue
        value = obj.__dict__.get(field.attname)
        if value is None:
            continue
        normalize = whatsapp_url if validate_whatsapp in field.validators else https_url
        obj.__dict__[field.attname] = normalize(value)


def validate_cv_pdf(file):
    """PDF uniquement (extension et contenu), CV_MAX_MB Mo maximum."""
    if not file:
        return
    if not file.name.lower().endswith('.pdf'):
        raise ValidationError('Le CV doit être un fichier PDF (.pdf).')
    # Fichier déjà en ligne (dont l'envoi direct, vérifié par core.direct_upload) : rien à
    # relire. file.size interrogerait Cloudinary à chaque enregistrement.
    if getattr(file, '_committed', False):
        return
    if file.size > CV_MAX_MB * 1024 * 1024:
        raise ValidationError(f'Le CV ne doit pas dépasser {CV_MAX_MB} Mo (fichier actuel : '
                              f'{file.size / 1024 / 1024:.1f} Mo).'.replace('.', ','))
    file.seek(0)
    head = file.read(1024)
    file.seek(0)
    if b'%PDF-' not in head:
        raise ValidationError('Ce fichier n’est pas un PDF valide.')


def _human_size(size):
    """Taille lisible dans la langue active : « 240 Ko », « 1,2 Mo » / « 240 KB », « 1.2 MB »."""
    from django.utils.formats import number_format
    from django.utils.translation import gettext
    if size < 1024 * 1024:
        return gettext('%(size)s Ko') % {'size': max(1, round(size / 1024))}
    return gettext('%(size)s Mo') % {'size': number_format(size / 1024 / 1024, 1)}


# Longueurs affichées par Google avant coupure (≈ 600 px pour le titre).
SEO_TITLE_MAX = 60
SEO_DESCRIPTION_MAX = 155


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
    github = models.URLField(validators=[validate_https], blank=True, default='https://github.com')
    linkedin = models.URLField(validators=[validate_https], blank=True, default='https://linkedin.com')
    twitter = models.URLField(validators=[validate_https], blank=True)
    # CV en PDF : stockage Cloudinary « raw » (jamais sur le disque). Voir cv_download().
    cv_fr = models.FileField('CV (français)', upload_to='cv/', blank=True, null=True, storage=get_raw_storage,
                             validators=[validate_cv_pdf],
                             help_text=f'PDF, {CV_MAX_MB} Mo maximum. Sans CV, les boutons « CV » du site sont masqués.')
    cv_en = models.FileField('CV (anglais)', upload_to='cv/', blank=True, null=True, storage=get_raw_storage,
                             validators=[validate_cv_pdf],
                             help_text=f'PDF, {CV_MAX_MB} Mo maximum. Vide = la version française est proposée.')
    cv_fr_taille = models.PositiveIntegerField('Taille du CV français (octets)', null=True, blank=True, editable=False)
    cv_en_taille = models.PositiveIntegerField('Taille du CV anglais (octets)', null=True, blank=True, editable=False)
    cv_updated_at = models.DateTimeField('CV mis à jour le', null=True, blank=True, editable=False)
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
    lien_appel = models.URLField('Lien du bouton secondaire', validators=[validate_https], blank=True,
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
    whatsapp = models.URLField('WhatsApp', validators=[validate_https, validate_whatsapp], blank=True,
                                help_text='Numéro avec l’indicatif du pays (ex. +229 01 23 45 67 89) ou lien wa.me : '
                                          'transformé en https://wa.me/<chiffres>. Vide = masqué.')
    footer_accroche = models.CharField('Pied de page — phrase de positionnement', max_length=200, blank=True)
    footer_texte = models.CharField('Pied de page — ligne de copyright', max_length=200, blank=True,
                                    help_text='Affiché après « © année ». Ex. « Innocent ATCHA — Développeur fullstack, Bénin ». '
                                              'Vide = nom complet.')

    # ── Plateformes freelance ──
    upwork = models.URLField(validators=[validate_https], blank=True)
    malt = models.URLField(validators=[validate_https], blank=True)
    fiverr = models.URLField(validators=[validate_https], blank=True)

    # ── SEO ──
    # La base garde l'ancienne longueur (aucune donnée tronquée) ; la limite est validée par l'admin.
    meta_titre = models.CharField('Titre de la page (SEO)', max_length=70, blank=True,
                                  validators=[MaxLengthValidator(SEO_TITLE_MAX)],
                                  help_text=f'Titre affiché par Google et dans l’onglet : {SEO_TITLE_MAX} caractères max. '
                                            'Vide = « Nom complet — Titre ».')
    meta_description = models.CharField('Meta description (SEO)', max_length=170, blank=True,
                                        validators=[MaxLengthValidator(SEO_DESCRIPTION_MAX)],
                                        help_text=f'Texte sous le titre dans Google : {SEO_DESCRIPTION_MAX} caractères max. '
                                                  'Vide = phrase d’accroche.')
    og_image_fr = models.ImageField('Image de partage (Open Graph) — français', upload_to='seo/',
                                    blank=True, null=True,
                                    help_text='Pages /fr/. Recadrée automatiquement en 1200×630 (Cloudinary). '
                                              'Vide = image par défaut (logo + nom).')
    og_image_en = models.ImageField('Image de partage (Open Graph) — anglais', upload_to='seo/',
                                    blank=True, null=True,
                                    help_text='Pages /en/. Vide = image française.')
    seo_ville = models.CharField('Ville (données structurées)', max_length=80, blank=True,
                                 help_text='Pour Google : ex. « Cotonou ». Vide = pays seul.')
    seo_pays = models.CharField('Pays (code ISO)', max_length=2, default='BJ',
                                help_text='Code à 2 lettres : BJ = Bénin.')

    def og_image_for(self, lang):
        """Image de partage d'une langue ; l'anglaise vide → la française (None si aucune)."""
        if lang == 'en' and self.og_image_en:
            return self.og_image_en
        return self.og_image_fr or None

    class Meta:
        verbose_name = 'Configuration du site'
        verbose_name_plural = 'Configuration du site'

    def __str__(self):
        return self.nom_complet

    @classmethod
    def from_db(cls, db, field_names, values):
        # Liens déjà en base avant la normalisation (ex. « https://wa.me//+229… ») : corrigés à la lecture.
        obj = super().from_db(db, field_names, values)
        normalize_links(obj)
        return obj

    def save(self, *args, **kwargs):
        if not self.pk and SiteConfig.objects.exists():
            return
        # Nouveau CV envoyé (fichier pas encore sur Cloudinary) : date et taille mémorisées,
        # pour ne jamais interroger Cloudinary à l'affichage.
        for lang in CV_LANGUAGES:
            file = getattr(self, f'cv_{lang}')
            meta = upload_meta(file)
            if meta:  # envoi direct navigateur → Cloudinary : taille fournie par la vérification
                setattr(self, f'cv_{lang}_taille', meta.get('b'))
                self.cv_updated_at = timezone.now()
            elif file and not file._committed:
                setattr(self, f'cv_{lang}_taille', file.size)
                self.cv_updated_at = timezone.now()
            elif not file:
                setattr(self, f'cv_{lang}_taille', None)
        super().save(*args, **kwargs)

    def cv_download(self, lang=None):
        """CV proposé dans la langue demandée (langue active par défaut), sinon en français.

        None si aucun CV n'est chargé. Renvoie la langue, le fichier, le nom de téléchargement
        (« CV-Innocent-ATCHA-FR.pdf ») et la taille lisible (« 240 Ko », ou '' si inconnue).
        """
        lang = (lang or get_language() or 'fr')[:2].lower()
        if lang not in CV_LANGUAGES or not getattr(self, f'cv_{lang}'):
            lang = 'fr'
        file = getattr(self, f'cv_{lang}')
        if not file:
            return None
        # « Innocent ATCHA » → « Innocent-ATCHA » (ASCII : le nom passe dans l'URL Cloudinary).
        ascii_name = unicodedata.normalize('NFKD', self.nom_complet).encode('ascii', 'ignore').decode()
        nom = '-'.join(re.findall(r'[A-Za-z0-9]+', ascii_name)) or 'CV'
        size = getattr(self, f'cv_{lang}_taille')
        return {
            'lang': lang,
            'file': file,
            'filename': f'CV-{nom}-{lang.upper()}.pdf',
            'size': _human_size(size) if size else '',
        }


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
    slug = models.SlugField('Adresse de la page', max_length=80, unique=True, blank=True,
                            help_text='Partie finale de l’URL : /projets/<adresse>/. Vide = créée à partir du titre. '
                                      'Évitez de la changer une fois la page publiée (Google l’a indexée).')
    description = models.TextField(help_text='Résumé en 1 ou 2 phrases : carte du projet et description Google.')
    image = models.ImageField(upload_to='projects/', blank=True, null=True)
    stack = models.CharField(max_length=300, help_text='Ex: Django, React, PostgreSQL')
    lien_github = models.URLField(validators=[validate_https], blank=True)
    lien_demo = models.URLField(validators=[validate_https], blank=True)
    ordre = models.PositiveIntegerField(default=0)
    visible = models.BooleanField(default=True)
    date_creation = models.DateField(auto_now_add=True)
    en_vedette = models.BooleanField(default=False)
    lien_etude_de_cas = models.URLField('Lien étude de cas', validators=[validate_https], blank=True)
    image_alt = models.CharField('Texte alternatif de l’image', max_length=150, blank=True)
    extrait_code = models.TextField('Extrait de code (si pas d’image)', blank=True,
                                    help_text='Projet vedette sans image : rempli = illustration « code », vide = illustration « interface ».')
    # Étude de cas : dès qu'une de ces 3 parties est remplie, le projet a sa propre page.
    probleme = models.TextField('Le problème', blank=True,
                                help_text='Contexte du client et ce qui bloquait. Une ligne vide = nouveau paragraphe.')
    solution = models.TextField('La solution', blank=True, help_text='Ce que vous avez construit et pourquoi.')
    resultat = models.TextField('Le résultat', blank=True,
                                help_text='Les effets mesurables : temps gagné, ventes, utilisateurs…')
    meta_description = models.CharField('Description Google de la page', max_length=SEO_DESCRIPTION_MAX, blank=True,
                                        help_text=f'{SEO_DESCRIPTION_MAX} caractères max. Vide = résumé ci-dessus.')
    date_maj = models.DateTimeField('Dernière modification', auto_now=True)

    class Meta:
        ordering = ['ordre', '-date_creation']
        verbose_name = 'Projet'
        verbose_name_plural = 'Projets'

    def __str__(self):
        return self.titre

    def save(self, *args, **kwargs):
        if not self.slug:
            # Toujours depuis le titre français : même adresse quelle que soit la langue active.
            base = slugify(self.titre_fr or self.titre)[:70] or 'projet'
            slug, n = base, 2
            while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f'{base}-{n}', n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def has_page(self):
        return bool(self.visible and self.slug and (self.probleme or self.solution or self.resultat))

    def get_absolute_url(self):
        return reverse('project_detail', args=[self.slug])

    @property
    def seo_description(self):
        text = self.meta_description or ' '.join(self.description.split())
        return text if len(text) <= SEO_DESCRIPTION_MAX else text[:SEO_DESCRIPTION_MAX - 1].rsplit(' ', 1)[0] + '…'

    def get_stack_list(self):
        return [s.strip() for s in self.stack.split(',') if s.strip()]

    @property
    def alt_text(self):
        """Texte alternatif de l'image : saisi, sinon le titre ; jamais de point final."""
        return clean_alt(self.image_alt or self.titre)


class ProjectImage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='captures')
    image = models.ImageField(upload_to='projects/captures/')
    alt = models.CharField('Texte alternatif', max_length=150,
                           help_text='Ce que montre la capture, ex. « Tableau de bord des ventes, vue mensuelle ».')
    legende = models.CharField('Légende', max_length=200, blank=True, help_text='Facultative, affichée sous l’image.')
    largeur = models.PositiveIntegerField(editable=False, null=True)
    hauteur = models.PositiveIntegerField(editable=False, null=True)
    ordre = models.PositiveIntegerField('Ordre', default=0)

    class Meta:
        ordering = ['ordre', 'pk']
        verbose_name = 'Capture'
        verbose_name_plural = 'Captures (page du projet)'

    def __str__(self):
        return self.alt

    @property
    def alt_text(self):
        return clean_alt(self.alt)

    def save(self, *args, **kwargs):
        # Dimensions mémorisées pour width/height : pas de décalage de mise en page.
        # Lues seulement sur un nouvel envoi (fichier en mémoire ou dans /tmp), pour ne
        # pas retélécharger l'image depuis Cloudinary à chaque enregistrement.
        meta = upload_meta(self.image)
        if meta and meta.get('w') and meta.get('h'):  # envoi direct : dimensions lues par Cloudinary
            self.largeur, self.hauteur = meta['w'], meta['h']
        elif self.image and not self.image._committed:
            try:
                self.largeur, self.hauteur = self.image.width, self.image.height
            except (ValueError, OSError, TypeError):
                pass
        super().save(*args, **kwargs)

    @property
    def ratio_height(self):
        """Hauteur pour une largeur affichée de 1100 px (attributs width/height)."""
        if self.largeur and self.hauteur:
            return round(1100 * self.hauteur / self.largeur)
        return 619


SERVICE_DESCRIPTION_MAX = 110


def service_title_q(title):
    """Titre de service dans l'une ou l'autre langue (lien « En discuter », sujet du formulaire)."""
    return models.Q(titre_fr=title) | models.Q(titre_en=title)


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
    company_url = models.URLField('Site de l’entreprise', validators=[validate_https], blank=True,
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
        if p.has_page:
            return p.get_absolute_url()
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


class CVDownload(models.Model):
    """Un téléchargement du CV, sans donnée personnelle (ni IP, ni navigateur)."""
    date = models.DateTimeField('Date', auto_now_add=True, db_index=True)
    langue = models.CharField('Langue', max_length=2, choices=[('fr', 'Français'), ('en', 'Anglais')])
    referent = models.CharField('Page d’origine', max_length=200, blank=True,
                                help_text='Site et chemin de la page d’origine du clic, sans paramètres.')

    class Meta:
        verbose_name = 'Téléchargement du CV'
        verbose_name_plural = 'Téléchargements du CV'
        ordering = ['-date']

    def __str__(self):
        return f'CV {self.langue.upper()} — {timezone.localtime(self.date):%d/%m/%Y %H:%M}'



class LegalPage(models.Model):
    """Pages légales du site : confidentialité, conditions générales, mentions légales.

    Une page par type ; adresse fixe dans chaque langue (/fr/confidentialite/,
    /en/privacy/…, voir core/urls.py). Titre et contenu en FR / EN (core/translation.py),
    contenu en Markdown : chaque titre « ## » devient une entrée du sommaire.
    """
    PRIVACY, TERMS, LEGAL_NOTICE = 'privacy', 'terms', 'legal'
    KINDS = [
        (PRIVACY, 'Politique de confidentialité'),
        (TERMS, 'Conditions générales d’utilisation'),
        (LEGAL_NOTICE, 'Mentions légales'),
    ]
    URL_NAMES = {PRIVACY: 'legal_privacy', TERMS: 'legal_terms', LEGAL_NOTICE: 'legal_notice'}

    kind = models.CharField('Page', max_length=20, choices=KINDS, unique=True)
    titre = models.CharField('Titre', max_length=200)
    contenu = models.TextField(
        'Contenu (Markdown)', blank=True,
        help_text='## Titre de section (repris dans le sommaire), ### sous-titre, **gras**, '
                  '[texte du lien](https://…), listes avec « - », tableaux avec « | ».')
    mis_a_jour = models.DateField('Dernière mise à jour', default=timezone.localdate,
                                  help_text='Affichée en haut de la page. À changer à chaque modification de fond.')
    is_published = models.BooleanField('Publiée', default=True,
                                       help_text='Décochée : la page renvoie une erreur 404 et son lien disparaît du pied de page.')
    a_relire = models.BooleanField('À faire relire', default=True,
                                   help_text='Affiche dans l’admin le bandeau « Texte à faire relire avant publication ». '
                                             'À décocher une fois le texte relu. Jamais visible des visiteurs.')

    class Meta:
        verbose_name = 'Page légale'
        verbose_name_plural = 'Pages légales'
        ordering = ['kind']

    def __str__(self):
        return self.get_kind_display()

    def get_absolute_url(self):
        return reverse(self.URL_NAMES[self.kind])


_ALT_FIELDS = {'Project': 'image_alt', 'ProjectImage': 'alt'}


def _normalize_before_save(sender, instance, **kwargs):
    """Liens externes normalisés et textes alternatifs sans point final, quelle que soit la saisie."""
    normalize_links(instance)
    base = _ALT_FIELDS.get(sender.__name__)
    for name in ((f'{base}_fr', f'{base}_en') if base else ()):
        if instance.__dict__.get(name):
            instance.__dict__[name] = clean_alt(instance.__dict__[name])


for _model in (SiteConfig, Project, ProjectImage, Testimonial):
    pre_save.connect(_normalize_before_save, sender=_model, dispatch_uid=f'normalize-{_model.__name__}')
