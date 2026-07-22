"""
LangGraph nodes for behavioral health resource matching.

Nodes:
  - parse_needs: extract structured filters from staff free text
  - retrieve: hybrid Postgres filter + ChromaDB semantic search
  - rank_and_explain: score candidates and explain match / gaps

This agent routes to resources only — it does not diagnose, assess risk,
or provide clinical advice.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.agent.state import MatchState
from app.config import get_settings
from app.models import Program
from app.services.chroma_service import chroma_service

logger = logging.getLogger(__name__)
settings = get_settings()

# Canonical vocabularies (align with seed data)
VALID_STATES = {"IL", "WI", "IN", "MI", "MN", "MO", "OH"}
VALID_SERVICES = {
    "outpatient",
    "intensive outpatient",
    "inpatient",
    "residential",
    "detox",
    "MAT",
    "counseling",
    "group therapy",
    "family therapy",
    "telehealth",
    "peer support",
}
VALID_SUBSTANCES = {
    "opioids",
    "alcohol",
    "stimulants",
    "cannabis",
    "benzodiazepines",
    "tobacco",
    "polysubstance",
}
VALID_INSURANCE = {
    "Medicaid",
    "Medicare",
    "private",
    "sliding scale",
    "uninsured",
    "Tricare",
}
VALID_LANGUAGES = {
    "English",
    "Spanish",
    "Mandarin",
    "Polish",
    "Arabic",
    "ASL",
    "Hindi",
    "Vietnamese",
}
VALID_POPULATIONS = {
    "adults",
    "adolescents",
    "veterans",
    "pregnant women",
    "LGBTQ+",
    "older adults",
    "co-occurring disorders",
    "criminal justice involved",
}

CITY_TO_STATE = {
    "chicago": "IL",
    "aurora": "IL",
    "naperville": "IL",
    "milwaukee": "WI",
    "madison": "WI",
    "indianapolis": "IN",
    "indy": "IN",
    "detroit": "MI",
    "minneapolis": "MN",
    "st. louis": "MO",
    "st louis": "MO",
    "saint louis": "MO",
    "columbus": "OH",
}


def _get_llm() -> ChatOpenAI | None:
    if not settings.openai_api_key:
        return None
    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0,
    )


def _normalize_list(values: list[str] | None, valid: set[str]) -> list[str]:
    if not values:
        return []
    # Case-insensitive match to canonical forms
    lookup = {v.lower(): v for v in valid}
    out: list[str] = []
    for raw in values:
        key = raw.strip().lower()
        if key in lookup:
            out.append(lookup[key])
            continue
        # Fuzzy contains
        for vk, canon in lookup.items():
            if key in vk or vk in key:
                out.append(canon)
                break
    return list(dict.fromkeys(out))


def _heuristic_parse(query: str) -> dict[str, Any]:
    """Fallback parser when no API key is available."""
    q = query.lower()
    filters: dict[str, Any] = {
        "location_city": None,
        "location_state": None,
        "service_types": [],
        "substances": [],
        "insurance": [],
        "languages": [],
        "populations": [],
        "hard_requirements": [],
        "soft_preferences": [],
    }

    for city, state in CITY_TO_STATE.items():
        if city in q:
            filters["location_city"] = city.title() if city != "indy" else "Indianapolis"
            if city in ("st. louis", "st louis", "saint louis"):
                filters["location_city"] = "St. Louis"
            filters["location_state"] = state
            break

    state_match = re.search(r"\b(IL|WI|IN|MI|MN|MO|OH)\b", query, re.I)
    if state_match:
        filters["location_state"] = state_match.group(1).upper()

    for svc in VALID_SERVICES:
        if svc.lower() in q:
            filters["service_types"].append(svc)
    if "iop" in q and "intensive outpatient" not in filters["service_types"]:
        filters["service_types"].append("intensive outpatient")
    if "medication-assisted" in q or "medication assisted" in q or re.search(r"\bmat\b", q):
        if "MAT" not in filters["service_types"]:
            filters["service_types"].append("MAT")

    substance_aliases = {
        "opioid": "opioids",
        "oud": "opioids",
        "heroin": "opioids",
        "fentanyl": "opioids",
        "alcohol": "alcohol",
        "aud": "alcohol",
        "stimulant": "stimulants",
        "cocaine": "stimulants",
        "meth": "stimulants",
        "cannabis": "cannabis",
        "marijuana": "cannabis",
        "benzo": "benzodiazepines",
        "tobacco": "tobacco",
        "polysubstance": "polysubstance",
    }
    for alias, canon in substance_aliases.items():
        if alias in q and canon not in filters["substances"]:
            filters["substances"].append(canon)

    insurance_aliases = {
        "medicaid": "Medicaid",
        "medicare": "Medicare",
        "private insurance": "private",
        "private": "private",
        "sliding scale": "sliding scale",
        "sliding-scale": "sliding scale",
        "uninsured": "uninsured",
        "no insurance": "uninsured",
        "tricare": "Tricare",
    }
    for alias, canon in insurance_aliases.items():
        if alias in q and canon not in filters["insurance"]:
            filters["insurance"].append(canon)

    for lang in VALID_LANGUAGES:
        if lang.lower() in q:
            filters["languages"].append(lang)
    if "spanish-speaking" in q or "bilingual spanish" in q:
        if "Spanish" not in filters["languages"]:
            filters["languages"].append("Spanish")
    if "mandarin" in q or "chinese" in q:
        if "Mandarin" not in filters["languages"]:
            filters["languages"].append("Mandarin")

    pop_aliases = {
        "adolescent": "adolescents",
        "teen": "adolescents",
        "veteran": "veterans",
        "pregnant": "pregnant women",
        "lgbtq": "LGBTQ+",
        "older adult": "older adults",
        "senior": "older adults",
        "co-occurring": "co-occurring disorders",
        "dual diagnosis": "co-occurring disorders",
        "justice": "criminal justice involved",
        "adult": "adults",
    }
    for alias, canon in pop_aliases.items():
        if alias in q and canon not in filters["populations"]:
            filters["populations"].append(canon)

    # Soft vs hard: location/insurance/language treated as hard when present
    hard = []
    soft = []
    if filters["location_state"] or filters["location_city"]:
        hard.append("location")
    if filters["insurance"]:
        hard.append("insurance")
    if filters["languages"]:
        hard.append("language")
    if filters["service_types"]:
        soft.append("service_types")
    if filters["substances"]:
        soft.append("substances")
    if filters["populations"]:
        soft.append("populations")
    filters["hard_requirements"] = hard
    filters["soft_preferences"] = soft
    return filters


def _merge_staff_filters(parsed: dict[str, Any], staff: dict[str, Any] | None) -> dict[str, Any]:
    if not staff:
        return parsed
    merged = dict(parsed)
    if staff.get("location_city"):
        merged["location_city"] = staff["location_city"]
    if staff.get("location_state"):
        merged["location_state"] = staff["location_state"]
    for key in ("service_types", "substances", "insurance", "languages", "populations"):
        staff_vals = staff.get(key) or []
        if staff_vals:
            existing = merged.get(key) or []
            merged[key] = list(dict.fromkeys([*existing, *staff_vals]))
    # Staff UI filters become hard constraints
    hard = list(merged.get("hard_requirements") or [])
    if staff.get("location_state") or staff.get("location_city"):
        if "location" not in hard:
            hard.append("location")
    if staff.get("insurance"):
        if "insurance" not in hard:
            hard.append("insurance")
    if staff.get("languages"):
        if "language" not in hard:
            hard.append("language")
    if staff.get("service_types"):
        if "service_types" not in hard:
            hard.append("service_types")
    merged["hard_requirements"] = hard
    return merged


def parse_needs(state: MatchState) -> dict[str, Any]:
    """Extract structured filters from staff free-text query via LLM (or heuristic fallback)."""
    query = state["query"]
    staff_filters = state.get("staff_filters") or {}

    llm = _get_llm()
    clarifying: str | None = None
    needs_summary = query.strip()

    if llm is None:
        parsed = _heuristic_parse(query)
    else:
        system = SystemMessage(
            content=(
                "You extract structured referral filters from behavioral health STAFF descriptions "
                "of client RESOURCE NEEDS. You do NOT diagnose or give clinical advice.\n"
                "Return ONLY valid JSON with keys:\n"
                "location_city (string|null), location_state (2-letter US state|null),\n"
                "service_types (array), substances (array), insurance (array),\n"
                "languages (array), populations (array),\n"
                "hard_requirements (array of: location|insurance|language|service_types|substances|populations),\n"
                "soft_preferences (array),\n"
                "clarifying_question (string|null) — only if a CRITICAL field is truly ambiguous "
                "(e.g. location completely unknown when clearly needed),\n"
                "needs_summary (short string).\n"
                f"Prefer canonical values from these sets when possible:\n"
                f"states={sorted(VALID_STATES)}, services={sorted(VALID_SERVICES)},\n"
                f"substances={sorted(VALID_SUBSTANCES)}, insurance={sorted(VALID_INSURANCE)},\n"
                f"languages={sorted(VALID_LANGUAGES)}, populations={sorted(VALID_POPULATIONS)}."
            )
        )
        human = HumanMessage(content=f"Staff query: {query}")
        try:
            resp = llm.invoke([system, human])
            text = resp.content if isinstance(resp.content, str) else str(resp.content)
            # Strip markdown fences if present
            text = re.sub(r"^```(?:json)?\s*", "", text.strip())
            text = re.sub(r"\s*```$", "", text)
            raw = json.loads(text)
            parsed = {
                "location_city": raw.get("location_city"),
                "location_state": (raw.get("location_state") or None),
                "service_types": _normalize_list(raw.get("service_types"), VALID_SERVICES),
                "substances": _normalize_list(raw.get("substances"), VALID_SUBSTANCES),
                "insurance": _normalize_list(raw.get("insurance"), VALID_INSURANCE),
                "languages": _normalize_list(raw.get("languages"), VALID_LANGUAGES),
                "populations": _normalize_list(raw.get("populations"), VALID_POPULATIONS),
                "hard_requirements": raw.get("hard_requirements") or [],
                "soft_preferences": raw.get("soft_preferences") or [],
            }
            if parsed["location_state"]:
                parsed["location_state"] = str(parsed["location_state"]).upper()[:2]
            clarifying = raw.get("clarifying_question") or None
            needs_summary = raw.get("needs_summary") or needs_summary
        except Exception as exc:
            logger.warning("LLM parse_needs failed (%s); using heuristic.", exc)
            parsed = _heuristic_parse(query)

    parsed = _merge_staff_filters(parsed, staff_filters)

    # Ask clarifying question only when location is completely missing AND query implies geography
    if clarifying and not (parsed.get("location_city") or parsed.get("location_state")):
        pass  # keep LLM clarifying question
    elif not clarifying:
        geo_words = any(w in query.lower() for w in ("near", "in ", "around", "local"))
        if geo_words and not parsed.get("location_city") and not parsed.get("location_state"):
            clarifying = (
                "Which city or state should we search in? "
                "(Directory covers IL, WI, IN, MI, MN, MO, OH.)"
            )

    return {
        "parsed_filters": parsed,
        "clarifying_question": clarifying,
        "needs_summary": needs_summary,
    }


def _program_to_dict(p: Program) -> dict[str, Any]:
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "address": p.address,
        "city": p.city,
        "state": p.state,
        "zip": p.zip,
        "service_types": list(p.service_types or []),
        "populations_served": list(p.populations_served or []),
        "substances_treated": list(p.substances_treated or []),
        "insurance_accepted": list(p.insurance_accepted or []),
        "languages": list(p.languages or []),
        "hours": p.hours,
        "phone": p.phone,
        "email": p.email,
        "website": p.website,
        "notes": p.notes,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _structured_filter_query(db: Session, filters: dict[str, Any]) -> list[Program]:
    """Narrow Postgres rows by hard constraints."""
    hard = set(filters.get("hard_requirements") or [])
    q = db.query(Program)

    clauses = []

    # Location: always apply if present (hard when listed, else soft filter)
    apply_location = "location" in hard or filters.get("location_state") or filters.get("location_city")
    if apply_location:
        if filters.get("location_state"):
            clauses.append(Program.state == filters["location_state"])
        if filters.get("location_city"):
            clauses.append(Program.city.ilike(filters["location_city"]))

    if "insurance" in hard and filters.get("insurance"):
        clauses.append(Program.insurance_accepted.overlap(filters["insurance"]))

    if "language" in hard and filters.get("languages"):
        clauses.append(Program.languages.overlap(filters["languages"]))

    if "service_types" in hard and filters.get("service_types"):
        clauses.append(Program.service_types.overlap(filters["service_types"]))

    if "substances" in hard and filters.get("substances"):
        clauses.append(Program.substances_treated.overlap(filters["substances"]))

    if "populations" in hard and filters.get("populations"):
        clauses.append(Program.populations_served.overlap(filters["populations"]))

    if clauses:
        q = q.filter(and_(*clauses))

    return q.all()


def _soft_score(program: dict[str, Any], filters: dict[str, Any]) -> tuple[float, list[str], list[str]]:
    """Deterministic overlap scoring with matched needs and gaps."""
    matched: list[str] = []
    gaps: list[str] = []
    score = 0.0

    city = filters.get("location_city")
    state = filters.get("location_state")
    if city or state:
        loc_ok = True
        if state and program["state"] != state:
            loc_ok = False
        if city and program["city"].lower() != str(city).lower():
            loc_ok = False
        if loc_ok:
            matched.append(f"Location ({program['city']}, {program['state']})")
            score += 2.0
        else:
            loc_label = ", ".join(x for x in [city, state] if x)
            gaps.append(f"Not in requested location ({loc_label})")

    def check(field_prog: list[str], wanted: list[str], label: str, weight: float):
        nonlocal score
        if not wanted:
            return
        overlap = [w for w in wanted if w in field_prog]
        missing = [w for w in wanted if w not in field_prog]
        if overlap:
            matched.append(f"{label}: {', '.join(overlap)}")
            score += weight * (len(overlap) / len(wanted))
        if missing:
            gaps.append(f"Does not list {label.lower()}: {', '.join(missing)}")

    check(program["insurance_accepted"], filters.get("insurance") or [], "Insurance", 2.0)
    check(program["languages"], filters.get("languages") or [], "Language", 2.0)
    check(program["service_types"], filters.get("service_types") or [], "Service type", 1.5)
    check(program["substances_treated"], filters.get("substances") or [], "Substance focus", 1.5)
    check(program["populations_served"], filters.get("populations") or [], "Population", 1.5)

    return score, matched, gaps


def retrieve(state: MatchState, db: Session) -> dict[str, Any]:
    """Hybrid retrieval: structured Postgres filter + Chroma semantic search."""
    filters = state.get("parsed_filters") or {}
    query = state["query"]
    top_k = state.get("top_k") or 8

    structured_programs = _structured_filter_query(db, filters)
    structured_ids = [p.id for p in structured_programs]
    structured_map = {p.id: p for p in structured_programs}

    # Semantic query text
    semantic_query = state.get("needs_summary") or query
    filter_bits = []
    for key in ("service_types", "substances", "insurance", "languages", "populations"):
        vals = filters.get(key) or []
        if vals:
            filter_bits.append(f"{key}: {', '.join(vals)}")
    if filters.get("location_city") or filters.get("location_state"):
        filter_bits.append(
            f"location: {filters.get('location_city') or ''} {filters.get('location_state') or ''}".strip()
        )
    if filter_bits:
        semantic_query = f"{semantic_query}\n" + "\n".join(filter_bits)

    try:
        semantic_hits = chroma_service.semantic_search(semantic_query, n_results=30)
    except Exception as exc:
        logger.warning("Chroma semantic search failed: %s", exc)
        semantic_hits = []

    # Combine: if hard filters yielded rows, intersect with semantic ranking;
    # if structured set is empty because filters were too strict, fall back to soft structured.
    hard = set(filters.get("hard_requirements") or [])
    if structured_ids and hard:
        allowed = set(structured_ids)
        ranked_ids = [h["program_id"] for h in semantic_hits if h["program_id"] in allowed]
        # Include structured-only programs not in semantic top (append)
        for sid in structured_ids:
            if sid not in ranked_ids:
                ranked_ids.append(sid)
    elif structured_ids:
        allowed = set(structured_ids)
        ranked_ids = [h["program_id"] for h in semantic_hits if h["program_id"] in allowed]
        for sid in structured_ids:
            if sid not in ranked_ids:
                ranked_ids.append(sid)
    else:
        # No structured hits — use semantic only, then soft-filter in ranking
        ranked_ids = [h["program_id"] for h in semantic_hits]
        if not ranked_ids:
            # Last resort: all programs lightly filtered by soft location
            q = db.query(Program)
            if filters.get("location_state"):
                q = q.filter(Program.state == filters["location_state"])
            ranked_ids = [p.id for p in q.limit(40).all()]

    # Load program rows for candidates
    if ranked_ids:
        rows = db.query(Program).filter(Program.id.in_(ranked_ids)).all()
        by_id = {p.id: p for p in rows}
        # Preserve order
        candidates = [_program_to_dict(by_id[i]) for i in ranked_ids if i in by_id]
    else:
        candidates = []

    # Attach semantic similarity
    sim_map = {h["program_id"]: h.get("similarity", 0.0) for h in semantic_hits}
    for c in candidates:
        c["_semantic_similarity"] = sim_map.get(c["id"], 0.0)

    return {
        "candidate_ids": ranked_ids[: max(top_k * 3, 15)],
        "structured_ids": structured_ids,
        "semantic_hits": semantic_hits[:20],
        "candidate_programs": candidates[: max(top_k * 3, 15)],
    }


def rank_and_explain(state: MatchState) -> dict[str, Any]:
    """Rank candidates and produce plain-language match explanations."""
    filters = state.get("parsed_filters") or {}
    candidates = state.get("candidate_programs") or []
    top_k = state.get("top_k") or 8
    clarifying = state.get("clarifying_question")

    if clarifying and not candidates:
        return {
            "matches": [],
            "message": clarifying,
        }

    scored: list[dict[str, Any]] = []
    for prog in candidates:
        soft, matched, gaps = _soft_score(prog, filters)
        semantic = float(prog.get("_semantic_similarity") or 0.0)
        # Combined score: structured overlap + semantic
        total = soft + (semantic * 3.0)

        # Penalize hard-requirement failures
        hard = set(filters.get("hard_requirements") or [])
        if "location" in hard:
            city_ok = (not filters.get("location_city")) or (
                prog["city"].lower() == str(filters["location_city"]).lower()
            )
            state_ok = (not filters.get("location_state")) or (
                prog["state"] == filters["location_state"]
            )
            if not (city_ok and state_ok):
                total -= 5.0
        if "insurance" in hard and filters.get("insurance"):
            if not any(i in prog["insurance_accepted"] for i in filters["insurance"]):
                total -= 4.0
        if "language" in hard and filters.get("languages"):
            if not any(l in prog["languages"] for l in filters["languages"]):
                total -= 4.0

        scored.append(
            {
                "program": {k: v for k, v in prog.items() if not k.startswith("_")},
                "score": round(total, 3),
                "matched_needs": matched,
                "gaps": gaps,
                "explanation": "",  # filled below
            }
        )

    scored.sort(key=lambda x: x["score"], reverse=True)

    # Drop very weak matches
    if scored:
        best = scored[0]["score"]
        threshold = max(1.5, best * 0.35)
        strong = [s for s in scored if s["score"] >= threshold]
        if not strong:
            strong = scored[:3]
        scored = strong[:top_k]
    else:
        return {
            "matches": [],
            "message": (
                "No programs matched these needs well. "
                "Try broadening location, insurance, or language requirements."
            ),
        }

    # Generate explanations (LLM if available, else template)
    llm = _get_llm()
    for rank, item in enumerate(scored, start=1):
        item["rank"] = rank
        if item["matched_needs"]:
            why = "Matches: " + "; ".join(item["matched_needs"]) + "."
        else:
            why = "Partial semantic similarity to the described needs."
        if item["gaps"]:
            why += " Gaps: " + "; ".join(item["gaps"]) + "."
        item["explanation"] = why

    if llm and scored:
        try:
            payload = [
                {
                    "rank": s["rank"],
                    "name": s["program"]["name"],
                    "matched": s["matched_needs"],
                    "gaps": s["gaps"],
                }
                for s in scored
            ]
            system = SystemMessage(
                content=(
                    "You write short plain-language match explanations for behavioral health "
                    "STAFF referring clients to treatment RESOURCES. Do not diagnose or advise. "
                    "For each program, write 1-2 sentences on why it matched and note gaps honestly. "
                    "Return JSON array of {rank, explanation}."
                )
            )
            human = HumanMessage(
                content=json.dumps(
                    {"query": state["query"], "filters": filters, "programs": payload}
                )
            )
            resp = llm.invoke([system, human])
            text = resp.content if isinstance(resp.content, str) else str(resp.content)
            text = re.sub(r"^```(?:json)?\s*", "", text.strip())
            text = re.sub(r"\s*```$", "", text)
            explanations = json.loads(text)
            by_rank = {e["rank"]: e["explanation"] for e in explanations if "rank" in e}
            for s in scored:
                if s["rank"] in by_rank:
                    s["explanation"] = by_rank[s["rank"]]
        except Exception as exc:
            logger.warning("LLM rank_and_explain failed (%s); using templates.", exc)

    message = None
    if clarifying:
        message = clarifying
    if scored and scored[0]["score"] < 2.0:
        message = (
            (message + " " if message else "")
            + "Top results are only partial matches — review gaps carefully before referring."
        )

    return {"matches": scored, "message": message}
