from django.contrib.sitemaps.views import sitemap
from django.urls import path
from django.views.decorators.cache import cache_page

from . import views
from .sitemaps import SITEMAPS

urlpatterns = [
    path('', views.index, name='index'),
    path('contact/', views.contact, name='contact'),
    path('cv/', views.cv, name='cv'),
    path('projets/<slug:slug>/', views.project_detail, name='project_detail'),
    path('robots.txt', views.robots_txt, name='robots_txt'),
    path('sitemap.xml', cache_page(3600)(sitemap), {'sitemaps': SITEMAPS}, name='sitemap'),
]
