from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from .models import CustomUser, Client, Filiere, Ecole

# --- Admin pour CustomUser (authentification par email) ---
class CustomUserAdmin(UserAdmin):
    # Affichage dans la liste des utilisateurs
    list_display = ('email', 'first_name', 'last_name', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('is_staff', 'is_active', 'date_joined')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('email',)

    # Champs affichés dans le formulaire d'édition (détail)
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Informations personnelles'), {'fields': ('first_name', 'last_name')}),
        (_('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Dates importantes'), {'fields': ('last_login', 'date_joined')}),
    )

    # Champs pour la création d'un nouvel utilisateur
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'password1', 'password2'),
        }),
    )

# Enregistrement du modèle utilisateur personnalisé
admin.site.register(CustomUser, CustomUserAdmin)

# --- Admin pour Ecole ---
class EcoleAdmin(admin.ModelAdmin):
    list_display = ('nom',)
    search_fields = ('nom',)
    ordering = ('nom',)

admin.site.register(Ecole, EcoleAdmin)

# --- Admin pour Filiere ---
class FiliereAdmin(admin.ModelAdmin):
    list_display = ('nom', 'ecole')
    list_filter = ('ecole',)
    search_fields = ('nom',)
    ordering = ('ecole__nom', 'nom')

admin.site.register(Filiere, FiliereAdmin)

# --- Admin pour Client (adapté) ---
class ClientAdmin(admin.ModelAdmin):
    list_display = ('nom', 'prenoms', 'ecole', 'filiere', 'telephone', 'commande', 'lieu_livraison', 'date_ajout', 'commercial')
    list_filter = ('commande', 'lieu_livraison', 'date_ajout', 'ecole', 'filiere')
    search_fields = ('nom', 'prenoms', 'telephone')
    ordering = ('-date_ajout',)
    raw_id_fields = ('commercial', 'ecole', 'filiere')
    date_hierarchy = 'date_ajout'

admin.site.register(Client, ClientAdmin)