from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.decorators.cache import cache_page

from core import direct_upload, views
from core.sitemaps import SITEMAPS

handler404 = 'core.views.custom_404'

# Sans préfixe de langue : admin, fichiers pour les robots, ancienne adresse du CV.
# « / » (et toute ancienne adresse sans préfixe) est redirigé par LocaleMiddleware vers
# /fr/… ou /en/… selon le cookie django_language, puis la langue du navigateur.
urlpatterns = [
    # Envoi direct des fichiers de l'admin vers Cloudinary (avant admin/ : même préfixe).
    path('admin/direct-upload/sign/', direct_upload.sign_view, name='direct_upload_sign'),
    path('admin/direct-upload/verify/', direct_upload.verify_view, name='direct_upload_verify'),
    path('admin/', admin.site.urls),
    path('robots.txt', views.robots_txt, name='robots_txt'),
    path('sitemap.xml', cache_page(3600)(sitemap), {'sitemaps': SITEMAPS}, name='sitemap'),
    path('cv/', views.cv_redirect, name='cv_redirect'),
    path('csp-report/', views.csp_report, name='csp_report'),
]

urlpatterns += i18n_patterns(
    path('', include('core.urls')),
    prefix_default_language=True,
)

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
