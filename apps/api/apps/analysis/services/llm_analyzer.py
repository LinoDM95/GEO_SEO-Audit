from __future__ import annotations

import json
import logging
import re
from typing import Any

from django.conf import settings

from apps.scans.models import CrawledPage, Scan

from .geo_analyzer import GeoFindings

logger = logging.getLogger(__name__)

_MAX_PAGES_IN_PROMPT = 8
_MAX_TEXT_SNIPPET = 1200


def enrich_analysis_with_llm(
    scan: Scan,
    pages: list[CrawledPage],
    geo: GeoFindings,
) -> tuple[dict[str, Any] | None, str | None]:
    """Gemini pass when LLM_API_KEY is set (and LLM_DISABLED is false).

    Returns (insights_dict, error_message). error_message is set only on failed API calls.
    """
    if getattr(settings, "LLM_DISABLED", False):
        return None, None
    api_key = (getattr(settings, "LLM_API_KEY", None) or "").strip()
    if not api_key:
        return None, None

    prompt = _build_prompt(scan, pages, geo)
    model_override = (getattr(settings, "LLM_MODEL", None) or "").strip()
    model_id = model_override or getattr(
        settings,
        "LLM_DEFAULT_GEMINI_MODEL",
        "gemini-2.5-pro",
    )

    try:
        raw_text = _generate_gemini_json_text(api_key=api_key, model_id=model_id, prompt=prompt)
        data = _parse_json_object(raw_text)
        normalized = _normalize_insights(data)
        if not normalized:
            err = "KI-Antwort ohne nutzbare Inhalte (alle Felder leer)."
            logger.warning("%s scan_id=%s", err, scan.id)
            return None, err
        normalized["model"] = model_id
        normalized["provider"] = "gemini"
        return normalized, None
    except Exception as exc:  # noqa: BLE001
        msg = str(exc).strip()[:500] or type(exc).__name__
        logger.exception("LLM enrichment failed for scan_id=%s", scan.id)
        return None, msg


def _build_prompt(scan: Scan, pages: list[CrawledPage], geo: GeoFindings) -> str:
    ok_pages = [p for p in pages if p.status_code and 200 <= p.status_code < 400]
    lines: list[str] = [
        "You are an expert in SEO and GEO (generative engine optimization — visibility in AI "
        "answer engines and assistants).",
        "You receive crawl data for a website. Respond with a single JSON object only, no markdown.",
        "",
        "JSON shape:",
        '{"strengths": string[], "weaknesses": string[], "summary": string, '
        '"geo_readiness_notes": string}',
        "",
        "Rules:",
        "- Each list: 3–5 concise items (max ~200 chars each).",
        "- summary: 2–4 sentences on overall readiness for search and AI citation.",
        "- geo_readiness_notes: how well the site could be understood and quoted by AI systems.",
        "- Be specific to this site; do not repeat generic web advice.",
        "",
        f"Seed URL: {scan.seed_url}",
        f"Heuristic signals: Organization schema={geo.has_organization_schema}, "
        f"LocalBusiness={geo.has_localbusiness_schema}, FAQ signals={geo.has_faq}, "
        f"about-like page={geo.has_about_page}, contact-like={geo.has_contact_info}, "
        f"schema types seen: {sorted(geo.schema_types_seen)}",
        "",
        "Pages (subset):",
    ]

    for p in ok_pages[:_MAX_PAGES_IN_PROMPT]:
        text = (p.extracted_text or "")[:_MAX_TEXT_SNIPPET].replace("\n", " ").strip()
        lines.append(
            f"- URL: {p.url}\n  title: {p.title or '—'}\n  meta: {(p.meta_description or '')[:280]}\n"
            f"  h1: {p.h1 or '—'}\n  schema_types: {p.schema_types or []}\n"
            f"  text_snippet: {text or '—'}"
        )

    return "\n".join(lines)


def _generate_gemini_json_text(*, api_key: str, model_id: str, prompt: str) -> str:
    import google.generativeai as genai

    genai.configure(api_key=api_key)
    generation_config = {"temperature": 0.35, "response_mime_type": "application/json"}
    try:
        model = genai.GenerativeModel(model_id, generation_config=generation_config)
    except (TypeError, ValueError):
        model = genai.GenerativeModel(model_id)
    response = model.generate_content(prompt)

    if not response.candidates:
        raise RuntimeError("Gemini returned no candidates (possible safety block)")

    text = (response.text or "").strip()
    if not text:
        raise RuntimeError("Gemini returned empty text")
    return text


def _parse_json_object(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    try:
        val = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}\s*$", raw)
        if not m:
            raise
        val = json.loads(m.group(0))
    if not isinstance(val, dict):
        raise ValueError("LLM JSON root must be an object")
    return val


def _normalize_insights(data: dict[str, Any]) -> dict[str, Any]:
    strengths = [str(x).strip() for x in data.get("strengths", []) if str(x).strip()][:6]
    weaknesses = [str(x).strip() for x in data.get("weaknesses", []) if str(x).strip()][:6]
    summary = str(data.get("summary", "")).strip()[:2500]
    geo_notes = str(data.get("geo_readiness_notes", "")).strip()[:2500]

    if not any([strengths, weaknesses, summary, geo_notes]):
        return {}

    return {
        "strengths": strengths,
        "weaknesses": weaknesses,
        "summary": summary,
        "geo_readiness_notes": geo_notes,
    }
