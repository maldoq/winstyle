from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.hashers import make_password
from django.http import JsonResponse, HttpResponse
from django.db.models import Count, Q, Value
from django.db.models.functions import Concat
from datetime import datetime, timedelta
from django.contrib import messages
from .models import Client, Filiere, Ecole
import openpyxl
from io import BytesIO

# --- Utilitaires ---

CustomUser = get_user_model()

def is_manager(user):
    return user.groups.filter(name='Responsable').exists() or user.is_superuser

# --- Authentification ---
def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            if is_manager(user):
                return redirect('core:manager_dashboard')
            else:
                return redirect('core:dashboard')
        else:
            return render(request, 'accounts/login.html', {'error': 'Identifiants invalides'})
    return render(request, 'accounts/login.html')

def logout_view(request):
    logout(request)
    return redirect('core:login')

# --- Commercial ---
@login_required
def dashboard(request):
    user = request.user
    clients = Client.objects.filter(commercial=user).order_by('-date_ajout')
    # Statistiques
    total = clients.count()
    this_month = clients.filter(date_ajout__month=datetime.now().month).count()
    normal = clients.filter(commande='normal').count()
    supplements = clients.filter(commande='supplements').count()
    context = {
        'clients': clients,
        'total': total,
        'this_month': this_month,
        'normal': normal,
        'supplements': supplements,
        'user': user,
        'ecoles': Ecole.objects.all(),
        'filieres': Filiere.objects.all(),
    }
    return render(request, 'dashboard/dashboard.html', context)

@login_required
def add_client(request):
    if request.method == 'POST':
        # Récupération des champs (avec les IDs)
        nom = request.POST.get('nom')
        prenoms = request.POST.get('prenoms')
        ecole_id = request.POST.get('ecole')
        filiere_id = request.POST.get('filiere')
        telephone = request.POST.get('telephone')
        telephone_parent = request.POST.get('telephone_parent')
        commande = request.POST.get('commande')
        supplements = request.POST.get('supplements')
        lieu_livraison = request.POST.get('lieu_livraison')

        errors = {}
        if not nom: errors['nom'] = 'Ce champ est obligatoire.'
        if not prenoms: errors['prenoms'] = 'Ce champ est obligatoire.'
        if not ecole_id: errors['ecole'] = 'Veuillez sélectionner une école.'
        if not filiere_id: errors['filiere'] = 'Veuillez sélectionner une filière.'
        if not telephone: errors['telephone'] = 'Ce champ est obligatoire.'
        elif not telephone.isdigit(): errors['telephone'] = 'Numéro invalide (chiffres uniquement).'
        if commande == 'supplements' and not supplements:
            errors['supplements'] = 'Veuillez préciser les suppléments.'

        if errors:
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        try:
            ecole = Ecole.objects.get(id=ecole_id)
            filiere = Filiere.objects.get(id=filiere_id)
        except (Ecole.DoesNotExist, Filiere.DoesNotExist):
            return JsonResponse({'success': False, 'errors': {'ecole': 'École ou filière invalide'}}, status=400)

        client = Client.objects.create(
            nom=nom,
            prenoms=prenoms,
            ecole=ecole,
            filiere=filiere,
            telephone=telephone,
            telephone_parent=telephone_parent,
            commande=commande,
            supplements=supplements,
            lieu_livraison=lieu_livraison,
            commercial=request.user
        )
        return JsonResponse({'success': True, 'message': 'Client ajouté avec succès'})

    # GET : renvoie la modale avec les listes d'écoles et filières (pour pré-remplir les selects)
    ecoles = Ecole.objects.all()
    filieres = Filiere.objects.all()
    return render(request, 'dashboard/add_client_modal.html', {'ecoles': ecoles, 'filieres': filieres})

@login_required
def add_ecole_ajax(request):
    if request.method == 'POST':
        nom = request.POST.get('nom', '').strip()
        if not nom:
            return JsonResponse({'success': False, 'errors': {'nom': 'Le nom est obligatoire.'}}, status=400)
        if Ecole.objects.filter(nom__iexact=nom).exists():
            return JsonResponse({'success': False, 'errors': {'nom': 'Cette école existe déjà.'}}, status=400)
        ecole = Ecole.objects.create(nom=nom)
        return JsonResponse({'success': True, 'id': ecole.id, 'nom': ecole.nom})
    return JsonResponse({'success': False}, status=405)

@login_required
def add_filiere_ajax(request):
    if request.method == 'POST':
        nom = request.POST.get('nom', '').strip()
        ecole_id = request.POST.get('ecole_id')
        if not nom:
            return JsonResponse({'success': False, 'errors': {'nom': 'Le nom est obligatoire.'}}, status=400)
        if not ecole_id:
            return JsonResponse({'success': False, 'errors': {'ecole_id': 'Veuillez sélectionner une école.'}}, status=400)
        try:
            ecole = Ecole.objects.get(id=ecole_id)
        except Ecole.DoesNotExist:
            return JsonResponse({'success': False, 'errors': {'ecole_id': 'École invalide.'}}, status=400)
        if Filiere.objects.filter(nom__iexact=nom, ecole=ecole).exists():
            return JsonResponse({'success': False, 'errors': {'nom': 'Cette filière existe déjà pour cette école.'}}, status=400)
        filiere = Filiere.objects.create(nom=nom, ecole=ecole)
        return JsonResponse({'success': True, 'id': filiere.id, 'nom': filiere.nom, 'ecole_id': ecole.id})
    return JsonResponse({'success': False}, status=405)

@login_required
def settings_view(request):
    user = request.user
    clients = Client.objects.filter(commercial=user)
    total = clients.count()
    this_month = clients.filter(date_ajout__month=datetime.now().month).count()
    this_week = clients.filter(date_ajout__gte=datetime.now()-timedelta(days=7)).count()
    normal = clients.filter(commande='normal').count()
    supplements = clients.filter(commande='supplements').count()
    
    # Déterminer si l'utilisateur est responsable ou superuser
    is_manager = user.groups.filter(name='Responsable').exists() or user.is_superuser
    
    context = {
        'user': user,
        'total': total,
        'this_month': this_month,
        'this_week': this_week,
        'normal': normal,
        'supplements': supplements,
        'is_manager': is_manager,
    }
    return render(request, 'users/settings.html', context)

# --- Responsable ---
@login_required
@user_passes_test(is_manager)
def manager_dashboard(request):
    clients = Client.objects.all().order_by('-date_ajout')
    total = clients.count()
    last_30 = clients.filter(date_ajout__gte=datetime.now() - timedelta(days=30)).count()
    last_60 = clients.filter(date_ajout__gte=datetime.now() - timedelta(days=60)).count()
    normal = clients.filter(commande='normal').count()
    supplements = clients.filter(commande='supplements').count()

    # Classement des commerciaux : regrouper par commercial, compter les clients
    top_commerciaux = (
        Client.objects
        .values('commercial')  # groupe par l'ID du commercial
        .annotate(
            nom_complet=Concat('commercial__first_name', Value(' '), 'commercial__last_name'),
            total=Count('id')
        )
        .order_by('-total')[:10]
    )

    context = {
        'clients': clients,
        'total': total,
        'last_30': last_30,
        'last_60': last_60,
        'normal': normal,
        'supplements': supplements,
        'top_commerciaux': top_commerciaux,
        'user': request.user,
    }
    return render(request, 'managers/manager_dashboard.html', context)

@login_required
@user_passes_test(is_manager)
def export_view(request):
    if request.method == 'POST':
        periode = request.POST.get('periode')
        start = request.POST.get('start')
        end = request.POST.get('end')
        clients = Client.objects.all()
        if periode == 'last_2_months':
            deux_mois = datetime.now() - timedelta(days=60)
            clients = clients.filter(date_ajout__gte=deux_mois)
        elif periode == 'custom' and start and end:
            clients = clients.filter(date_ajout__date__gte=start, date_ajout__date__lte=end)
        
        # Génération Excel
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Clients"
        headers = ['Nom', 'Prénoms', 'École', 'Filière', 'Téléphone', 'Parent', 'Commande', 'Suppléments', 'Lieu livraison', 'Date ajout']
        ws.append(headers)
        
        for client in clients:
            ws.append([
                client.nom,
                client.prenoms,
                client.ecole.nom,                    # <-- Correction ici
                client.filiere.nom,                  # <-- Correction ici
                client.telephone,
                client.telephone_parent,
                client.get_commande_display(),
                client.supplements,
                client.get_lieu_livraison_display(),
                client.date_ajout.strftime('%d/%m/%Y')
            ])
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response = HttpResponse(output, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename=clients.xlsx'
        return response
    return render(request, 'managers/manager_export.html')

# ========== GESTION DES UTILISATEURS (Manager) ==========

@login_required
@user_passes_test(is_manager)
def user_list(request):
    """Liste des utilisateurs (commerciaux et responsables)"""
    users = CustomUser.objects.all().order_by('-date_joined')
    # Compter les clients par utilisateur pour afficher le nombre de clients associés
    from django.db.models import Count
    users = users.annotate(total_clients=Count('clients'))
    return render(request, 'managers/user_list.html', {'users': users})

@login_required
@user_passes_test(is_manager)
def user_add(request):
    """Ajouter un nouvel utilisateur"""
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        is_staff = request.POST.get('is_staff') == 'on'
        role = request.POST.get('role')  # 'commercial' ou 'responsable'

        errors = {}

        # Validation
        if not email:
            errors['email'] = 'L\'email est obligatoire.'
        elif CustomUser.objects.filter(email=email).exists():
            errors['email'] = 'Cet email est déjà utilisé.'
        
        if not first_name:
            errors['first_name'] = 'Le prénom est obligatoire.'
        if not last_name:
            errors['last_name'] = 'Le nom est obligatoire.'
        if not password:
            errors['password'] = 'Le mot de passe est obligatoire.'
        elif len(password) < 8:
            errors['password'] = 'Le mot de passe doit contenir au moins 8 caractères.'
        elif password != password_confirm:
            errors['password_confirm'] = 'Les mots de passe ne correspondent pas.'

        if errors:
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        # Création de l'utilisateur
        user = CustomUser.objects.create(
            email=email,
            first_name=first_name,
            last_name=last_name,
            password=make_password(password),
            is_staff=is_staff,
            is_active=True
        )

        # Ajout du groupe (rôle)
        from django.contrib.auth.models import Group
        if role == 'responsable':
            group, _ = Group.objects.get_or_create(name='Responsable')
            user.groups.add(group)
        else:
            # Supprimer le groupe responsable si existant
            try:
                group = Group.objects.get(name='Responsable')
                user.groups.remove(group)
            except Group.DoesNotExist:
                pass

        return JsonResponse({'success': True, 'message': 'Utilisateur créé avec succès'})

    return render(request, 'managers/user_form.html', {'action': 'add'})

@login_required
@user_passes_test(is_manager)
def user_edit(request, user_id):
    """Modifier un utilisateur existant"""
    user = get_object_or_404(CustomUser, id=user_id)
    
    # Empêcher la modification de son propre compte (optionnel)
    if user.id == request.user.id:
        return JsonResponse({'success': False, 'errors': {'__all__': 'Vous ne pouvez pas modifier votre propre compte.'}}, status=400)

    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        is_staff = request.POST.get('is_staff') == 'on'
        role = request.POST.get('role')

        errors = {}

        if not email:
            errors['email'] = 'L\'email est obligatoire.'
        elif CustomUser.objects.exclude(id=user.id).filter(email=email).exists():
            errors['email'] = 'Cet email est déjà utilisé par un autre utilisateur.'
        if not first_name:
            errors['first_name'] = 'Le prénom est obligatoire.'
        if not last_name:
            errors['last_name'] = 'Le nom est obligatoire.'
        if password:
            if len(password) < 8:
                errors['password'] = 'Le mot de passe doit contenir au moins 8 caractères.'
            elif password != password_confirm:
                errors['password_confirm'] = 'Les mots de passe ne correspondent pas.'

        if errors:
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        # Mise à jour
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        user.is_staff = is_staff
        if password:
            user.password = make_password(password)
        user.save()

        # Mise à jour du groupe
        from django.contrib.auth.models import Group
        if role == 'responsable':
            group, _ = Group.objects.get_or_create(name='Responsable')
            user.groups.add(group)
        else:
            try:
                group = Group.objects.get(name='Responsable')
                user.groups.remove(group)
            except Group.DoesNotExist:
                pass

        return JsonResponse({'success': True, 'message': 'Utilisateur modifié avec succès'})

    return render(request, 'managers/user_form.html', {'user': user, 'action': 'edit'})

@login_required
@user_passes_test(is_manager)
def user_delete(request, user_id):
    """Supprimer un utilisateur"""
    user = get_object_or_404(CustomUser, id=user_id)
    
    # Empêcher la suppression de son propre compte
    if user.id == request.user.id:
        return JsonResponse({'success': False, 'error': 'Vous ne pouvez pas supprimer votre propre compte.'}, status=400)

    if request.method == 'POST':
        user.delete()
        return JsonResponse({'success': True, 'message': 'Utilisateur supprimé avec succès'})
    
    return render(request, 'managers/user_confirm_delete.html', {'user': user})
