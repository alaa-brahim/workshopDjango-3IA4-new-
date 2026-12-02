from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Utilisateur, Entreprise
from VehiculeApp.models import Vehicule
# Register your models here.

admin.site.site_header = "Administration TransConnect"
admin.site.site_title = "TransConnect Admin"
admin.site.index_title = "Bienvenue dans l'administration de TransConnect"

@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    list_display = ('user_id', 'username', 'email', 'role', 'first_name', 'last_name', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_active')
    list_editable = ('first_name', 'last_name')
    search_fields = ('user_id', 'username', 'email')
    ordering = ('user_id',)
    list_per_page = 10
    date_hierarchy = 'created_at'
    fieldsets = UserAdmin.fieldsets + (
        ('Informations TransConnect', {'fields': ('role', 'telephone')}),
        ('Date', {'fields': ('created_at', 'updated_at')})
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informations TransConnect', {'classes': ('wide',), 'fields': ('email', 'first_name', 'last_name', 'role', 'telephone')}),
    )
    readonly_fields = ('created_at', 'updated_at')

class vehiculeInline(admin.TabularInline):
    model = Vehicule
    extra = 4
    fields = ('immatriculation', 'type_vehicule', 'capacite_kg', 'disponible')


@admin.register(Entreprise)
class EntrepriseAdmin(admin.ModelAdmin):
    inlines = [vehiculeInline]
    
    list_display = ('raison_sociale', 'matricule_fiscal', 'type_entreprise', 'utilisateur', 'adresse')
    search_fields = ('raison_sociale', 'matricule_fiscal', 'utilisateur__username')
    list_filter = ('type_entreprise',)
    list_per_page = 10
    date_hierarchy = 'created_at'
    list_editable = ('type_entreprise',)
    ordering = ('-created_at',)
    fieldsets = (
        ('Informations general' , {'fields': ('raison_sociale', 'matricule_fiscal')}),
        ('Entreprise Info', {'fields': ('type_entreprise', 'adresse' , 'utilisateur')}),
        ('Date', {'fields': ('created_at', 'updated_at')})

    )
    readonly_fields = ('created_at', 'updated_at')