from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.utils import timezone

class Offre(models.Model):
    STATUT_CHOICES=[
        ('proposee','Proposée'),
        ('acceptee','Acceptée'),
        ('refusee','Refusée'),
        ('retiree','Retirée'),
    ]
    prix=models.DecimalField(max_digits=10,decimal_places=2,validators=[MinValueValidator(Decimal('0.01'),"Le prix doit être strictement positif")])
    delai_jours=models.PositiveIntegerField(validators=[MinValueValidator(1,"Le délai doit être d'au moins 1 jour")])
    statut=models.CharField(max_length=20,choices=STATUT_CHOICES,default='proposee')
    date_proposition=models.DateField(auto_now_add=True)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    expedition=models.ForeignKey('ExpeditionApp.Expedition',on_delete=models.CASCADE,related_name='offres')
    transporteur=models.ForeignKey('EntrepriseApp.Entreprise',on_delete=models.CASCADE,related_name='offres')
    vehicule=models.ForeignKey('VehiculeApp.Vehicule',on_delete=models.CASCADE,related_name='offres')

    def clean(self):
        super().clean()
        if not (self.transporteur_id and self.expedition_id and self.vehicule_id):
            return
        errors={}
        nouvelle=self._state.adding

        if self.transporteur.type_entreprise!='transporteur':
            errors['transporteur']="Une offre ne peut être créée que par une entreprise de type 'transporteur'."

        if self.vehicule.entreprise_id!=self.transporteur_id:
            errors['vehicule']="Le véhicule doit appartenir à l'entreprise qui propose l'offre."

        if nouvelle and self.expedition.statut!='publiee':
            errors['expedition']="Cette expédition n'accepte plus de nouvelles offres (statut différent de 'publiee')."

        if self.statut=='proposee':
            doublon=Offre.objects.filter(expedition_id=self.expedition_id,transporteur_id=self.transporteur_id,statut='proposee').exclude(pk=self.pk)
            if doublon.exists():
                errors['statut']="Cette entreprise a déjà une offre 'proposee' active sur cette expédition."

        if nouvelle and not self.vehicule.disponible:
            errors.setdefault('vehicule',"Ce véhicule n'est pas disponible.")

        if self.vehicule.type_vehicule not in self.vehicule.CAPACITE_MAX_KG:
            errors.setdefault('vehicule',"Type de véhicule non reconnu.")

        capacite_max=self.vehicule.CAPACITE_MAX_KG.get(self.vehicule.type_vehicule)
        if capacite_max is not None and self.expedition.poids_kg>capacite_max:
            errors.setdefault('vehicule',f"Un véhicule de type '{self.vehicule.get_type_vehicule_display()}' ne peut pas transporter {self.expedition.poids_kg} kg (max {capacite_max} kg).")

        if errors:
            raise ValidationError(errors)

    def save(self,*args,**kwargs):
        self.full_clean()
        ancien_statut=None
        if self.pk:
            ancien_statut=Offre.objects.filter(pk=self.pk).values_list('statut',flat=True).first()
        with transaction.atomic():
            super().save(*args,**kwargs)
            if self.statut=='acceptee' and ancien_statut!='acceptee':
                expedition=self.expedition
                expedition.statut='attribuee'
                expedition.save(update_fields=['statut','updated_at'])
                Offre.objects.filter(expedition_id=self.expedition_id,statut='proposee').exclude(pk=self.pk).update(statut='refusee',updated_at=timezone.now())

    def __str__(self):
        return f"Offre {self.transporteur} sur {self.expedition} ({self.get_statut_display()})"
