from rest_framework import serializers

from apps.analysis.models import AnalysisResult
from apps.scans.models import SEVERITY_RANK, Scan, TechnicalFinding


class FindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TechnicalFinding
        fields = ["category", "severity", "title", "description", "recommendation"]


class AiAssessmentSerializer(serializers.Serializer):
    """Structured Gemini (or future LLM) narrative; separate from heuristic summary/scores."""

    available = serializers.BooleanField()
    summary = serializers.CharField(allow_blank=True)
    geo_readiness_notes = serializers.CharField(allow_blank=True)
    strengths = serializers.ListField(child=serializers.CharField(), allow_empty=True)
    weaknesses = serializers.ListField(child=serializers.CharField(), allow_empty=True)
    model = serializers.CharField(allow_null=True, required=False)
    provider = serializers.CharField(allow_null=True, required=False)
    hint = serializers.CharField(allow_blank=True)
    llm_error = serializers.CharField(allow_null=True, required=False)


def _ai_assessment_from_analysis(analysis: AnalysisResult | None) -> dict:
    from django.conf import settings

    key_ok = bool((getattr(settings, "LLM_API_KEY", "") or "").strip())
    llm_disabled = getattr(settings, "LLM_DISABLED", False)

    empty = {
        "available": False,
        "summary": "",
        "geo_readiness_notes": "",
        "strengths": [],
        "weaknesses": [],
        "model": None,
        "provider": None,
        "hint": "",
        "llm_error": None,
    }
    if analysis is None:
        if llm_disabled:
            empty["hint"] = (
                "KI ist deaktiviert (LLM_DISABLED=true). Entferne oder setze die Variable auf false, "
                "starte den API-Server neu und führe einen neuen Scan aus."
            )
        elif not key_ok:
            empty["hint"] = "Setze LLM_API_KEY in der .env im Projektroot (API neu starten), dann erneut scannen."
        else:
            empty["hint"] = "Noch keine Analyse vorhanden. Nach Abschluss eines neuen Scans erscheint die KI-Einschätzung."
        return empty

    raw = analysis.raw_analysis or {}
    llm_err_raw = raw.get("llm_error")
    llm_err = llm_err_raw.strip()[:500] if isinstance(llm_err_raw, str) else None

    llm = raw.get("llm")
    if not isinstance(llm, dict):
        if llm_disabled:
            hint = (
                "KI ist deaktiviert (LLM_DISABLED=true). API neu starten und einen neuen Scan ausführen."
            )
        elif not key_ok:
            hint = "Es ist kein LLM_API_KEY konfiguriert."
        elif llm_err:
            hint = f"Die KI-Antwort ist fehlgeschlagen: {llm_err}"
        else:
            hint = (
                "Für diesen Scan gibt es keine gespeicherte KI-Einschätzung – meist ein Scan vom Stand "
                "vor der KI-Anbindung. Bitte dieselbe URL erneut scannen (API mit gültigem Key neu starten)."
            )
        return {
            **empty,
            "hint": hint,
            "llm_error": llm_err,
        }

    summary = str(llm.get("summary") or "").strip()
    geo_notes = str(llm.get("geo_readiness_notes") or "").strip()
    strengths_raw = llm.get("strengths") or []
    weaknesses_raw = llm.get("weaknesses") or []
    if not isinstance(strengths_raw, list):
        strengths_raw = []
    if not isinstance(weaknesses_raw, list):
        weaknesses_raw = []
    strengths = [str(s).strip() for s in strengths_raw if str(s).strip()]
    weaknesses = [str(s).strip() for s in weaknesses_raw if str(s).strip()]
    available = bool(summary or geo_notes or strengths or weaknesses)
    if not available:
        hint = llm_err or (
            "KI-Daten wurden gespeichert, sind aber leer. Prüfe die API-Logs und starte einen neuen Scan."
        )
    else:
        hint = ""
    return {
        "available": available,
        "summary": summary,
        "geo_readiness_notes": geo_notes,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "model": llm.get("model") or None,
        "provider": llm.get("provider") or None,
        "hint": hint,
        "llm_error": llm_err if not available else None,
    }


class FreeReportSerializer(serializers.Serializer):
    """Free-tier public view: scores + top findings + optional AI assessment.

    Per-page detail and full raw_analysis remain gated for a future paid tier.
    """

    scan_id = serializers.UUIDField()
    status = serializers.CharField()
    domain = serializers.CharField()
    crawled_pages = serializers.IntegerField()
    failed_pages = serializers.IntegerField()
    scoring_version = serializers.CharField()

    overall_score = serializers.IntegerField()
    technical_score = serializers.IntegerField()
    seo_score = serializers.IntegerField()
    content_score = serializers.IntegerField()
    entity_score = serializers.IntegerField()
    geo_score = serializers.IntegerField()

    summary = serializers.CharField()
    strengths = serializers.ListField(child=serializers.CharField())
    weaknesses = serializers.ListField(child=serializers.CharField())

    ai_assessment = AiAssessmentSerializer()

    top_findings = FindingSerializer(many=True)
    locked_findings_count = serializers.IntegerField()

    @classmethod
    def from_scan(cls, scan: Scan) -> dict:
        try:
            analysis: AnalysisResult | None = scan.analysis
        except AnalysisResult.DoesNotExist:
            analysis = None
        all_findings = sorted(
            scan.findings.all(),
            key=lambda f: SEVERITY_RANK.get(f.severity, 99),
        )
        top = all_findings[:3]
        ai_assessment = _ai_assessment_from_analysis(analysis)

        if analysis:
            return {
                "scan_id": scan.id,
                "status": scan.status,
                "domain": scan.project.normalized_domain,
                "crawled_pages": scan.pages_crawled,
                "failed_pages": scan.pages_failed,
                "scoring_version": analysis.scoring_version,
                "overall_score": analysis.overall_score,
                "technical_score": analysis.technical_score,
                "seo_score": analysis.seo_score,
                "content_score": analysis.content_score,
                "entity_score": analysis.entity_score,
                "geo_score": analysis.geo_score,
                "summary": analysis.summary,
                "strengths": analysis.strengths,
                "weaknesses": analysis.weaknesses,
                "ai_assessment": ai_assessment,
                "top_findings": FindingSerializer(top, many=True).data,
                "locked_findings_count": max(len(all_findings) - len(top), 0),
            }

        return {
            "scan_id": scan.id,
            "status": scan.status,
            "domain": scan.project.normalized_domain,
            "crawled_pages": scan.pages_crawled,
            "failed_pages": scan.pages_failed,
            "scoring_version": "",
            "overall_score": 0,
            "technical_score": 0,
            "seo_score": 0,
            "content_score": 0,
            "entity_score": 0,
            "geo_score": 0,
            "summary": "",
            "strengths": [],
            "weaknesses": [],
            "ai_assessment": ai_assessment,
            "top_findings": [],
            "locked_findings_count": 0,
        }
