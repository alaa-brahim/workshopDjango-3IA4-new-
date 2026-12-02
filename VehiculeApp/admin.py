from django.contrib import admin
from .models import Vehicule
# Register your models here.

@admin.register(Vehicule)
class VehiculeAdmin(admin.ModelAdmin):
    list_display = ('immatriculation', 'type_vehicule', 'capacite_kg', 'disponible', 'entreprise')
    list_filter = ('type_vehicule', 'disponible')
    list_editable = ('capacite_kg', 'disponible')
    search_fields = ('immatriculation', 'entreprise__raison_sociale')
    list_per_page = 10
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    fieldsets = (
        ('Informations general', {'fields': ('immatriculation', 'type_vehicule', 'capacite_kg')}),
        ('Vehicule Info', {'fields': ('disponible', 'entreprise')}),
        ('Date', {'fields': ('created_at', 'updated_at')})
    )
    readonly_fields = ('created_at', 'updated_at')
