"""Champs de l'admin traduits en anglais (django-modeltranslation).

Chaque champ listé ici a deux colonnes, <champ>_fr et <champ>_en. Sur le site, `obj.titre`
renvoie la version de la langue active, ou la version française si l'anglaise est vide
(MODELTRANSLATION_FALLBACK_LANGUAGES). Les fichiers (images) ne sont pas dupliqués ;
le CV a déjà ses deux champs (cv_fr / cv_en).
"""
from modeltranslation.translator import TranslationOptions, register

from .models import BudgetRange, LegalPage, MethodStep, Project, ProjectImage, Service, SiteConfig, Testimonial


class TranslationOptions(TranslationOptions):
    """Repli prévisible : vide (« » ou NULL) = non traduit → version française ;
    vide dans les deux langues → texte vide (élément masqué), jamais la valeur par défaut
    du modèle (sinon une bio effacée dans l'admin réapparaîtrait sur le site)."""
    fallback_undefined = ''
    fallback_values = ''


@register(SiteConfig)
class SiteConfigTranslation(TranslationOptions):
    fields = (
        'titre', 'phrase_accroche', 'bio', 'localisation', 'langues',
        'cta_nav', 'texte_disponibilite', 'hero_titre', 'hero_cta_principal', 'hero_cta_secondaire',
        'label_annees', 'label_projets', 'label_clients', 'photo_alt', 'stack_titre',
        'apropos_surtitre', 'apropos_titre', 'apropos_titre_ligne2', 'apropos_legende_annees',
        'dispo_titre', 'dispo_bouton', 'indispo_titre', 'indispo_bouton', 'lieu_titre',
        'services_surtitre', 'services_titre', 'services_intro', 'services_lien',
        'projets_surtitre', 'projets_titre', 'methode_titre', 'avis_surtitre', 'avis_titre',
        'contact_titre', 'contact_texte', 'footer_accroche', 'footer_texte',
        'meta_titre', 'meta_description',
    )


@register(Service)
class ServiceTranslation(TranslationOptions):
    fields = ('titre', 'description')


@register(Project)
class ProjectTranslation(TranslationOptions):
    fields = ('titre', 'description', 'image_alt', 'probleme', 'solution', 'resultat', 'meta_description')


@register(ProjectImage)
class ProjectImageTranslation(TranslationOptions):
    fields = ('alt', 'legende')


@register(MethodStep)
class MethodStepTranslation(TranslationOptions):
    fields = ('titre', 'texte')


@register(Testimonial)
class TestimonialTranslation(TranslationOptions):
    fields = ('texte', 'poste')


@register(BudgetRange)
class BudgetRangeTranslation(TranslationOptions):
    fields = ('libelle',)


@register(LegalPage)
class LegalPageTranslation(TranslationOptions):
    fields = ('titre', 'contenu')
