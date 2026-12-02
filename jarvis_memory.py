"""JARVIS long-term, user-directed business memory.

Only explicit user-directed save, replace and forget commands can change memory.
Corrections are versioned so superseded instructions remain auditable but are never
recalled as active context. Secrets and sensitive personal data are rejected.
"""
from __future__ import annotations

import re
from typing import Any

from jarvis_common import get_enforced_user_supabase

SAVE_PREFIXES = (
    "jegyezd meg", "emlékezz arra", "emlékezz rá", "mentsd el emlékként",
    "tartsd észben", "rögzítsd a tanulságot", "jegyezd meg a döntést",
    "mentsd el a tapasztalatot",
)
LIST_TERMS = ("mutasd a memóri", "mit jegyeztél meg", "mire emlékszel", "memória áttekint")
HISTORY_TERMS = ("mutasd a memória történet", "memória előzmények", "memória verziótörténet")
REPLACE_PREFIXES = ("frissítsd a memóriát", "pontosítsd a memóriát", "módosítsd a memóriát")
FORGET_PREFIXES = ("felejtsd el", "töröld a memóriából", "töröld az emléket", "felejts el mindent")

_SENSITIVE = re.compile(
    r"(?i)(api[_ -]?key|service[_ -]?role|password|jelszó|token|secret|"
    r"@|\b\+?\d[\d ()-]{7,}\b|bankszámla|bankkártya|egészségügyi|"
    r"diagnózis|gyógyszer|politikai nézet|vallás)"
)
_TOKEN_RE = re.compile(r"[\wáéíóöőúüű-]{3,}", re.UNICODE)
_STOPWORDS = {
    "hogy", "azt", "egy", "ami", "amit", "arra", "erre", "régi", "ezt",
    "az", "a", "és", "vagy", "mert", "már", "volt", "lesz", "legyen",
}


def _tokens(value: str) -> set[str]:
    return {token for token in _TOKEN_RE.findall((value or "").casefold()) if token not in _STOPWORDS}


def _matches_query(content: str, query_terms: set[str]) -> bool:
    """Match a specific phrase even when Hungarian suffixes differ slightly."""
    content_terms = _tokens(content)
    if not query_terms or not content_terms:
        return False
    matched = 0
    for term in query_terms:
        if any(
            candidate == term
            or (len(term) >= 5 and candidate.startswith(term[:5]))
            or (len(candidate) >= 5 and term.startswith(candidate[:5]))
            for candidate in content_terms
        ):
            matched += 1
    # Require every meaningful term for deletion; never broaden a partial match.
    return matched == len(query_terms)


def memory_command(message: str) -> tuple[str, str]:
    """Return an explicit memory action (save, replace, history, list, forget, none)."""
    text = (message or "").strip()
    q = text.casefold()
    if any(term in q for term in HISTORY_TERMS):
        return "history", ""
    if any(term in q for term in LIST_TERMS):
        return "list", ""
    for prefix in sorted(REPLACE_PREFIXES, key=len, reverse=True):
        if q.startswith(prefix):
            payload = text[len(prefix):].lstrip(" :,-")
            if "=>" not in payload:
                return "none", ""
            old_phrase, new_content = (part.strip() for part in payload.split("=>", 1))
            if not old_phrase or not new_content:
                return "none", ""
            return "replace", old_phrase + " => " + new_content
    for prefix in FORGET_PREFIXES:
        if q.startswith(prefix):
            payload = text[len(prefix):].strip(" :,-")
            if not payload or payload.casefold() in {"mindent", "az összes emléket", "minden emléket", "az összeset"}:
                return "forget", ""
            return "forget", payload
    for prefix in sorted(SAVE_PREFIXES, key=len, reverse=True):
        if q.startswith(prefix):
            payload = text[len(prefix):].lstrip(" :,-")
            for leading in ("a döntést", "a tanulságot", "a tapasztalatot", "hogy ", "azt, hogy ", "azt "):
                if payload.casefold().startswith(leading):
                    payload = payload[len(leading):].lstrip(" :,-")
                    break
            category = "lesson" if prefix == "rögzítsd a tanulságot" else (
                "decision" if prefix == "jegyezd meg a döntést" else (
                    "outcome" if prefix == "mentsd el a tapasztalatot" else "business_preference"
                )
            )
            action = "save" if category == "business_preference" else "save:" + category
            return (action, payload) if payload else ("none", "")
    return "none", ""


def _valid_memory(content: str) -> bool:
    return bool(content and len(content) <= 700 and not _SENSITIVE.search(content))


def save_memory(
    db: Any, content: str, category: str = "business_preference",
    *, auth_session: dict[str, str] | None = None,
) -> bool:
    enforced = get_enforced_user_supabase(
        auth_session, "memory.write", allowed_roles={"admin", "operator"}
    )
    if enforced is not None:
        db, _ = enforced
    if not _valid_memory(content):
        return False
    if category not in {"business_preference", "decision", "outcome", "lesson"}:
        category = "business_preference"
    db.table("jarvis_memory").insert({
        "category": category,
        "content": content.strip(),
        "source": "explicit_user_instruction",
        "active": True,
    }).execute()
    return True


def _get_memories(db: Any, question: str = "", limit: int = 100) -> list[dict]:
    rows = db.table("jarvis_memory").select("id,category,content,created_at").eq(
        "active", True
    ).order("created_at", desc=True).limit(min(max(limit, 1), 100)).execute().data or []
    terms = _tokens(question)
    if not terms:
        return rows[:20]
    query = (question or "").casefold()
    preferred_categories: set[str] = set()
    if any(term in query for term in ("dönt", "stratég", "válassz", "alternatív")):
        preferred_categories.add("decision")
    if any(term in query for term in ("eredmény", "működ", "siker", "hiba", "tapasztalat", "miért")):
        preferred_categories.update({"outcome", "lesson"})
    if any(term in query for term in ("prefer", "mindig", "stílus", "formátum", "célpiac")):
        preferred_categories.add("business_preference")
    scored = []
    for row in rows:
        content = str(row.get("content") or "")
        content_terms = _tokens(content)
        matched = {
            term for term in terms
            if any(candidate == term or (len(term) >= 5 and candidate.startswith(term[:5]))
                   or (len(candidate) >= 5 and term.startswith(candidate[:5]))
                   for candidate in content_terms)
        }
        if matched:
            relevance = len(matched) / max(1, len(terms | content_terms) ** 0.5)
            category_bonus = 0.15 if row.get("category") in preferred_categories else 0.0
            scored.append((relevance + category_bonus, len(matched), row))
    scored.sort(key=lambda item: (item[0], item[1], str(item[2].get("created_at") or "")), reverse=True)
    return [row for _, _, row in scored[:20]]


def get_memories(
    db: Any, question: str = "", limit: int = 100,
    *, auth_session: dict[str, str] | None = None,
) -> list[dict]:
    enforced = get_enforced_user_supabase(
        auth_session, "memory.read", allowed_roles={"admin", "operator", "reader"}
    )
    if enforced is not None:
        db, _ = enforced
    return _get_memories(db, question, limit)



def get_memory_history(
    db: Any, limit: int = 100, *, auth_session: dict[str, str] | None = None
) -> list[dict]:
    """Return active and superseded memory versions for an authorized review."""
    enforced = get_enforced_user_supabase(
        auth_session, "memory.read", allowed_roles={"admin", "operator", "reader"}
    )
    if enforced is not None:
        db, _ = enforced
    rows = db.table("jarvis_memory").select(
        "id,category,content,created_at,active,supersedes_id"
    ).order("created_at", desc=True).limit(min(max(limit, 1), 100)).execute().data or []
    return rows


def replace_memory(
    db: Any,
    old_phrase: str,
    new_content: str,
    *,
    auth_session: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Atomically supersede exactly one fully matched active memory version."""
    enforced = get_enforced_user_supabase(
        auth_session, "memory.write", allowed_roles={"admin", "operator"}
    )
    if enforced is not None:
        db, _ = enforced
    if not _valid_memory(new_content):
        return {"status": "invalid"}
    terms = _tokens(old_phrase)
    if len(terms) < 2:
        return {"status": "not_found"}
    rows = db.table("jarvis_memory").select(
        "id,category,content,created_at"
    ).eq("active", True).order("created_at", desc=True).limit(100).execute().data or []
    matches = [
        row for row in rows
        if row.get("id") is not None
        and _matches_query(str(row.get("content") or ""), terms)
    ]
    if not matches:
        return {"status": "not_found"}
    if len(matches) > 1:
        return {"status": "ambiguous", "matches": len(matches)}
    old = matches[0]
    result = db.rpc("replace_jarvis_memory", {
        "p_old_id": str(old["id"]),
        "p_content": new_content.strip(),
    }).execute()
    data = getattr(result, "data", None)
    if isinstance(data, list):
        new_id = data[0] if data else None
    else:
        new_id = data
    return {
        "status": "replaced",
        "old_id": str(old["id"]),
        "new_id": str(new_id) if new_id else None,
        "category": str(old.get("category") or "business_preference"),
    }

def forget_memories(
    db: Any, phrase: str, *, auth_session: dict[str, str] | None = None
) -> int:
    """Deactivate exact or fully matching meaningful phrase terms; empty means all."""
    enforced = get_enforced_user_supabase(
        auth_session, "memory.write", allowed_roles={"admin", "operator"}
    )
    if enforced is not None:
        db, _ = enforced
    query = db.table("jarvis_memory").update({"active": False}).eq("active", True)
    if phrase.strip():
        terms = _tokens(phrase)
        if not terms:
            return 0
        rows = _get_memories(db, phrase, limit=100)
        ids = [row["id"] for row in rows if row.get("id") is not None
               and _matches_query(str(row.get("content") or ""), terms)]
        # Use individual id updates for broad PostgREST compatibility.
        for memory_id in ids:
            db.table("jarvis_memory").update({"active": False}).eq("id", memory_id).execute()
        return len(ids)
    result = query.execute()
    return len(result.data or [])
