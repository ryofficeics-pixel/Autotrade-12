"""Local dashboard: http://127.0.0.1:<port>. Read-only views of core.db/market.db; never authoritative."""

from __future__ import annotations

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from autotrade.ledger.ledger import Ledger
from autotrade.positions.view import open_positions, position_cost
from autotrade.risk.engine import RiskStore
from autotrade.risk.registry import active_params

USD = 1_000_000


def _ro(path: Path) -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=5)
    c.execute("PRAGMA query_only=ON")
    return c


def snapshot(data_dir: Path) -> dict[str, Any]:
    core_p, mkt_p = data_dir / "core.db", data_dir / "market.db"
    if not core_p.exists():
        return {"ok": False, "error": "engine has not started yet (no core.db)"}
    core = _ro(core_p)
    try:
        led = Ledger(core)
        p = active_params(core)
        marks = core.execute(
            "SELECT at_ms, equity_usd_micro, marks_complete FROM equity_mark ORDER BY id DESC LIMIT 720"
        ).fetchall()[::-1]
        positions = []
        for mint, qty in open_positions(core).items():
            c = position_cost(core, mint)
            positions.append(
                {"mint": mint, "qty": qty, "cost_usd": c[0] / USD if c else None, "opened_ms": c[1] if c else None}
            )
        fills = [
            {
                "at_ms": r[0],
                "side": r[1],
                "mint": r[2],
                "gross_usd": r[3] / USD,
                "fees_usd": (r[4] + r[5]) / USD,
                "qty": r[6],
            }
            for r in core.execute(
                "SELECT filled_at_ms, side, mint, gross_usd_micro, lp_fee_usd_micro, network_fee_usd_micro, qty_delta"
                " FROM paper_fill ORDER BY filled_at_ms DESC, rowid DESC LIMIT 50"
            )
        ]
        decisions = [
            {
                "at_ms": r[0],
                "side": r[1],
                "mint": r[2],
                "status": r[3],
                "reasons": json.loads(r[4]),
                "size_usd": r[5] / USD,
            }
            for r in core.execute(
                "SELECT decided_at_ms, side, mint, status, reasons, size_usd_micro FROM risk_decision"
                " ORDER BY decided_at_ms DESC, rowid DESC LIMIT 50"
            )
        ]
        try:
            led.verify()
            ledger_ok = True
        except Exception:  # noqa: BLE001 (display only; engine enforces)
            ledger_ok = False
        out: dict[str, Any] = {
            "ok": True,
            "risk_set": {"version": p.version, "status": p.status, "observe_only": not p.main_book_allowed},
            "breakers": sorted(RiskStore(core).active_breakers()),
            "cash_usd": led.balance("CASH_USD") / USD,
            "equity_usd": marks[-1][1] / USD if marks else None,
            "last_cycle_ms": marks[-1][0] if marks else None,
            "marks_complete": bool(marks[-1][2]) if marks else None,
            "realized_gross_usd": -led.balance("REALIZED_PNL") / USD,
            "fees_usd": led.balance("FEES_EXPENSE") / USD,
            "equity_series": [[m[0], m[1] / USD] for m in marks],
            "positions": positions,
            "fills": fills,
            "decisions": decisions,
            "ledger_verified": ledger_ok,
        }
    finally:
        core.close()
    if mkt_p.exists():
        m = _ro(mkt_p)
        try:
            out["market"] = {
                t: m.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]  # noqa: S608 (fixed names)
                for t in ("token", "pair_snapshot", "jup_price", "mint_info")
            }
            last = m.execute("SELECT MAX(received_at_ms) FROM raw_observation").fetchone()[0]
            out["market"]["last_data_ms"] = last
        finally:
            m.close()
    return out


CSP = "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"
PAGE = (Path(__file__).parent / "dashboard.html").read_text(encoding="utf-8")


def host_allowed(host: str | None, port: int) -> bool:
    """Blocks DNS-rebinding: a web page on another site resolving its name to 127.0.0.1."""
    return host in (f"127.0.0.1:{port}", f"localhost:{port}")


def serve(data_dir: Path, port: int) -> None:
    class H(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"
            )
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if not host_allowed(self.headers.get("Host"), port):
                self._send(403, b"forbidden host", "text/plain")
            elif self.path == "/":
                self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            elif self.path == "/api/status":
                try:
                    body = json.dumps(snapshot(data_dir)).encode()
                    self._send(200, body, "application/json")
                except sqlite3.Error as e:
                    self._send(503, json.dumps({"ok": False, "error": str(e)}).encode(), "application/json")
            else:
                self._send(404, b"not found", "text/plain")

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            pass

    # 127.0.0.1 only: never exposed to the network.
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
