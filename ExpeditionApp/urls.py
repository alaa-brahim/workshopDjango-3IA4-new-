
from django.urls import path
from .views import *

app_name = 'expeditions'
urlpatterns = [
    path("", ExpeditionListView.as_view(),name="Liste"),
    # "ajouter/" avant "<str:reference>/" sinon "ajouter" est pris pour une référence
    path("ajouter/", ExpeditionCreateView.as_view(),name="ajouter"),
    path("<str:reference>/", ExpeditionDetailView.as_view(),name="detail"),
    path("<str:reference>/modifier/", ExpeditionUpdateView.as_view(),name="modifier"),
    path("<str:reference>/supprimer/", ExpeditionDeleteView.as_view(),name="supprimer"),

]
