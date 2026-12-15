from django import forms
from django.contrib import admin, messages
from django.db import models as db_models
from django.template.loader import render_to_string
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.text import capfirst
from modeltranslation.admin import TranslationAdmin as BaseTranslationAdmin, TranslationTabularInline

from .direct_upload import DirectUploadAdminMixin
from .links import https_url, whatsapp_url
from .models import (
    validate_https, validate_whatsapp,
    SERVICE_DESCRIPTION_MAX, SiteConfig, Skill, Project, ProjectImage, Service, Testimonial, ContactMessage, MethodStep,
    BudgetRange, CVDownload, LegalPage,
)


class LinkField(forms.CharField):
    """Lien saisi librement (« linkedin.com/in/x », « http://… », numéro WhatsApp…) et normalisé
    avant la validation du modèle (https://, https://wa.me/<chiffres>)."""

    def __init__(self, *, normalize, **kwargs):
        self.normalize = normalize
        super().__init__(**kwargs)

    def to_python(self, value):
        return self.normalize(super().to_python(value))


class TranslationAdmin(DirectUploadAdminMixin, BaseTranslationAdmin):
    """Champs traduits : onglets FR / EN (admin/js/translation-tabs.js), sans CDN externe.
    Champs fichier : envoi direct vers Cloudinary (core/direct_upload.py).
    Champs lien (https:// obligatoire) : normalisés à la saisie (LinkField)."""

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, db_models.URLField) and validate_https in db_field.validators:
            whatsapp = validate_whatsapp in db_field.validators
            return LinkField(
                normalize=whatsapp_url if whatsapp else https_url,
                required=not db_field.blank, max_length=db_field.max_length,
                label=capfirst(db_field.verbose_name), help_text=db_field.help_text,
                widget=forms.TextInput(attrs={
                    'class': 'vURLField', 'inputmode': 'tel' if whatsapp else 'url',
                    'autocomplete': 'off', 'spellcheck': 'false'}),
            )
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    class Media:
        # direct-upload.js aussi sans champ fichier : il bloque tout envoi de plus de 4 Mo.
        js = ('admin/js/translation-tabs.js', 'admin/js/direct-upload.js')
        css = {'all': ('admin/css/translation-tabs.css', 'admin/css/direct-upload.css')}


# ── SiteConfig ────────────────────────────────────────────────────────
@admin.register(SiteConfig)
class SiteConfigAdmin(TranslationAdmin):
    direct_upload_previews = ('photo_preview',)  # l'aperçu est dans le widget
    fieldsets = (
        ('Identité', {
            'fields': ('nom_complet', 'nom_court', 'titre', 'photo', 'photo_preview', 'photo_alt'),
        }),
        ('CV', {
            'fields': ('cv_fr', 'cv_en', 'cv_infos'),
            'description': 'PDF uniquement, 5 Mo maximum, envoyé sur Cloudinary. Le site propose le CV de la langue '
                           'de la page (le français si l’anglais manque) à l’adresse /cv/, sous le nom '
                           '« CV-Prénom-NOM-FR.pdf ». Sans CV, les boutons « CV » sont masqués.',
        }),
        ('Hero', {
            'fields': (
                'disponible', 'texte_disponibilite', 'cta_nav',
                'hero_titre', 'phrase_accroche',
                'hero_cta_principal', 'hero_cta_secondaire', 'lien_appel',
                'hero_code', 'stack_titre',
            ),
            'description': 'Pour mettre un mot en italique, entourez-le d’astérisques : *produits web*. '
                           'Un champ vide masque l’élément correspondant.',
        }),
        ('Statistiques', {
            'fields': (
                'annees_experience', 'label_annees',
                'projets_realises', 'label_projets',
                'clients_satisfaits', 'label_clients',
            ),
            'description': 'Utilisées dans le hero et dans les cartes Expérience et Réalisations de la section '
                           'À propos. Une statistique s’affiche si son nombre est supérieur à 0 et son libellé rempli.',
        }),
        ('À propos — introduction', {
            'fields': ('apropos_surtitre', 'apropos_titre', 'apropos_titre_ligne2', 'bio'),
            'description': 'Bio : laissez une ligne vide entre deux paragraphes. Un champ vide masque son élément ; '
                           'sans titre ni bio, la carte d’introduction disparaît.',
        }),
        ('À propos — cartes', {
            'fields': (
                'apropos_legende_annees',
                ('dispo_titre', 'dispo_bouton'),
                ('indispo_titre', 'indispo_bouton'),
                'lieu_titre', 'localisation', 'fuseau_horaire', 'langues',
            ),
            'description': 'Expérience : nombre d’années (section Statistiques) + légende. '
                           'Réalisations : projets et clients (section Statistiques). '
                           'Disponibilité : suit la case « Disponible » de la section Hero, les deux boutons mènent '
                           'au formulaire de contact. Localisation : une ligne par valeur remplie. '
                           'La bande « Stack principale » reprend les compétences cochées « Stack principale ». '
                           'Une carte sans donnée est masquée.',
        }),
        ('Services', {
            'fields': ('services_surtitre', 'services_titre', 'services_intro', 'services_lien'),
            'description': 'Les cartes viennent du menu Services (publiés, dans l’ordre choisi).',
        }),
        ('Sections', {
            'fields': ('projets_surtitre', 'projets_titre', 'methode_titre', 'avis_surtitre', 'avis_titre'),
        }),
        ('Contact & réseaux', {
            'fields': (
                'contact_titre', 'contact_texte', 'email',
                'github', 'linkedin', 'whatsapp', 'twitter', 'upwork', 'malt', 'fiverr',
            ),
        }),
        ('Pied de page', {
            'fields': ('footer_accroche', 'footer_texte'),
            'description': 'L’année du copyright est ajoutée automatiquement.',
        }),
        ('SEO', {
            'fields': ('meta_titre', 'meta_description', 'og_image_fr', 'og_image_en', 'seo_ville', 'seo_pays'),
            'description': 'Titre et description de la page d’accueil dans Google et lors d’un partage '
                           '(LinkedIn, WhatsApp, X…). Ville et pays alimentent les données structurées '
                           '(fiche « Person » et « ProfessionalService »). Les liens GitHub, LinkedIn, Malt… '
                           'et les compétences y sont ajoutés automatiquement.',
        }),
    )
    readonly_fields = ('photo_preview', 'cv_infos')

    def photo_preview(self, obj):
        if obj.photo:
            return format_html(
                '<img src="{}" style="width:100px;height:100px;object-fit:cover;'
                'border-radius:50%;border:3px solid rgba(23,25,28,.08)" />',
                obj.photo.url,
            )
        return mark_safe('<span style="color:#979799">Aucune photo</span>')
    photo_preview.short_description = 'Aperçu photo'

    def cv_infos(self, obj):
        if not (obj.cv_fr or obj.cv_en):
            return mark_safe('<span style="color:#979799">Aucun CV chargé : boutons « CV » masqués sur le site.</span>')
        lignes = []
        for lang, label in (('fr', 'Français'), ('en', 'Anglais')):
            found = obj.cv_download(lang)
            if found and found['lang'] == lang:
                lignes.append(format_html('{} : <a href="/cv/?lang={}" target="_blank">{}</a>{}', label, lang,
                                          found['filename'], f' ({found["size"]})' if found['size'] else ''))
        if obj.cv_updated_at:
            from django.utils import timezone
            lignes.append(format_html('Mis à jour le {}', timezone.localtime(obj.cv_updated_at).strftime('%d/%m/%Y à %H:%M')))
        total = CVDownload.objects.count()
        lignes.append(format_html('<a href="{}">{} téléchargement{}</a>',
                                  '/admin/core/cvdownload/', total, 's' if total > 1 else ''))
        return mark_safe('<br>'.join(lignes))
    cv_infos.short_description = 'Publié'

    def has_add_permission(self, request):
        return not SiteConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


# ── Skill ─────────────────────────────────────────────────────────────
@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display    = ('nom', 'categorie', 'pourcentage_bar', 'en_bandeau', 'stack_principale', 'ordre')
    list_editable   = ('en_bandeau', 'stack_principale', 'ordre')
    list_filter     = ('categorie', 'en_bandeau', 'stack_principale')
    list_per_page   = 25
    ordering        = ('ordre',)
    search_fields   = ('nom',)

    def pourcentage_bar(self, obj):
        color = '#17191c' if obj.pourcentage >= 40 else '#a3a6af'
        return format_html(
            '<div style="display:flex;align-items:center;gap:8px">'
            '<div style="width:140px;background:#f2f2f3;border-radius:9999px;overflow:hidden">'
            '<div style="width:{}%;background:{};height:6px;border-radius:9999px"></div></div>'
            '<small style="color:#777b86;font-weight:500">{}%</small></div>',
            obj.pourcentage, color, obj.pourcentage,
        )
    pourcentage_bar.short_description = 'Niveau'


# ── Project ───────────────────────────────────────────────────────────
class ProjectImageInline(DirectUploadAdminMixin, TranslationTabularInline):
    model = ProjectImage
    extra = 1
    fields = ('image', 'alt', 'legende', 'ordre')


@admin.register(Project)
class ProjectAdmin(TranslationAdmin):
    inlines         = [ProjectImageInline]
    direct_upload_previews = ('image_preview',)  # l'aperçu est dans le widget
    list_display    = ('image_thumb', 'titre', 'stack_tags', 'page_link', 'en_vedette', 'visible', 'ordre', 'date_creation')
    list_editable   = ('visible', 'en_vedette', 'ordre')
    list_filter     = ('visible', 'en_vedette')
    search_fields   = ('titre', 'description', 'stack')
    list_per_page   = 15
    readonly_fields = ('image_preview', 'date_creation', 'page_link')
    fieldsets = (
        ('Infos', {
            'fields': ('titre', 'description', 'stack'),
            'description': 'Description : une ou deux phrases. Stack : technologies séparées par des virgules.',
        }),
        ('Visuel', {
            'fields': ('image', 'image_preview', 'image_alt', 'extrait_code'),
            'description': 'Sans image, un projet vedette affiche une illustration : '
                           '« code » si un extrait est saisi, sinon « interface ».',
        }),
        ('Étude de cas (page du projet)', {
            'fields': ('probleme', 'solution', 'resultat', 'slug', 'meta_description', 'page_link'),
            'description': 'Dès qu’une de ces trois parties est remplie, le projet a sa propre page '
                           '(/projets/<adresse>/), ajoutée au sitemap pour Google. Ajoutez des captures '
                           'en bas de la page.',
        }),
        ('Liens', {
            'fields': ('lien_etude_de_cas', 'lien_demo', 'lien_github'),
            'description': 'Seuls les liens renseignés sont affichés. Lien étude de cas : article externe '
                           '(utilisé seulement si le projet n’a pas sa propre page).',
        }),
        ('Paramètres', {
            'fields': ('ordre', 'visible', 'en_vedette', 'date_creation'),
        }),
    )

    @admin.display(description='Page')
    def page_link(self, obj):
        if obj and obj.has_page:
            return format_html('<a href="{}" target="_blank" rel="noopener">Voir la page ↗</a>', obj.get_absolute_url())
        return mark_safe('<span style="color:#a3a6af">Pas de page (étude de cas vide)</span>')

    def image_thumb(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width:48px;height:36px;object-fit:cover;'
                'border-radius:8px;border:1px solid rgba(23,25,28,.08)" />',
                obj.image.url,
            )
        return mark_safe('<span style="color:#a3a6af;font-size:11px">—</span>')
    image_thumb.short_description = ''

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width:400px;max-height:250px;'
                'object-fit:cover;border-radius:16px;border:1px solid rgba(23,25,28,.08)" />',
                obj.image.url,
            )
        return mark_safe('<span style="color:#a3a6af">Aucune image</span>')
    image_preview.short_description = 'Aperçu'

    def stack_tags(self, obj):
        tags = ''.join(
            format_html(
                '<span style="color:#979799;font-size:12px;margin-right:8px">{}</span>',
                s.strip(),
            )
            for s in obj.stack.split(',')[:5]
        )
        return mark_safe(tags)
    stack_tags.short_description = 'Stack'


# ── Service ───────────────────────────────────────────────────────────
@admin.register(Service)
class ServiceAdmin(TranslationAdmin):
    list_display  = ('icone_apercu', 'titre', 'icone', 'description_longueur', 'visible', 'ordre')
    list_display_links = ('titre',)
    list_editable = ('icone', 'visible', 'ordre')
    list_per_page = 20
    fields = ('titre', 'icone', 'description', 'ordre', 'visible')

    @admin.display(description='')
    def icone_apercu(self, obj):
        return format_html(
            '<span style="display:inline-flex;width:36px;height:36px;align-items:center;justify-content:center;'
            'border-radius:11px;background:#e8f0ff;color:#2563eb">{}</span>',
            mark_safe(render_to_string(obj.icon_template)),
        )

    @admin.display(description='Description')
    def description_longueur(self, obj):
        n = len(obj.description)
        if n > SERVICE_DESCRIPTION_MAX:
            return format_html('<span style="color:#a3271a;font-weight:600">⚠ {} / {}</span>', n, SERVICE_DESCRIPTION_MAX)
        return f'{n} / {SERVICE_DESCRIPTION_MAX}'

    def _warn_too_long(self, request, services):
        trop_longs = [s.titre for s in services if len(s.description) > SERVICE_DESCRIPTION_MAX]
        if trop_longs:
            messages.warning(request, format_html(
                'Description trop longue (plus de {} caractères) : {}. Raccourcissez-la à 1 ou 2 lignes '
                'pour garder une liste équilibrée.', SERVICE_DESCRIPTION_MAX, ', '.join(trop_longs)))

    def changelist_view(self, request, extra_context=None):
        if request.method == 'GET':
            self._warn_too_long(request, Service.objects.all())
        return super().changelist_view(request, extra_context)

    def change_view(self, request, object_id, form_url='', extra_context=None):
        if request.method == 'GET':
            obj = self.get_object(request, object_id)
            if obj:
                self._warn_too_long(request, [obj])
        return super().change_view(request, object_id, form_url, extra_context)


# ── Testimonial ───────────────────────────────────────────────────────
@admin.register(Testimonial)
class TestimonialAdmin(TranslationAdmin):
    list_display  = ('photo_thumb', 'nom_client', 'poste', 'entreprise', 'note', 'date', 'is_loyal_client', 'visible', 'ordre')
    list_editable = ('note', 'is_loyal_client', 'visible', 'ordre')
    list_filter   = ('visible', 'note', 'is_loyal_client')
    list_per_page = 20
    fieldsets = (
        ('Témoignage', {
            'fields': ('texte', 'nom_client', 'poste', 'entreprise', 'company_url', 'photo', 'project'),
            'description': 'Citation : 260 caractères max. Dès 3 avis publiés, le titre de la section '
                           'affiche leur nombre et la note moyenne. Le carrousel démarre quand il y a plus '
                           'd’avis que de cartes visibles à l’écran (3 sur ordinateur, 2 sur tablette, 1 sur mobile).',
        }),
        ('Affichage', {
            'fields': ('visible', 'ordre', 'note', 'date', 'is_loyal_client'),
            'description': 'Aucun témoignage publié = section masquée.',
        }),
    )

    def photo_thumb(self, obj):
        if obj.photo:
            return format_html(
                '<img src="{}" style="width:36px;height:36px;object-fit:cover;'
                'border-radius:50%;border:1px solid rgba(23,25,28,.08)" />',
                obj.photo.url,
            )
        return mark_safe(
            '<div style="width:36px;height:36px;border-radius:50%;background:#f2f2f3;'
            'display:flex;align-items:center;justify-content:center;color:#979799;font-size:13px">?</div>'
        )
    photo_thumb.short_description = ''

    def stars_display(self, obj):
        filled = '★' * obj.note
        empty  = '★' * (5 - obj.note)
        return format_html(
            '<span style="color:#17191c;font-size:13px;letter-spacing:1px">{}</span>'
            '<span style="color:rgba(23,25,28,.08);font-size:13px;letter-spacing:1px">{}</span>',
            filled, empty,
        )
    stars_display.short_description = 'Note'


# ── MethodStep ────────────────────────────────────────────────────────
@admin.register(MethodStep)
class MethodStepAdmin(TranslationAdmin):
    list_display  = ('titre', 'texte', 'visible', 'ordre')
    list_editable = ('visible', 'ordre')
    list_per_page = 20


# ── BudgetRange ───────────────────────────────────────────────────────
@admin.register(BudgetRange)
class BudgetRangeAdmin(TranslationAdmin):
    list_display  = ('libelle', 'visible', 'ordre')
    list_editable = ('visible', 'ordre')
    list_per_page = 20


# ── ContactMessage ────────────────────────────────────────────────────
@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display    = ('statut_badge', 'nom', 'email_link', 'budget', 'sujet_preview', 'date')
    list_filter     = ('lu', 'budget')
    search_fields   = ('nom', 'email', 'sujet', 'message')
    readonly_fields = ('nom', 'email', 'budget', 'sujet', 'message', 'date')
    list_per_page   = 20
    actions         = ['marquer_lu', 'marquer_non_lu']

    fieldsets = (
        ('Expéditeur', {
            'fields': ('nom', 'email', 'budget', 'date'),
        }),
        ('Message', {
            'fields': ('sujet', 'message'),
        }),
    )

    def statut_badge(self, obj):
        if obj.lu:
            return format_html(
                '<span style="color:#979799;font-size:11px;font-weight:500">Lu</span>'
            )
        return format_html(
            '<span style="background:#fbe1d1;color:#5d2a1a;padding:2px 10px;'
            'border-radius:9999px;font-size:11px;font-weight:500">Nouveau</span>'
        )
    statut_badge.short_description = 'Statut'

    def email_link(self, obj):
        return format_html('<a href="mailto:{}">{}</a>', obj.email, obj.email)
    email_link.short_description = 'Email'

    def sujet_preview(self, obj):
        text = obj.sujet or obj.message
        return (text[:70] + '…') if len(text) > 70 else text
    sujet_preview.short_description = 'Sujet / Message'

    @admin.action(description='Marquer comme lu')
    def marquer_lu(self, request, queryset):
        updated = queryset.update(lu=True)
        self.message_user(request, f'{updated} message(s) marqué(s) comme lu.')

    @admin.action(description='Marquer comme non lu')
    def marquer_non_lu(self, request, queryset):
        updated = queryset.update(lu=False)
        self.message_user(request, f'{updated} message(s) marqué(s) comme non lu.')

    def has_add_permission(self, request):
        return False


# ── Site branding ─────────────────────────────────────────────────────
admin.site.site_header = 'Portfolio Admin'
admin.site.site_title  = 'Portfolio'
admin.site.index_title = 'Tableau de bord'


# ── Téléchargements du CV ─────────────────────────────────────────────
@admin.register(CVDownload)
class CVDownloadAdmin(admin.ModelAdmin):
    """Compteur en lecture seule : ni ajout ni modification."""
    list_display = ('date', 'langue', 'referent')
    list_filter = ('langue', 'date')
    date_hierarchy = 'date'
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        from django.db.models import Count
        extra_context = extra_context or {}
        totals = dict(CVDownload.objects.values_list('langue').annotate(n=Count('id')))
        extra_context['title'] = (f'Téléchargements du CV : {sum(totals.values())} '
                                  f'(FR {totals.get("fr", 0)}, EN {totals.get("en", 0)})')
        return super().changelist_view(request, extra_context)



# ── Pages légales ─────────────────────────────────────────────────────
REVIEW_BANNER = 'Texte à faire relire avant publication'


@admin.register(LegalPage)
class LegalPageAdmin(TranslationAdmin):
    list_display = ('__str__', 'titre', 'mis_a_jour', 'is_published', 'a_relire', 'voir')
    list_editable = ('is_published',)
    fields = ('kind', 'titre', 'contenu', 'mis_a_jour', 'is_published', 'a_relire')

    def get_readonly_fields(self, request, obj=None):
        return ('kind',) if obj else ()

    @admin.display(description='Sur le site')
    def voir(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">Ouvrir ↗</a>', obj.get_absolute_url())

    def _review_banner(self, request, obj):
        # Bandeau dans l'admin uniquement : jamais affiché aux visiteurs du site.
        if obj is None or obj.a_relire:
            messages.warning(request, f'{REVIEW_BANNER}. Décochez « À faire relire » une fois le texte relu.')

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        if request.method == 'GET':
            self._review_banner(request, self.get_object(request, object_id) if object_id else None)
        return super().changeform_view(request, object_id, form_url, extra_context)

    def changelist_view(self, request, extra_context=None):
        if request.method == 'GET' and LegalPage.objects.filter(a_relire=True).exists():
            messages.warning(request, f'{REVIEW_BANNER} : des pages légales sont encore marquées « À faire relire ».')
        return super().changelist_view(request, extra_context)
