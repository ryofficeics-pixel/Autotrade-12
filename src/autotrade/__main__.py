"""CLI.
python -m autotrade collect      --data-dir DIR   market data only
python -m autotrade run          --data-dir DIR   collector + paper-trading engine (shadow book)
python -m autotrade status       --data-dir DIR   equity, positions, trades
python -m autotrade backtest-fetch --data-dir DIR [--pages N]   download 180 d of 5-min candles
python -m autotrade backtest       --data-dir DIR   replay strat.momentum@1 (research only)
python -m autotrade sign-interim --data-dir DIR --operator NAME --note TEXT   (OPERATOR ACTION)
python -m autotrade resume-breaker --data-dir DIR --breaker NAME --operator NAME --note TEXT   (OPERATOR ACTION)
"""

from __future__ import annotations

import argparse
import contextlib
import logging
import sqlite3
import sys
import time
from pathlib import Path

from autotrade.collector.loop import Collector, CollectorConfig
from autotrade.providers.http import HttpClient
from autotrade.providers.sources import DEFAULT_PACING, RPC_DEFAULT
from autotrade.storage.db import connect
from autotrade.storage.market import MARKET_MIGRATIONS
from autotrade.storage.migrate import apply_migrations
from autotrade.storage.migrations import MIGRATIONS

log = logging.getLogger("autotrade")


def _now_ms() -> int:
    return time.time_ns() // 1_000_000


def _lock(data_dir: Path) -> object:
    from autotrade.ops.lock import AlreadyRunning, acquire

    data_dir.mkdir(parents=True, exist_ok=True)
    try:
        return acquire(data_dir / "engine.lock")
    except AlreadyRunning as e:
        raise SystemExit(f"already running on this data dir: {e}") from e


def _open(data_dir: Path) -> tuple[sqlite3.Connection, sqlite3.Connection]:
    data_dir.mkdir(parents=True, exist_ok=True)
    core = connect(data_dir / "core.db")
    apply_migrations(core, MIGRATIONS)
    market = connect(data_dir / "market.db")
    apply_migrations(market, MARKET_MIGRATIONS)
    return core, market


def _logging(data_dir: Path, name: str) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(data_dir / f"{name}.log")],
    )


def cmd_collect(a: argparse.Namespace) -> int:
    _logging(a.data_dir, "collector")
    lock = _lock(a.data_dir)  # noqa: F841 (held for process lifetime)
    _, market = _open(a.data_dir)
    col = Collector(market, HttpClient(DEFAULT_PACING), CollectorConfig(rpc_url=a.rpc_url))
    if a.once:
        col.discover()
        log.info("once %s", col.poll(_now_ms()))
        return 0
    try:
        col.run_forever()
    except KeyboardInterrupt:
        log.info("stopped")
    return 0


def cmd_run(a: argparse.Namespace) -> int:
    from autotrade.engine.paper import PaperEngine, ensure_funded

    _logging(a.data_dir, "engine")
    lock = _lock(a.data_dir)  # noqa: F841 (held for process lifetime)
    core, market = _open(a.data_dir)
    ensure_funded(core, _now_ms())
    col = Collector(market, HttpClient(DEFAULT_PACING), CollectorConfig(rpc_url=a.rpc_url))
    eng = PaperEngine(core, market, col)
    next_sweep = 0.0
    try:
        while True:
            t0 = time.monotonic()
            if t0 >= next_sweep:
                log.info("sweep new=%d poll=%s pruned=%d", col.discover(), col.poll(_now_ms()), col.prune(_now_ms()))
                next_sweep = time.monotonic() + a.sweep_every
            rep = eng.cycle()
            log.info("cycle %s", rep)
            if rep.params_status == "PROVISIONAL":
                log.warning("OBSERVE-ONLY: no operator-signed risk set; run `sign-interim` to enable paper entries")
            if a.once:
                return 0
            time.sleep(max(0.0, a.every - (time.monotonic() - t0)))
    except KeyboardInterrupt:
        log.info("stopped")
    return 0


def cmd_status(a: argparse.Namespace) -> int:
    from autotrade.ledger.ledger import Ledger
    from autotrade.positions.view import open_positions
    from autotrade.risk.engine import RiskStore
    from autotrade.risk.registry import active_params

    core, _ = _open(a.data_dir)
    led = Ledger(core)
    usd = 1_000_000
    p = active_params(core)
    last = core.execute(
        "SELECT at_ms, equity_usd_micro, marks_complete FROM equity_mark ORDER BY id DESC LIMIT 1"
    ).fetchone()
    fills = core.execute("SELECT side, COUNT(*) FROM paper_fill GROUP BY side").fetchall()
    print(f"risk set:      {p.version} [{p.status}]")
    print(f"breakers:      {sorted(RiskStore(core).active_breakers()) or 'none'}")
    print(f"cash:          {led.balance('CASH_USD') / usd:.6f} USD")
    if last:
        print(f"equity:        {last[1] / usd:.6f} USD (marks complete={bool(last[2])})")
    print(f"realized pnl:  {-led.balance('REALIZED_PNL') / usd:.6f} USD (gross, before fees)")
    print(f"fees paid:     {led.balance('FEES_EXPENSE') / usd:.6f} USD")
    print(f"fills:         {dict(fills)}")
    print(f"open:          {open_positions(core)}")
    led.verify()
    print("ledger:        verified")
    return 0


def cmd_sign_interim(a: argparse.Namespace) -> int:
    from autotrade.risk.registry import operator_sign_interim

    core, _ = _open(a.data_dir)
    print("You are signing the PROVISIONAL risk register values as an INTERIM set for PAPER trading.")
    print("This does not approve them as policy. Type SIGN to continue: ", end="", flush=True)
    if input().strip() != "SIGN":
        print("aborted")
        return 1
    core.execute("BEGIN IMMEDIATE")
    p = operator_sign_interim(core, a.operator, a.note, _now_ms())
    core.execute("COMMIT")
    print(f"signed {p.version} by {a.operator}")
    return 0


def _bt_open(data_dir: Path) -> sqlite3.Connection:
    from autotrade.backtest.data import BACKTEST_MIGRATIONS

    data_dir.mkdir(parents=True, exist_ok=True)
    c = connect(data_dir / "backtest.db")
    apply_migrations(c, BACKTEST_MIGRATIONS)
    return c


def cmd_backtest_fetch(a: argparse.Namespace) -> int:
    from autotrade.backtest.data import fetch_candles, fetch_universe
    from autotrade.providers.sources import GECKO_PACING
    from autotrade.strategy.momentum import PARAMS

    _logging(a.data_dir, "backtest")
    c = _bt_open(a.data_dir)
    http = HttpClient(GECKO_PACING, timeout_s=20.0, max_retries=5)
    if a.refresh_universe or not c.execute("SELECT 1 FROM bt_pool LIMIT 1").fetchone():
        log.info(
            "universe pools=%d",
            fetch_universe(
                c, http, a.pages, PARAMS.min_liquidity_usd_micro, PARAMS.min_txns_h24, PARAMS.min_volume_h24_usd_micro
            ),
        )
    now = _now_ms()
    pools = [r[0] for r in c.execute("SELECT pool FROM bt_pool ORDER BY reserve_usd_micro_now DESC")]
    for i, pool in enumerate(pools, 1):
        log.info("candles %d/%d %s +%d", i, len(pools), pool, fetch_candles(c, http, pool, now))
    return 0


def cmd_backtest(a: argparse.Namespace) -> int:
    from autotrade.backtest.sim import report, run

    c = _bt_open(a.data_dir)
    print(report(run(c)))
    return 0


def cmd_resume_breaker(a: argparse.Namespace) -> int:
    from autotrade.risk.engine import RiskStore

    core, _ = _open(a.data_dir)
    rs = RiskStore(core)
    if a.breaker not in rs.active_breakers():
        print(f"breaker {a.breaker} is not active; active: {sorted(rs.active_breakers()) or 'none'}")
        return 1
    print(f"You are resuming breaker {a.breaker} after reviewing why it tripped. Type RESUME to continue: ", end="")
    if input().strip() != "RESUME":
        print("aborted")
        return 1
    rs.resume(a.breaker, a.operator, a.note, _now_ms())
    print(f"resumed {a.breaker} by {a.operator}")
    return 0


def cmd_dashboard(a: argparse.Namespace) -> int:
    from autotrade.api.dashboard import serve

    print(f"dashboard: http://127.0.0.1:{a.port}  (data: {a.data_dir})", flush=True)
    with contextlib.suppress(KeyboardInterrupt):
        serve(a.data_dir, a.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="autotrade")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in (
        "collect",
        "run",
        "status",
        "sign-interim",
        "dashboard",
        "backtest-fetch",
        "backtest",
        "resume-breaker",
    ):
        s = sub.add_parser(name)
        s.add_argument("--data-dir", type=Path, default=Path("data"))
        if name in ("collect", "run"):
            s.add_argument("--rpc-url", default=RPC_DEFAULT)
            s.add_argument("--once", action="store_true")
        if name == "run":
            s.add_argument("--every", type=float, default=15.0, help="engine cycle seconds")
            s.add_argument("--sweep-every", type=float, default=120.0, help="wide discovery/poll seconds")
        if name == "backtest-fetch":
            s.add_argument("--pages", type=int, default=10)
            s.add_argument("--refresh-universe", action="store_true")
        if name == "dashboard":
            s.add_argument("--port", type=int, default=8765)
        if name == "resume-breaker":
            s.add_argument("--breaker", required=True)
            s.add_argument("--operator", required=True)
            s.add_argument("--note", required=True)
        if name == "sign-interim":
            s.add_argument("--operator", required=True)
            s.add_argument("--note", required=True)
    a = ap.parse_args(argv)
    return {
        "collect": cmd_collect,
        "run": cmd_run,
        "status": cmd_status,
        "sign-interim": cmd_sign_interim,
        "dashboard": cmd_dashboard,
        "backtest-fetch": cmd_backtest_fetch,
        "backtest": cmd_backtest,
        "resume-breaker": cmd_resume_breaker,
    }[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
