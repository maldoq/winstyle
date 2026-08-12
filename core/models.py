from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone

from winstyle_com_app import settings

class CustomUserManager(BaseUserManager):
    def create_user(self, email, first_name, last_name, password=None, **extra_fields):
        if not email:
            raise ValueError('L\'adresse email est obligatoire')
        email = self.normalize_email(email)
        user = self.model(
            email=email,
            first_name=first_name,
            last_name=last_name,
            **extra_fields
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, first_name, last_name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Le superutilisateur doit avoir is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Le superutilisateur doit avoir is_superuser=True.')

        return self.create_user(email, first_name, last_name, password, **extra_fields)

class CustomUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    def __str__(self):
        return self.email

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def get_short_name(self):
        return self.first_name

# --- Nouveaux modèles Ecole et Filiere ---
class Ecole(models.Model):
    nom = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nom

    class Meta:
        ordering = ['nom']

class Filiere(models.Model):
    nom = models.CharField(max_length=100)
    ecole = models.ForeignKey(Ecole, on_delete=models.CASCADE, related_name='filieres')

    class Meta:
        unique_together = ['nom', 'ecole']  # évite les doublons par école
        ordering = ['ecole__nom', 'nom']

    def __str__(self):
        return f"{self.nom} ({self.ecole.nom})"

# --- Modèle Client modifié ---
class Client(models.Model):
    COMMANDE_CHOICES = (
        ('normal', 'Kit normal'),
        ('supplements', 'Kit normal + suppléments'),
    )
    LIVRAISON_CHOICES = (
        ('sud', 'Sud'),
        ('centre', 'Centre'),
    )

    nom = models.CharField(max_length=50)
    prenoms = models.CharField(max_length=100)
    ecole = models.ForeignKey(Ecole, on_delete=models.PROTECT, related_name='clients')
    filiere = models.ForeignKey(Filiere, on_delete=models.PROTECT, related_name='clients')
    telephone = models.CharField(max_length=20)
    telephone_parent = models.CharField(max_length=20, blank=True)
    commande = models.CharField(max_length=20, choices=COMMANDE_CHOICES, default='normal')
    supplements = models.TextField(blank=True, help_text="Précisez les suppléments si commande avec suppléments")
    lieu_livraison = models.CharField(max_length=10, choices=LIVRAISON_CHOICES, default='sud')
    date_ajout = models.DateTimeField(auto_now_add=True)
    commercial = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='clients'
    )

    def __str__(self):
        return f"{self.nom} {self.prenoms}"