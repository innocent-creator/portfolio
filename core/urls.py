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
]
