from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.html import format_html
from .models import Expedition
from offreApp.models import Offre
# Register your models here.


class EnretardFilter(admin.SimpleListFilter):
    title = 'en retard'
    parameter_name = 'en_retard'
    def lookups(self, request, model_admin):
        return [('oui', 'Oui'), ('non', 'Non')]
    def queryset(self, request, queryset):
        if self.value() == 'oui':
            return queryset.filter(statut='publiee',date_souhaitee__lt=timezone.now().date())
        if self.value() == 'non':
            return queryset.exclude(statut='publiee',date_souhaitee__lt=timezone.now().date())
        return queryset


# Offres reçues par l'expédition, consultables mais non modifiables depuis sa fiche
class OffreInline(admin.StackedInline):
    model = Offre
    extra = 0
    fk_name = 'expedition'
    fields = ('transporteur', 'vehicule', 'prix', 'delai_jours', 'statut')
    readonly_fields = ('transporteur', 'vehicule', 'prix', 'delai_jours', 'statut')
    show_change_link = True
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Expedition)
class ExpeditionAdmin(admin.ModelAdmin):
    inlines = [OffreInline]
    list_display = ('reference', 'entreprise', 'ville_depart', 'ville_arrivee', 'poids_kg', 'date_souhaitee', 'statut', 'statut_colore')
    list_filter = ('statut', 'ville_depart', EnretardFilter)
    search_fields = ('reference', 'ville_depart', 'ville_arrivee', 'entreprise__raison_sociale')
    list_editable = ('statut',)
    ordering = ('-created_at',)
    list_per_page = 10
    date_hierarchy = 'date_souhaitee'
    fieldsets = (
        ('Informations general', {'fields': ('reference', 'entreprise', 'statut', 'statut_colore')}),
        ('Expedition Info', {'fields': ('ville_depart', 'ville_arrivee', 'poids_kg', 'date_souhaitee', 'description')}),
        ('Date', {'fields': ('created_at', 'updated_at')})
    )
    readonly_fields = ('reference', 'statut_colore', 'created_at', 'updated_at')
    actions = ['cloturer_expeditions']

    @admin.display(description='Badge')
    def statut_colore(self, obj):
        couleurs = {
            'publiee': '#0275D8', 'attribuee': '#F0AD4E', 'en_cours': '#5BC0DE',
            'livree': '#5CB85C', 'annulee': '#D9534F',
        }
        return format_html(
            '<span style="color:white;background:{};padding:3px 8px;border-radius:4px;">{}</span>',
            couleurs.get(obj.statut, '#999'), obj.get_statut_display(),
        )

    @admin.action(description='Clôturer les expéditions sélectionnées')
    def cloturer_expeditions(self,req,queryset):
        # Boucle + full_clean() + save() (et non .update()) pour déclencher les règles métier du modèle
        liste= queryset.filter(statut='en_cours')
        list_ignored=queryset.exclude(statut='en_cours').count()
        errors=[]
        nbr_success=0
        for expedition in liste:
            expedition.statut='livree'
            try:
                expedition.full_clean()
                expedition.save()
                nbr_success += 1
            except ValidationError as exc:
                errors.append(f"{expedition.reference} : {' '.join(exc.messages)}")

        if nbr_success>0:
            self.message_user(req,f"{nbr_success} expédition(s) clôturée(s) avec succès.",messages.SUCCESS)
        if list_ignored>0:
            self.message_user(req,f"{list_ignored} expédition(s) ont été ignorées car elles n'étaient pas en cours.",messages.WARNING)
        for e in errors:
            self.message_user(req,e,messages.ERROR)
