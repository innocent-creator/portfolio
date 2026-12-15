from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

# Sous /fr/ et /en/ (i18n_patterns, voir portfolio/urls.py). Les segments traduits
# (« projets » → « projects ») viennent de locale/en/LC_MESSAGES/django.po.
urlpatterns = [
    path('', views.index, name='index'),
    path(_('contact/'), views.contact, name='contact'),
    path('cv/', views.cv, name='cv'),
    path(_('projets/<slug:slug>/'), views.project_detail, name='project_detail'),
    # Pages légales : texte modifiable dans l'admin (LegalPage), adresse fixe par langue.
    path(_('confidentialite/'), views.legal_page, {'kind': 'privacy'}, name='legal_privacy'),
    path(_('conditions/'), views.legal_page, {'kind': 'terms'}, name='legal_terms'),
    path(_('mentions-legales/'), views.legal_page, {'kind': 'legal'}, name='legal_notice'),
]
