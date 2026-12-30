from django.urls import path
from . import views

urlpatterns = [
    path("datasets/", views.import_dataset, name="import"),
    path("datasets/<int:pk>/", views.summary, name="summary"),
    path("climate/", views.records, {"kind": "climate"}, name="climate"),
    path("noise/", views.records, {"kind": "noise"}, name="noise"),
    path("predictions/", views.predictions, name="predictions"),
    path("alerts/", views.alert_list, name="alerts"),
    path("api/climate/", views.records_api, {"kind": "climate"}),
    path("api/noise/", views.records_api, {"kind": "noise"}),
]
