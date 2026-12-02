# Django 5.2 + uv — Cheat sheet

> **Comment chercher :** `Ctrl+F` puis le code de section (ex. `## A5`) ou un mot de la colonne *Mots-clés*.
> **Partie A** = à suivre dans l'ordre pendant le devoir. **Partie B** = référence quand tu bloques.
> Tester (`runserver`) **après chaque étape**, ne pas accumuler les erreurs.

## INDEX — « Je veux… »

| Je veux… | Aller à | Mots-clés Ctrl+F |
|---|---|---|
| Créer le projet / une app / installer Django | `## A1` | uv init, startapp |
| Configurer settings (apps, templates, langue) | `## A1` | INSTALLED_APPS, DIRS |
| Écrire un model (champs, choices, FK, Meta, `__str__`) | `## A2` | ForeignKey, choices |
| Ajouter une règle métier / validation dans le model | `## A2` | clean(, full_clean |
| Migrer la base / réparer les migrations | `## A3` | makemigrations, reset |
| Configurer l'admin (list_display, filtres, inline, action) | `## A4` | list_display, inline, TransConnect |
| **Faire un CRUD complet d'un coup (copier-coller)** | **`## A5`** | **KIT** |
| Même CRUD mais avec des fonctions (pas de classes) | `## A6` | FBV |
| Choisir un type de champ / option (`null`, `blank`, `on_delete`) | `## B1` | DecimalField, on_delete |
| Écrire une requête (filtrer, trier, compter, grouper) | `## B2` | icontains, annotate |
| Valider un formulaire (`clean_champ`, `clean`) / form simple | `## B3` | clean_, forms.Form |
| Tag ou filtre de template (date, if, for, pagination) | `## B4` | date:, forloop, page_obj |
| Login / logout / protéger une page | `## B5` | login_required, Mixin |
| CSS / images / upload de fichiers | `## B6` | static, MEDIA |
| Tester dans le shell / écrire un test | `## B7` | shell, TestCase |
| **Corriger une erreur** | **`## B8`** | copier le nom de l'erreur |
| Retrouver un exemple dans le projet workshop | `## B9` | workshop |

---
---

# PARTIE A — Pendant le devoir (dans l'ordre)

## A1 · Démarrer le projet

```bash
mkdir monProjet
cd monProjet
uv init                                   # crée pyproject.toml, .python-version, main.py
uv add "django==5.2.*"                    # crée .venv + installe Django (+ uv.lock)
uv run django-admin startproject myProject .
uv run python manage.py startapp catalogue
```
> Pas besoin d'activer le venv : `uv run` utilise `.venv` automatiquement.
> Projet existant récupéré (avec `pyproject.toml`) → `uv sync`.

### Commandes uv
| Commande | Rôle |
|---|---|
| `uv add django` / `uv add pillow` | Ajouter une dépendance (pillow = ImageField) |
| `uv remove nom` | Retirer une dépendance |
| `uv sync` | Installer tout ce qui est dans pyproject.toml / uv.lock |
| `uv run ...` | Lancer une commande dans le venv du projet |
| `uv pip list` | Voir les paquets installés |

### Commandes Django (toujours `uv run` devant)
| Commande | Rôle |
|---|---|
| `uv run python manage.py startapp nom` | Créer une app |
| `uv run python manage.py makemigrations` | Générer les migrations |
| `uv run python manage.py migrate` | Appliquer en base |
| `uv run python manage.py showmigrations` | État des migrations |
| `uv run python manage.py createsuperuser` | Créer un admin |
| `uv run python manage.py runserver` | Lancer (`runserver 8001` si port occupé) |
| `uv run python manage.py shell` | Console Python + Django |
| `uv run python manage.py check` | Vérifier la config |
| `uv run python manage.py test catalogue` | Lancer les tests |

### settings.py
```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'catalogue',                        # <-- ne pas oublier
]

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'],   # dossier templates/ à la racine
    'APP_DIRS': True,
    ...
}]

LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Tunis'

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

AUTH_USER_MODEL = 'catalogue.Utilisateur'   # seulement si user perso (AVANT le 1er migrate)
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'
```

### Checklist du devoir
- [ ] A1 projet + app + `INSTALLED_APPS` + `DIRS`
- [ ] A2 models → A3 `makemigrations` + `migrate`
- [ ] `createsuperuser` → A4 admin → vérifier dans `/admin/` + ajouter quelques données
- [ ] A5 KIT : forms, views, urls, templates
- [ ] Tester chaque page : liste, détail, ajouter, modifier, supprimer
- [ ] Bonus du sujet (recherche, auth, filtres…) → Partie B

---

## A2 · Models

```python
from decimal import Decimal
from django.db import models
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator, MinLengthValidator


class Categorie(models.Model):
    nom = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.nom


class Produit(models.Model):
    STATUT_CHOICES = [
        ('disponible', 'Disponible'),     # (valeur en base, libellé affiché)
        ('rupture', 'En rupture'),
    ]
    nom = models.CharField(max_length=100)
    prix = models.DecimalField(max_digits=10, decimal_places=2,
                               validators=[MinValueValidator(Decimal('0.01'), "Le prix doit être > 0")])
    quantite = models.PositiveIntegerField(default=0)
    date_ajout = models.DateField()
    description = models.TextField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='disponible')
    created_at = models.DateTimeField(auto_now_add=True)   # fixé à la création
    updated_at = models.DateTimeField(auto_now=True)       # mis à jour à chaque save
    categorie = models.ForeignKey(Categorie, on_delete=models.CASCADE, related_name='produits')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Produit'
        verbose_name_plural = 'Produits'
        constraints = [
            models.UniqueConstraint(fields=['nom', 'categorie'], name='unique_nom_categorie'),
            models.CheckConstraint(condition=models.Q(prix__gt=0), name='prix_positif'),
        ]

    def __str__(self):
        return self.nom

    def get_absolute_url(self):            # Create/UpdateView redirigent ici automatiquement
        return reverse('catalogue:detail', args=[self.pk])
```

### Règle métier : `clean()` et `save()`
```python
    def clean(self):
        super().clean()
        if self.statut == 'disponible' and self.quantite == 0:
            raise ValidationError({'quantite': "Un produit disponible doit avoir une quantité > 0."})
        # raise ValidationError("Erreur globale")      <- erreur non liée à un champ

    def save(self, *args, **kwargs):
        if not self.reference:              # seulement à la création
            self.reference = self._generer_ref()
        self.full_clean()                   # force validators + clean() même hors formulaire
        return super().save(*args, **kwargs)
```
> `clean()` n'est appelé que par ModelForm/admin ou `full_clean()`, **jamais par `save()` seul**.

### Référence auto (ex. `EXP-26-00001`)
```python
    reference = models.CharField(max_length=12, unique=True, editable=False)

    @classmethod
    def _generer_ref(cls):
        from django.utils import timezone
        prefix = f"EXP-{timezone.now().strftime('%y')}-"
        last = cls.objects.filter(reference__startswith=prefix).order_by('reference').last()
        compteur = int(last.reference[-5:]) + 1 if last else 1
        return f"{prefix}{compteur:05d}"
```

### Validateur personnalisé
```python
def validate_gmail(email):
    if not email.lower().endswith('@gmail.com'):
        raise ValidationError("L'email doit finir par @gmail.com")

email = models.EmailField(unique=True, validators=[validate_gmail])
code = models.CharField(max_length=8, validators=[RegexValidator(r'^\d{2}user\d{2}$', "Format AAuserNN")])
```

### User personnalisé
```python
from django.contrib.auth.models import AbstractUser

class Utilisateur(AbstractUser):
    ROLE_CHOICES = [('client', 'Client'), ('admin', 'Administrateur')]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='client')
```
+ `AUTH_USER_MODEL = 'catalogue.Utilisateur'` **avant** le premier `migrate`.
Ailleurs : `models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)` (`from django.conf import settings`)

> Types de champs, options, relations → `## B1`

---

## A3 · Migrations

```bash
uv run python manage.py makemigrations
uv run python manage.py migrate
uv run python manage.py createsuperuser
```
| Problème | Solution |
|---|---|
| `You are trying to add a non-nullable field` | Choisir option 1 et donner une valeur, ou ajouter `default=` / `null=True` |
| `no such table` | `makemigrations` + `migrate` oubliés |
| `No changes detected` | App absente d'`INSTALLED_APPS`, ou fichier `models.py` pas enregistré |

**Reset (dernier recours, données perdues) :** supprimer `db.sqlite3` + les `000X_*.py` dans `migrations/` (garder `__init__.py`) → `makemigrations` → `migrate` → `createsuperuser`

---

## A4 · Admin

```python
# catalogue/admin.py
from django.contrib import admin, messages
from django.utils.html import format_html
from .models import Categorie, Produit


class ProduitInline(admin.TabularInline):          # ou StackedInline
    model = Produit
    extra = 0
    fields = ('nom', 'prix', 'statut')
    show_change_link = True


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ('nom',)
    search_fields = ('nom',)                       # requis pour autocomplete_fields ailleurs
    inlines = [ProduitInline]


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ('nom', 'categorie', 'prix', 'quantite', 'statut', 'badge')
    list_display_links = ('nom',)
    list_filter = ('statut', 'categorie')
    search_fields = ('nom', 'categorie__nom')       # __ = traverser la FK
    list_editable = ('statut',)                     # ⚠ pas dans list_display_links
    ordering = ('-created_at',)
    list_per_page = 10
    date_hierarchy = 'date_ajout'
    readonly_fields = ('created_at', 'updated_at')
    autocomplete_fields = ('categorie',)
    actions = ['mettre_en_rupture']
    fieldsets = (
        ('Infos', {'fields': ('nom', 'categorie', 'statut')}),
        ('Stock', {'fields': ('prix', 'quantite', 'date_ajout')}),
        ('Dates', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    @admin.display(description='Badge')
    def badge(self, obj):
        couleur = 'green' if obj.statut == 'disponible' else 'red'
        return format_html('<b style="color:{}">{}</b>', couleur, obj.get_statut_display())

    @admin.action(description='Mettre en rupture')
    def mettre_en_rupture(self, request, queryset):
        n = queryset.update(statut='rupture')       # ⚠ update() ne passe pas par save()/clean()
        self.message_user(request, f"{n} produit(s) modifié(s).", messages.SUCCESS)

    def get_readonly_fields(self, request, obj=None):   # bloquer selon l'objet
        if obj and obj.statut == 'rupture':
            return self.readonly_fields + ('prix',)
        return self.readonly_fields
```
Sans décorateur : `admin.site.register(Produit, ProduitAdmin)`

### Filtre personnalisé
```python
class StockFaibleFilter(admin.SimpleListFilter):
    title = 'stock faible'
    parameter_name = 'stock_faible'
    def lookups(self, request, model_admin):
        return [('oui', 'Oui'), ('non', 'Non')]
    def queryset(self, request, queryset):
        if self.value() == 'oui':
            return queryset.filter(quantite__lt=5)
        if self.value() == 'non':
            return queryset.filter(quantite__gte=5)
        return queryset
# list_filter = ('statut', StockFaibleFilter)
```

### Titres de l'admin
```python
admin.site.site_header = "Mon Admin"
admin.site.site_title = "Mon site"
admin.site.index_title = "Tableau de bord"
```

### Exemples du workshop (TransConnect) — option par option

| Option (PDF admin.py) | Exemple réel | Fichier |
|---|---|---|
| `@admin.register(Modele)` | `@admin.register(Expedition)` | `ExpeditionApp/admin.py:37` |
| `list_display` (+ méthode) | `('reference', 'entreprise', …, 'statut', 'statut_colore')` | `ExpeditionApp/admin.py:40` |
| `list_filter` (+ filtre perso) | `('statut', 'ville_depart', EnretardFilter)` | `ExpeditionApp/admin.py:41` |
| `search_fields` avec `__` | `('reference', …, 'entreprise__raison_sociale')` | `ExpeditionApp/admin.py:42` |
| `list_editable` | `('capacite_kg', 'disponible')` | `VehiculeApp/admin.py:9` |
| `ordering` / `list_per_page` | `('-created_at',)` / `10` | tous les admin.py |
| `date_hierarchy` (chaîne !) | `'date_souhaitee'` | `ExpeditionApp/admin.py:46` |
| `fields` (dans un inline) | `('immatriculation', 'type_vehicule', 'capacite_kg', 'disponible')` | `EntrepriseApp/admin.py:32` |
| `fieldsets` | 3 sections Infos / Expédition / Date | `ExpeditionApp/admin.py:47` |
| `fieldsets` + `add_fieldsets` (user perso) | `UserAdmin.fieldsets + (...)` | `EntrepriseApp/admin.py:20` |
| `readonly_fields` | `('reference', 'statut_colore', 'created_at', 'updated_at')` | `ExpeditionApp/admin.py:52` |
| `get_readonly_fields` (dynamique) | prix/délai bloqués si l'offre est acceptée | `offreApp/admin.py:39` |
| `autocomplete_fields` | `('expedition', 'transporteur', 'vehicule')` | `offreApp/admin.py:29` |
| `TabularInline` | véhicules dans la fiche Entreprise | `EntrepriseApp/admin.py:29` |
| `StackedInline` + `fk_name` | offres dans la fiche Expédition (lecture seule) | `ExpeditionApp/admin.py:24` |
| `@admin.display` (badge HTML) | `statut_colore` + `format_html` | `ExpeditionApp/admin.py:55` |
| `@admin.action` (méthode) | clôturer : `full_clean()` + `save()` | `ExpeditionApp/admin.py:66` |
| `@admin.action` (fonction) | export CSV | `offreApp/admin.py:9` |
| `message_user` + niveaux | `messages.SUCCESS / WARNING / ERROR` | `ExpeditionApp/admin.py:83` |
| `site_header / site_title / index_title` | `"Administration TransConnect"` | `EntrepriseApp/admin.py:7` |
| AdminSite perso + page custom | `/admin/health-check/` | `myProject/admin_site.py`, `myProject/apps.py` |

#### autocomplete_fields → `search_fields` obligatoire chez le modèle lié
```python
# offreApp/admin.py
autocomplete_fields = ('expedition', 'transporteur', 'vehicule')
# donc il FAUT un search_fields dans :
#   ExpeditionAdmin  -> search_fields = ('reference', ...)          (Expedition)
#   EntrepriseAdmin  -> search_fields = ('raison_sociale', ...)     (transporteur = Entreprise)
#   VehiculeAdmin    -> search_fields = ('immatriculation', ...)    (Vehicule)
```

#### Inline en lecture seule (EntrepriseApp → Vehicule, Expedition → Offre)
```python
class vehiculeInline(admin.TabularInline):        # Vehicule a une FK 'entreprise' → va dans EntrepriseAdmin
    model = Vehicule
    extra = 4
    fields = ('immatriculation', 'type_vehicule', 'capacite_kg', 'disponible')

class OffreInline(admin.StackedInline):           # Offre a une FK 'expedition' → va dans ExpeditionAdmin
    model = Offre
    extra = 0
    fk_name = 'expedition'
    fields = ('transporteur', 'vehicule', 'prix', 'delai_jours', 'statut')
    readonly_fields = fields                      # tout en lecture seule
    show_change_link = True                       # lien vers la fiche de l'offre
    can_delete = False
    def has_add_permission(self, request, obj=None):
        return False                              # pas de bouton « Ajouter »
```

#### User perso : hériter de `UserAdmin` (et pas `ModelAdmin`)
```python
from django.contrib.auth.admin import UserAdmin

@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (                 # page modification
        ('Informations TransConnect', {'fields': ('role', 'telephone')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (         # page « Ajouter » (mot de passe x2)
        ('Informations TransConnect', {'classes': ('wide',), 'fields': ('email', 'role', 'telephone')}),
    )
```

#### Action qui respecte les règles métier (pas de `.update()`)
```python
@admin.action(description='Clôturer les expéditions sélectionnées')
def cloturer_expeditions(self, request, queryset):
    ok = 0
    for exp in queryset.filter(statut='en_cours'):
        exp.statut = 'livree'
        try:
            exp.full_clean()                  # appelle clean() du model
            exp.save()
            ok += 1
        except ValidationError as e:
            self.message_user(request, f"{exp.reference} : {' '.join(e.messages)}", messages.ERROR)
    if ok:
        self.message_user(request, f"{ok} expédition(s) clôturée(s).", messages.SUCCESS)
```

#### Action en fonction (hors classe) : export CSV
```python
@admin.action(description="Exporter la sélection en CSV")
def exporter_offres_csv(modeladmin, request, queryset):   # modeladmin au lieu de self
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="offres.csv"'
    writer = csv.writer(response)
    writer.writerow(['reference_expedition', 'transporteur', 'prix', 'statut'])
    for o in queryset.select_related('expedition', 'transporteur'):
        writer.writerow([o.expedition.reference, o.transporteur.raison_sociale, o.prix, o.statut])
    return response
# dans OffreAdmin : actions = [exporter_offres_csv]   (la fonction, pas une chaîne)
```

#### Options du PDF pas encore utilisées → comment les écrire sur TransConnect
```python
# ExpeditionAdmin
list_display_links = ('reference',)            # ⚠ 'statut' est dans list_editable → ne pas le mettre ici
list_select_related = ('entreprise',)
empty_value_display = '-vide-'
radio_fields = {'statut': admin.HORIZONTAL}     # statut a des choices
save_on_top = True

@admin.display(description='Nb offres')
def nb_offres(self, obj):
    return obj.offres.count()                   # related_name='offres'

@admin.display(description='En retard', boolean=True)   # icône ✔ / ✘
def en_retard(self, obj):
    return obj.statut == 'publiee' and obj.date_souhaitee < timezone.now().date()

@admin.display(description='Badge', ordering='statut')  # colonne triable
def statut_colore(self, obj): ...

# EntrepriseAdmin
@admin.display(description='Nb véhicules')
def nb_vehicules(self, obj):
    return obj.vehicules.count()                # related_name='vehicules'

# vehiculeInline
max_num = 10

# VehiculeAdmin
raw_id_fields = ('entreprise',)                 # ⚠ pas en même temps que autocomplete_fields sur ce champ

# OffreAdmin
list_select_related = ('expedition', 'transporteur', 'vehicule')
```
> `prepopulated_fields` : pas de `SlugField` dans TransConnect. `filter_horizontal` / `filter_vertical` : aucun `ManyToManyField` dans TransConnect → impossible ici.

---

## A5 · KIT CRUD complet (copier-coller)

> **Adapter en 30 s :** coller chaque bloc, puis `Ctrl+H` (cocher *Aa* = respecter la casse) :
> 1. `Produit` → ton model (ex. `Livre`)
> 2. `produit` → ton model en minuscule (ex. `livre`) — change aussi `produits` → `livres`
> 3. `catalogue` → ton app
> Puis adapter la liste `fields` et les colonnes des templates.

### 1) `catalogue/forms.py`
```python
from django import forms
from .models import Produit


class ProduitForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = ['nom', 'categorie', 'prix', 'quantite', 'date_ajout', 'description', 'statut']
        widgets = {
            'date_ajout': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
```

### 2) `catalogue/views.py`
```python
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from .forms import ProduitForm
from .models import Produit


class ProduitListView(ListView):
    model = Produit
    template_name = 'catalogue/liste.html'
    context_object_name = 'produits'
    paginate_by = 10

    def get_queryset(self):
        qs = Produit.objects.select_related('categorie')
        q = self.request.GET.get('q')                 # recherche ?q=...
        if q:
            qs = qs.filter(nom__icontains=q)
        return qs


class ProduitDetailView(DetailView):
    model = Produit
    template_name = 'catalogue/detail.html'
    context_object_name = 'produit'


class ProduitCreateView(CreateView):
    model = Produit
    form_class = ProduitForm
    template_name = 'catalogue/form.html'
    # redirection : get_absolute_url() du model (sinon success_url = reverse_lazy(...))

    def form_valid(self, form):
        messages.success(self.request, "Ajouté avec succès.")
        return super().form_valid(form)


class ProduitUpdateView(UpdateView):
    model = Produit
    form_class = ProduitForm
    template_name = 'catalogue/form.html'

    def form_valid(self, form):
        messages.success(self.request, "Modifié avec succès.")
        return super().form_valid(form)


class ProduitDeleteView(DeleteView):
    model = Produit
    template_name = 'catalogue/confirm_delete.html'
    context_object_name = 'produit'
    success_url = reverse_lazy('catalogue:liste')

    def form_valid(self, form):
        messages.success(self.request, "Supprimé.")
        return super().form_valid(form)
```

### 3) `catalogue/urls.py` (fichier à créer)
```python
from django.urls import path
from . import views

app_name = 'catalogue'
urlpatterns = [
    path('', views.ProduitListView.as_view(), name='liste'),
    path('ajouter/', views.ProduitCreateView.as_view(), name='ajouter'),
    path('<int:pk>/', views.ProduitDetailView.as_view(), name='detail'),
    path('<int:pk>/modifier/', views.ProduitUpdateView.as_view(), name='modifier'),
    path('<int:pk>/supprimer/', views.ProduitDeleteView.as_view(), name='supprimer'),
]
```

### 4) `myProject/urls.py`
```python
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('catalogue/', include('catalogue.urls')),
    path('', RedirectView.as_view(url='/catalogue/')),     # accueil -> liste
]
```

### 5) `templates/base.html`
```html
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <title>{% block title %}Mon site{% endblock %}</title>
    <style>
        body { font-family: sans-serif; max-width: 1000px; margin: 20px auto; padding: 0 15px; }
        nav a { margin-right: 15px; }
        table { border-collapse: collapse; width: 100%; margin-bottom: 15px; }
        th, td { border: 1px solid #ccc; padding: 6px; text-align: left; }
        .success { background: #d4edda; padding: 8px; }
        .error { background: #f8d7da; padding: 8px; }
        .errorlist { color: #c00; }
    </style>
</head>
<body>
    <nav>
        <a href="{% url 'catalogue:liste' %}">Liste</a>
        <a href="{% url 'catalogue:ajouter' %}">Ajouter</a>
        <a href="{% url 'admin:index' %}">Admin</a>
    </nav>
    <hr>
    {% for message in messages %}
        <p class="{{ message.tags }}">{{ message }}</p>
    {% endfor %}
    {% block content %}{% endblock %}
</body>
</html>
```

### 6) `templates/catalogue/liste.html`
```html
{% extends 'base.html' %}
{% block title %}Liste{% endblock %}
{% block content %}
<h1>Liste des produits</h1>

<form method="get">
    <input name="q" value="{{ request.GET.q }}" placeholder="Rechercher...">
    <button>Chercher</button>
</form>

<p><a href="{% url 'catalogue:ajouter' %}">+ Ajouter</a></p>
<table>
    <tr><th>Nom</th><th>Catégorie</th><th>Prix</th><th>Statut</th><th>Actions</th></tr>
    {% for produit in produits %}
    <tr>
        <td><a href="{% url 'catalogue:detail' produit.pk %}">{{ produit.nom }}</a></td>
        <td>{{ produit.categorie }}</td>
        <td>{{ produit.prix }}</td>
        <td>{{ produit.get_statut_display }}</td>
        <td>
            <a href="{% url 'catalogue:modifier' produit.pk %}">Modifier</a> |
            <a href="{% url 'catalogue:supprimer' produit.pk %}">Supprimer</a>
        </td>
    </tr>
    {% empty %}
    <tr><td colspan="5">Aucun élément.</td></tr>
    {% endfor %}
</table>

{% if page_obj.has_other_pages %}
    {% if page_obj.has_previous %}<a href="?page={{ page_obj.previous_page_number }}">«</a>{% endif %}
    Page {{ page_obj.number }} / {{ page_obj.paginator.num_pages }}
    {% if page_obj.has_next %}<a href="?page={{ page_obj.next_page_number }}">»</a>{% endif %}
{% endif %}
{% endblock %}
```

### 7) `templates/catalogue/detail.html`
```html
{% extends 'base.html' %}
{% block title %}{{ produit }}{% endblock %}
{% block content %}
<h1>{{ produit.nom }}</h1>
<p>
    <a href="{% url 'catalogue:modifier' produit.pk %}">Modifier</a> |
    <a href="{% url 'catalogue:supprimer' produit.pk %}">Supprimer</a>
</p>
<table>
    <tr><th>Catégorie</th><td>{{ produit.categorie }}</td></tr>
    <tr><th>Prix</th><td>{{ produit.prix }} TND</td></tr>
    <tr><th>Quantité</th><td>{{ produit.quantite }}</td></tr>
    <tr><th>Date d'ajout</th><td>{{ produit.date_ajout|date:"d/m/Y" }}</td></tr>
    <tr><th>Statut</th><td>{{ produit.get_statut_display }}</td></tr>
    <tr><th>Description</th><td>{{ produit.description|default:"-" }}</td></tr>
</table>
<a href="{% url 'catalogue:liste' %}">Retour à la liste</a>
{% endblock %}
```

### 8) `templates/catalogue/form.html` (ajout ET modification)
```html
{% extends 'base.html' %}
{% block title %}{% if object %}Modifier{% else %}Ajouter{% endif %}{% endblock %}
{% block content %}
<h1>{% if object %}Modifier « {{ object }} »{% else %}Ajouter{% endif %}</h1>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Enregistrer</button>
    <a href="{% if object %}{% url 'catalogue:detail' object.pk %}{% else %}{% url 'catalogue:liste' %}{% endif %}">Annuler</a>
</form>
{% endblock %}
```

### 9) `templates/catalogue/confirm_delete.html`
```html
{% extends 'base.html' %}
{% block title %}Supprimer{% endblock %}
{% block content %}
<h1>Supprimer « {{ produit }} » ?</h1>
<form method="post">
    {% csrf_token %}
    <button type="submit">Confirmer la suppression</button>
    <a href="{% url 'catalogue:detail' produit.pk %}">Annuler</a>
</form>
{% endblock %}
```

### Variantes fréquentes
| Besoin | Modification |
|---|---|
| URL par un champ texte (ex. `reference`) au lieu de `pk` | URL `<str:reference>/` + dans Detail/Update/Delete : `slug_field = 'reference'` et `slug_url_kwarg = 'reference'` + templates `produit.reference` |
| Afficher les objets liés dans le détail | `{% for p in categorie.produits.all %}` ou `get_context_data` (voir dessous) |
| Ne montrer que certains objets | `get_queryset()` → `.filter(statut='disponible')` |
| Filtrer une liste déroulante du form | `__init__` du form (`## B3`) |
| Champ rempli automatiquement (user connecté…) | `form_valid` : `form.instance.auteur = self.request.user` |
| Redirection vers la liste après ajout | `success_url = reverse_lazy('catalogue:liste')` |
| Réservé aux connectés | `class ProduitCreateView(LoginRequiredMixin, CreateView)` (`## B5`) |

```python
# Données en plus dans le template
def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    context['autres'] = Produit.objects.filter(categorie=self.object.categorie).exclude(pk=self.object.pk)
    return context
```

### Noms par défaut (si on n'écrit pas `template_name` / `context_object_name`)
| Vue | Template par défaut | Variable(s) |
|---|---|---|
| ListView | `catalogue/produit_list.html` | `object_list`, `produit_list`, `page_obj` |
| DetailView | `catalogue/produit_detail.html` | `object`, `produit` |
| CreateView / UpdateView | `catalogue/produit_form.html` | `form` (+ `object` en Update) |
| DeleteView | `catalogue/produit_confirm_delete.html` | `object`, `produit` |

> `reverse_lazy` pour un **attribut de classe**, `reverse` **dans une méthode**.

---

## A6 · Variante FBV (si le sujet demande des fonctions)

```python
# catalogue/views.py
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from .forms import ProduitForm
from .models import Produit


def liste(request):
    produits = Produit.objects.select_related('categorie')
    q = request.GET.get('q')
    if q:
        produits = produits.filter(nom__icontains=q)
    return render(request, 'catalogue/liste.html', {'produits': produits})


def detail(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    return render(request, 'catalogue/detail.html', {'produit': produit})


def ajouter(request):
    form = ProduitForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        produit = form.save()
        messages.success(request, "Ajouté avec succès.")
        return redirect('catalogue:detail', pk=produit.pk)
    return render(request, 'catalogue/form.html', {'form': form})


def modifier(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    form = ProduitForm(request.POST or None, request.FILES or None, instance=produit)   # instance = modif
    if form.is_valid():
        form.save()
        messages.success(request, "Modifié avec succès.")
        return redirect('catalogue:detail', pk=pk)
    return render(request, 'catalogue/form.html', {'form': form, 'object': produit})


def supprimer(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    if request.method == 'POST':
        produit.delete()
        messages.success(request, "Supprimé.")
        return redirect('catalogue:liste')
    return render(request, 'catalogue/confirm_delete.html', {'produit': produit})
```
```python
# catalogue/urls.py
urlpatterns = [
    path('', views.liste, name='liste'),
    path('ajouter/', views.ajouter, name='ajouter'),
    path('<int:pk>/', views.detail, name='detail'),
    path('<int:pk>/modifier/', views.modifier, name='modifier'),
    path('<int:pk>/supprimer/', views.supprimer, name='supprimer'),
]
```
> Les templates de `## A5` marchent tels quels avec ces fonctions (sauf pagination : utiliser `Paginator`, voir `## B4`).

Champ non présent dans le form :
```python
obj = form.save(commit=False)
obj.auteur = request.user
obj.save()
form.save_m2m()        # seulement s'il y a des ManyToMany
```

---
---

# PARTIE B — Référence

## B1 · Champs, options, relations

| Champ | Usage |
|---|---|
| `CharField(max_length=...)` | Texte court (**max_length obligatoire**) |
| `TextField()` | Texte long |
| `IntegerField()` / `PositiveIntegerField()` | Entier / entier ≥ 0 |
| `DecimalField(max_digits, decimal_places)` | Prix, poids (précis) |
| `FloatField()` | Réel approximatif |
| `BooleanField(default=False)` | Vrai/faux |
| `DateField()` / `DateTimeField()` / `TimeField()` | Date / date+heure / heure |
| `EmailField()` / `URLField()` / `SlugField()` | Texte validé |
| `ImageField(upload_to='img/')` | Image (`uv add pillow`) |
| `FileField(upload_to='docs/')` | Fichier |

| Option | Effet |
|---|---|
| `null=True` | NULL autorisé **en base** |
| `blank=True` | Vide autorisé **dans les formulaires** |
| `default=...` | Valeur par défaut |
| `unique=True` | Unique en base |
| `choices=LISTE` | Liste déroulante → `obj.get_<champ>_display()` |
| `editable=False` | Caché dans forms/admin |
| `verbose_name="..."` | Libellé affiché |
| `help_text="..."` | Aide sous le champ |
| `validators=[...]` | Validations en plus |
| `primary_key=True` | Clé primaire perso |
| `auto_now_add=True` / `auto_now=True` | Date à la création / à chaque save |

```python
# 1 → N  (une catégorie a plusieurs produits)
categorie = models.ForeignKey(Categorie, on_delete=models.CASCADE, related_name='produits')
# 1 → 1
profil = models.OneToOneField(Utilisateur, on_delete=models.CASCADE, related_name='profil')
# N → N
tags = models.ManyToManyField(Tag, blank=True, related_name='produits')
# Model d'une autre app (évite les imports circulaires)
entreprise = models.ForeignKey('EntrepriseApp.Entreprise', on_delete=models.CASCADE)
```
| `on_delete` | Quand le parent est supprimé |
|---|---|
| `CASCADE` | Supprime aussi les enfants |
| `PROTECT` | Interdit la suppression (`ProtectedError`) |
| `SET_NULL` | Met NULL (**nécessite `null=True`**) |
| `SET_DEFAULT` | Valeur par défaut |

Accès inverse : `categorie.produits.all()` (sans `related_name` : `categorie.produit_set.all()`)

---

## B2 · ORM (requêtes)

```python
Produit.objects.all()
Produit.objects.filter(statut='disponible')
Produit.objects.exclude(statut='rupture')
Produit.objects.get(pk=1)                 # 1 seul, sinon DoesNotExist / MultipleObjectsReturned
Produit.objects.filter(...).first() / .last() / .count() / .exists()
Produit.objects.order_by('-prix', 'nom')  # - = décroissant
Produit.objects.all()[:5]                 # LIMIT 5

p = Produit.objects.create(nom='Stylo', ...)
p.prix = 3; p.save()
p.delete()
Produit.objects.filter(statut='rupture').update(quantite=0)   # ⚠ ne passe pas par save()/clean()
obj, created = Produit.objects.get_or_create(nom='X', defaults={...})
```

| Lookup | Exemple |
|---|---|
| `exact` / `iexact` | `nom__iexact='stylo'` |
| `contains` / `icontains` | `nom__icontains='sty'` |
| `startswith` / `endswith` | `reference__startswith='EXP-26'` |
| `gt`, `gte`, `lt`, `lte` | `prix__gte=100` |
| `in` | `statut__in=['disponible', 'rupture']` |
| `range` | `date_ajout__range=(d1, d2)` |
| `isnull` | `categorie__isnull=True` |
| `year`, `month`, `day` | `created_at__year=2026` |
| Traverser une relation | `categorie__nom__icontains='bur'` |

```python
from django.db.models import Q, F, Count, Sum, Avg, Max, Min

Produit.objects.filter(Q(statut='disponible') | Q(prix__lt=10))   # OU
Produit.objects.filter(~Q(statut='rupture'))                      # NON
Produit.objects.filter(quantite__lt=F('seuil'))                   # comparer 2 champs
Produit.objects.update(prix=F('prix') * 1.1)                      # +10 %

Categorie.objects.annotate(nb=Count('produits')).filter(nb=0)     # par objet
Produit.objects.aggregate(total=Sum('prix'), moyenne=Avg('prix')) # -> dict
Produit.objects.values('statut').annotate(nb=Count('id'))         # GROUP BY

Produit.objects.select_related('categorie')      # FK / OneToOne (JOIN, 1 requête)
Categorie.objects.prefetch_related('produits')   # FK inverse / ManyToMany
print(Produit.objects.filter(...).query)         # voir le SQL
```

---

## B3 · Forms avancé

```python
class ProduitForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = '__all__'                       # ou exclude = ['statut']
        labels = {'nom': 'Nom du produit'}

    def __init__(self, *args, **kwargs):         # filtrer une liste déroulante
        super().__init__(*args, **kwargs)
        self.fields['categorie'].queryset = Categorie.objects.filter(active=True)
        self.fields['description'].required = False

    def clean_prix(self):                        # validation d'UN champ : clean_<champ>
        prix = self.cleaned_data['prix']
        if prix > 10000:
            raise forms.ValidationError("Prix trop élevé.")
        return prix                              # ⚠ toujours retourner la valeur

    def clean(self):                             # validation de PLUSIEURS champs
        cleaned = super().clean()
        if cleaned.get('statut') == 'disponible' and cleaned.get('quantite') == 0:
            self.add_error('quantite', "Quantité requise si disponible.")
        return cleaned
```

Form simple (pas lié à un model : recherche, contact) :
```python
class RechercheForm(forms.Form):
    q = forms.CharField(max_length=50, required=False, label='Recherche')
    statut = forms.ChoiceField(choices=[('', 'Tous')] + Produit.STATUT_CHOICES, required=False)
    prix_max = forms.DecimalField(required=False)
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
# vue : form = RechercheForm(request.GET or None); if form.is_valid(): form.cleaned_data['q']
```

Widgets utiles : `TextInput`, `Textarea`, `NumberInput`, `EmailInput`, `PasswordInput`, `DateInput(attrs={'type':'date'})`, `Select`, `RadioSelect`, `CheckboxSelectMultiple`, `FileInput`

---

## B4 · Templates : tags, filtres, rendu

| Tag | Exemple |
|---|---|
| `if / elif / else` | `{% if p.statut == 'disponible' and user.is_staff %}` |
| `for / empty` | `forloop.counter`, `forloop.first`, `forloop.last` |
| `url` | `{% url 'catalogue:detail' p.pk %}` |
| `with` | `{% with total=produits.count %}{{ total }}{% endwith %}` |
| `include` | `{% include 'partials/menu.html' %}` |
| `csrf_token` | Obligatoire dans tout `<form method="post">` |
| `load static` | Puis `{% static 'img/logo.png' %}` |
| Commentaire | `{# court #}` ou `{% comment %}...{% endcomment %}` |

| Filtre | Résultat |
|---|---|
| `{{ d\|date:"d/m/Y H:i" }}` | 01/11/2026 14:30 |
| `{{ x\|default:"-" }}` | "-" si vide |
| `{{ t\|upper }}` `lower` `title` `capfirst` | Casse |
| `{{ t\|truncatechars:30 }}` `truncatewords:5` | Couper |
| `{{ liste\|length }}` | Taille |
| `{{ prix\|floatformat:2 }}` | 2 décimales |
| `{{ n\|add:1 }}` | Addition |
| `{{ t\|linebreaks }}` | Retours à la ligne → `<p>` |
| `{{ html\|safe }}` | Ne pas échapper le HTML |
| `{{ n\|pluralize }}` | "s" si n > 1 |
| `{{ d\|timesince }}` | "il y a 3 jours" |

Formulaire champ par champ :
```html
{{ form.non_field_errors }}
{% for field in form %}
    <div>{{ field.label_tag }} {{ field }} {{ field.errors }}</div>
{% endfor %}
```
Upload de fichier : `<form method="post" enctype="multipart/form-data">`

Pagination en FBV :
```python
from django.core.paginator import Paginator
page_obj = Paginator(produits, 10).get_page(request.GET.get('page'))
return render(request, 'catalogue/liste.html', {'produits': page_obj, 'page_obj': page_obj})
```

---

## B5 · Authentification

```python
# myProject/urls.py
path('accounts/', include('django.contrib.auth.urls')),   # login, logout, password_change...
```
```html
<!-- templates/registration/login.html  (chemin imposé) -->
{% extends 'base.html' %}
{% block content %}
<form method="post">{% csrf_token %}{{ form.as_p }}<button>Connexion</button></form>
{% endblock %}
```
Dans `base.html` :
```html
{% if user.is_authenticated %}
    Bonjour {{ user.username }}
    <form method="post" action="{% url 'logout' %}" style="display:inline">
        {% csrf_token %}<button>Déconnexion</button>
    </form>
{% else %}
    <a href="{% url 'login' %}">Connexion</a>
{% endif %}
```
> ⚠ Django 5 : **logout = POST obligatoire** (formulaire, pas un lien).

```python
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

@login_required
def ajouter(request): ...

class ProduitCreateView(LoginRequiredMixin, CreateView): ...     # mixin EN PREMIER

class ProduitUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    def test_func(self):                                         # seul le propriétaire
        return self.get_object().auteur == self.request.user
```
Inscription :
```python
# forms.py
from django.contrib.auth.forms import UserCreationForm
class InscriptionForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Utilisateur                  # ou User
        fields = ('username', 'email')

# views.py
class InscriptionView(CreateView):
    form_class = InscriptionForm
    template_name = 'registration/inscription.html'
    success_url = reverse_lazy('login')
```
Filtrer par utilisateur : `Produit.objects.filter(auteur=self.request.user)`

---

## B6 · Static & Media

```
static/css/style.css   ->   {% load static %}  <link rel="stylesheet" href="{% static 'css/style.css' %}">
```
Media (fichiers uploadés), dans `myProject/urls.py` :
```python
from django.conf import settings
from django.conf.urls.static import static
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)   # dev seulement
```
- Model : `image = models.ImageField(upload_to='produits/', blank=True)` + `uv add pillow`
- Form : `enctype="multipart/form-data"` + `request.FILES` (FBV)
- Template : `{% if p.image %}<img src="{{ p.image.url }}" width="150">{% endif %}`

---

## B7 · Shell & Tests

```python
# uv run python manage.py shell
from catalogue.models import Produit
Produit.objects.count()
p = Produit.objects.first(); p.categorie; p.categorie.produits.all()
```
```python
# catalogue/tests.py      ->  uv run python manage.py test catalogue
from django.test import TestCase
from django.urls import reverse
from .models import Categorie, Produit

class ProduitTests(TestCase):
    def setUp(self):
        self.cat = Categorie.objects.create(nom='Bureau')
        self.p = Produit.objects.create(nom='Stylo', prix=2, quantite=5, date_ajout='2026-11-01', categorie=self.cat)

    def test_liste(self):
        r = self.client.get(reverse('catalogue:liste'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Stylo')

    def test_ajouter(self):
        r = self.client.post(reverse('catalogue:ajouter'), {
            'nom': 'Cahier', 'categorie': self.cat.pk, 'prix': '4.5', 'quantite': 3,
            'date_ajout': '2026-11-01', 'statut': 'disponible'})
        self.assertEqual(Produit.objects.count(), 2)
```

---

## B8 · Erreurs fréquentes

| Erreur | Cause → Solution |
|---|---|
| `'django-admin' n'est pas reconnu` / `No module named django` | `uv run` oublié, ou `uv add django` / `uv sync` pas fait |
| `TemplateDoesNotExist` | Chemin faux, `DIRS` manquant, majuscule dans le nom du dossier |
| `NoReverseMatch` | `name=` faux, `app_name:` oublié, argument manquant dans `{% url %}` |
| `no such table` / `no such column` | `makemigrations` + `migrate` |
| `No changes detected` | App absente d'`INSTALLED_APPS` |
| `ModuleNotFoundError: catalogue` | Nom d'app mal écrit dans `INSTALLED_APPS` / `include()` |
| Model absent de l'admin | `@admin.register` oublié |
| `CSRF verification failed` | `{% csrf_token %}` oublié |
| Form jamais valide, sans erreur visible | Afficher `{{ form.errors }}` ; champ requis absent de `fields` |
| `You are trying to add a non-nullable field` | `default=...` ou `null=True`, ou option 1 dans le prompt |
| `Reverse accessor clashes` | 2 FK vers le même model → `related_name` différents |
| `DoesNotExist` | `.get()` sans résultat → `get_object_or_404` |
| `ImproperlyConfigured: No URL to redirect to` | `success_url` ou `get_absolute_url()` manquant |
| `ajouter/` donne 404 | Placée **après** `<str:...>/` → la mettre avant |
| `Field 'id' expected a number` | URL `<int:pk>` mais chaîne passée |
| `__str__ returned non-string` | Retourner `str(...)` |
| Date vide dans le form de modification | `DateInput(format='%Y-%m-%d')` avec `type=date` |
| `AUTH_USER_MODEL refers to model ... not installed` | Changé après migrations → reset (`## A3`) |
| `E108` / `E116` dans l'admin | Nom de champ faux dans `list_display` / `list_filter` |
| `E035` / `admin.E039` autocomplete | `search_fields` manquant dans l'admin du model lié |
| `Port already in use` | `runserver 8001` |

---

## B9 · Exemples dans le projet workshop

| Besoin | Fichier |
|---|---|
| Model complet (choices, validators, clean, save, ref auto) | `ExpeditionApp/models.py` |
| User personnalisé + Manager | `EntrepriseApp/models.py` |
| Règles métier complexes + transaction | `offreApp/models.py` |
| Admin : inline, filtre perso, action, badge, fieldsets | `ExpeditionApp/admin.py` |
| Admin : export CSV, readonly dynamique, autocomplete | `offreApp/admin.py` |
| AdminSite perso + page custom | `myProject/admin_site.py`, `myProject/apps.py` |
| ModelForm + queryset filtré + widget date | `ExpeditionApp/forms.py` |
| CBV CRUD par `reference` (slug) + messages | `ExpeditionApp/views.py` (FBV en commentaire) |
| URLs avec namespace + ordre | `ExpeditionApp/urls.py` |
| Templates base / liste / détail / form / delete | `templates/` |
| Tests du CRUD | `ExpeditionApp/tests.py` |
