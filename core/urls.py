from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('add-client/', views.add_client, name='add_client'),
    path('settings/', views.settings_view, name='settings'),
    path('ajax/add-ecole/', views.add_ecole_ajax, name='add_ecole_ajax'),
    path('ajax/add-filiere/', views.add_filiere_ajax, name='add_filiere_ajax'),

    path('manager/dashboard/', views.manager_dashboard, name='manager_dashboard'),
    path('manager/export/', views.export_view, name='manager_export'),
    # Gestion des utilisateurs (Manager)
    path('manager/users/', views.user_list, name='user_list'),
    path('manager/users/add/', views.user_add, name='user_add'),
    path('manager/users/edit/<int:user_id>/', views.user_edit, name='user_edit'),
    path('manager/users/delete/<int:user_id>/', views.user_delete, name='user_delete'),

]