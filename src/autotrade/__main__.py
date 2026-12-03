"""CLI: python -m autotrade collect --data-dir DIR"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from autotrade.collector.loop import Collector, CollectorConfig
from autotrade.providers.http import HttpClient
from autotrade.providers.sources import DEFAULT_PACING, RPC_DEFAULT
from autotrade.storage.db import connect
from autotrade.storage.market import MARKET_MIGRATIONS
from autotrade.storage.migrate import apply_migrations


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="autotrade")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect", help="run market data collector (paper only, read-only network)")
    c.add_argument("--data-dir", type=Path, default=Path("data"))
    c.add_argument("--rpc-url", default=RPC_DEFAULT)
    c.add_argument("--once", action="store_true", help="one discovery + one poll, then exit")
    a = ap.parse_args(argv)

    a.data_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(a.data_dir / "collector.log")],
    )
    conn = connect(a.data_dir / "market.db")
    apply_migrations(conn, MARKET_MIGRATIONS)
    col = Collector(conn, HttpClient(DEFAULT_PACING), CollectorConfig(rpc_url=a.rpc_url))
    if a.once:
        col.discover()
        import time

        logging.getLogger("autotrade").info("once %s", col.poll(time.time_ns() // 1_000_000))
        return 0
    try:
        col.run_forever()
    except KeyboardInterrupt:
        logging.getLogger("autotrade").info("stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
