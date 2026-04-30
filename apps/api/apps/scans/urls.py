from django.urls import path

from .views import ScanCreateView, ScanDetailView

urlpatterns = [
    path("", ScanCreateView.as_view(), name="scan-create"),
    path("<uuid:id>/", ScanDetailView.as_view(), name="scan-detail"),
]
