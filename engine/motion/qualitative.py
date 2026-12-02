"""Check the curated evidence behind the registered qualitative patterns.

The proposal only selects a fact. Display text, states, order and page come from
the reviewed Fact Sheet and its verified financial-reasoning source reference.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from decimal import Decimal

PATTERNS = frozenset({"object_hook", "state_compare", "ordinal_compare"})
STATES = {"standard": "기본 탑재", "option": "옵션 선택 시 탑재"}


@dataclass(frozen=True)
class ApprovedVisualSnapshot:
    """Server-supplied approval record. A digest alone conveys no authority."""

    report_id: str
    evidence_digest: str


def evidence_digest(sheet: dict, reasoning: dict) -> str:
    """Compare the inputs seen by review with generation, within Python."""
    wire = json.dumps(["motion-visual-review-v1", sheet, reasoning], ensure_ascii=False,
                      sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(wire.encode("utf-8")).hexdigest()


def reviewed_candidates(report_id: object, sheet: dict | None, reasoning: dict | None,
                        approval: ApprovedVisualSnapshot | None) -> list[dict]:
    if (not isinstance(approval, ApprovedVisualSnapshot) or not isinstance(report_id, str)
            or not report_id.strip() or report_id != approval.report_id
            or not isinstance(sheet, dict) or not isinstance(reasoning, dict)):
        return []
    try:
        if evidence_digest(sheet, reasoning) != approval.evidence_digest:
            return []
    except (TypeError, ValueError):
        return []

    candidates = []
    for fact in _records(sheet.get("visual_facts")):
        pattern, key = fact.get("pattern"), fact.get("fact_id")
        if not isinstance(pattern, str) or pattern not in PATTERNS or not isinstance(key, str) or not key.strip():
            continue
        keys = [key]
        payload = fact.get("slots")
        if pattern == "ordinal_compare" and isinstance(payload, dict):
            mileage = payload.get("mileage_fact_id")
            if isinstance(mileage, str):
                keys.append(mileage)
        slots, _, reason = bind(pattern, {"fact_id": key}, keys, sheet, reasoning)
        if not reason:
            candidates.append({"pattern": pattern, "fact_id": key, "source_facts": keys, "title": slots["title"]})
    return candidates


def _records(value: object) -> list[dict]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _text(value: object, limit: int = 28, *, model_name: bool = False) -> bool:
    if not isinstance(value, str) or not value.strip() or len(value) > limit or re.search(r"[<>\r\n%％]", value):
        return False
    return not re.search(r"\d", value) or bool(model_name and re.fullmatch(r"[A-Za-z가-힣]+\d+[A-Za-z]*", value))


def _verified_ref(evidence: dict, reasoning: dict | None) -> bool:
    ref = evidence.get("source_ref")
    rid = evidence.get("reasoning_id")
    if (not isinstance(ref, dict) or not isinstance(rid, str) or not rid
            or not isinstance(reasoning, dict)
            or not isinstance(ref.get("chunk_id"), str) or not ref["chunk_id"].strip()
            or not isinstance(ref.get("quote"), str) or not ref["quote"].strip()):
        return False
    return any(
        current.get("verified") is True
        and current.get("chunk_id") == ref["chunk_id"] and current.get("quote") == ref["quote"]
        for unit in _records(reasoning.get("units")) if unit.get("reasoning_id") == rid
        for step in _records(unit.get("steps"))
        for current in _records(step.get("source_refs"))
    )


def _mileage(payload: dict, evidence: dict, keys: list[str], sheet: dict) -> str:
    key = payload.get("mileage_fact_id")
    by_id = [f for f in _records(sheet.get("number_facts")) if f.get("fact_id") == key]
    if not isinstance(key, str) or key not in keys or len(by_id) != 1:
        return ""
    fact = by_id[0]
    value = fact.get("value")
    unit = fact.get("unit")
    if (fact.get("source_page") != evidence["source_page"] or fact.get("metric") != "주행거리"
            or unit not in ("km", "만km") or type(value) not in (int, float) or not math.isfinite(value) or value <= 0):
        return ""
    km = Decimal(str(value)) * (10_000 if unit == "만km" else 1)
    if km != km.to_integral_value():
        return ""
    heading = re.sub(r"[\s,]", "", evidence["source_ref"]["quote"])
    return f"{int(km):,}km" if re.search(rf"(?<![\d.]){int(km)}km(?!\w)", heading) else ""


def _project(pattern: str, evidence: dict, keys: list[str], sheet: dict) -> dict:
    payload = evidence.get("slots")
    if not isinstance(payload, dict) or not _text(payload.get("title")):
        return {}
    title = payload["title"]
    if pattern == "object_hook":
        if (set(payload) != {"title", "object", "detail", "basis"} or payload["object"] != "car"
                or payload["basis"] != "broker_estimate" or not _text(payload["detail"], 44)):
            return {}
        return {"title": title, "detail": payload["detail"], "badge": "리포트 전망"}
    if pattern == "state_compare":
        sides = [payload.get(side) for side in ("left", "right")]
        if set(payload) != {"title", "left", "right"} or not all(
            isinstance(side, dict) and set(side) == {"label", "state"} and _text(side["label"])
            and isinstance(side["state"], str) and side["state"] in STATES for side in sides
        ):
            return {}
        if len({side["label"] for side in sides}) != 2 or {side["state"] for side in sides} != set(STATES):
            return {}
        return {"title": title, "note": "상태 예시 · 칩·센서 장착 조건",
                **{key: {"label": side["label"], "state": side["state"], "caption": STATES[side["state"]]}
                   for key, side in zip(("left", "right"), sides)}}
    items = payload.get("items")
    region = payload.get("region")
    heading = re.sub(r"\s+", "", evidence["source_ref"]["quote"])
    if (set(payload) != {"title", "region", "mileage_fact_id", "items"} or not isinstance(items, list)
            or not _text(region, 12) or f"{region}시장".replace(" ", "") not in heading
            or re.sub(r"\s+", "", title) not in heading
            or not 2 <= len(items) <= 3 or not all(_text(item, model_name=True) for item in items)
            or len(set(items)) != len(items)):
        return {}
    mileage = _mileage(payload, evidence, keys, sheet)
    if not mileage:
        return {}
    return {"title": title, "context": f"{region} 시장 · 주행거리 {mileage}",
            "note": "리포트 도표의 값 기준 순위", "items": items}


def bind(pattern: str, proposed: dict, keys: list[str], sheet: dict | None,
         reasoning: dict | None) -> tuple[dict, dict, str]:
    facts = _records((sheet or {}).get("visual_facts"))
    key = proposed.get("fact_id")
    if set(proposed) != {"fact_id"} or not isinstance(key, str) or key not in keys:
        return {}, {}, "motion_visual_proposal_invalid"
    entries = [f for f in facts if f.get("fact_id") == key]
    if len(entries) != 1:
        return {}, {}, "motion_visual_evidence_missing"
    fact = entries[0]
    page = fact.get("source_page")
    if (fact.get("pattern") != pattern or type(page) is not int or page < 1
            or not _text(fact.get("attribution"), 50)
            or not isinstance(fact.get("source_locator"), str) or not fact["source_locator"].strip()
            or not _verified_ref(fact, reasoning)):
        return {}, {}, "motion_visual_evidence_missing"
    slots = _project(pattern, fact, keys, sheet or {})
    return (slots, fact, "") if slots else ({}, {}, "motion_visual_fact_invalid")
