from django.urls import path

from .views import FreeReportView

urlpatterns = [
    path("<uuid:scan_id>/free/", FreeReportView.as_view(), name="report-free"),
]
