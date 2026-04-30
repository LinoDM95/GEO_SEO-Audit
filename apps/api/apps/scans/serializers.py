from rest_framework import serializers

from .models import Scan


class ScanCreateSerializer(serializers.Serializer):
    url = serializers.URLField(max_length=2048)
    contact_email = serializers.EmailField(required=False, allow_blank=True)
    scan_type = serializers.ChoiceField(
        choices=["free", "full"], default="free", required=False
    )


class ScanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Scan
        fields = [
            "id",
            "seed_url",
            "scan_type",
            "status",
            "phase",
            "progress_percent",
            "max_pages",
            "pages_discovered",
            "pages_crawled",
            "pages_failed",
            "started_at",
            "finished_at",
            "error_message",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
