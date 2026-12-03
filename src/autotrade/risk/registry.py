"""Operator-signed risk parameter sets (INV-04). Only an operator action (CLI) inserts rows;
the engine only reads. No signed set ⇒ PROVISIONAL defaults ⇒ all entries rejected (observe-only)."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, replace

from .engine import RiskError
from .params import PROVISIONAL_DEFAULTS, RiskParams


def active_params(conn: sqlite3.Connection) -> RiskParams:
    r = conn.execute("SELECT version, status, params_json FROM risk_parameter_set ORDER BY id DESC LIMIT 1").fetchone()
    if r is None:
        return PROVISIONAL_DEFAULTS
    fields = json.loads(r[2])
    fields.update(version=str(r[0]), status=str(r[1]))
    return RiskParams(**fields)


def operator_sign_interim(conn: sqlite3.Connection, operator: str, note: str, now_ms: int) -> RiskParams:
    """Operator signs the current register values as an INTERIM set for paper trading.
    Values are unchanged; the register itself stays PROVISIONAL."""
    if not operator.strip() or not note.strip():
        raise RiskError("operator and note required")
    p = replace(PROVISIONAL_DEFAULTS, version=f"rp-interim-{now_ms}", status="INTERIM_SIGNED")
    body = {k: v for k, v in asdict(p).items() if k not in ("version", "status")}
    conn.execute(
        "INSERT INTO risk_parameter_set(version,status,params_json,signed_by,note,signed_at_ms) VALUES(?,?,?,?,?,?)",
        (p.version, p.status, json.dumps(body, sort_keys=True), operator, note, now_ms),
    )
    return p
