from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Interface d'administration
    path('admin/', admin.site.urls),

    # Redirection de la racine vers la page de connexion
    path('', RedirectView.as_view(url='login/', permanent=False)),

    # Inclusion des URLs de l'application core
    path('', include('core.urls')),
]

# En développement, servir les fichiers médias (uploads)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # Optionnel : servir les fichiers statiques en développement
    # urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)