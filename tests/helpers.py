import sqlite3
from dataclasses import replace

from autotrade.broker.paper import FillLimits, PaperBroker
from autotrade.ledger.ledger import Entry, Ledger
from autotrade.marketstate.freshness import PoolSnapshot
from autotrade.risk.engine import AccountState, EntryIntent
from autotrade.risk.params import PROVISIONAL_DEFAULTS
from autotrade.storage.migrate import apply_migrations
from autotrade.storage.migrations import MIGRATIONS

# Test-only: an APPROVED copy of the provisional register so main-book paths are exercisable.
TEST_PARAMS = replace(PROVISIONAL_DEFAULTS, version="test-approved", status="APPROVED")
NOW = 1_800_000_000_000
USD = 1_000_000


def db():
    c = sqlite3.connect(":memory:", isolation_level=None)
    c.execute("PRAGMA foreign_keys=ON")
    apply_migrations(c, MIGRATIONS)
    return c


def funded(cash=100 * USD):
    c = db()
    l = Ledger(c)
    l.post("deposit", NOW - 10, "initial deposit", [Entry("CASH_USD", cash), Entry("EQUITY_CAPITAL", -cash)])
    return c, l


def snap(**kw):
    base = dict(
        snapshot_id="s1",
        pool_id="P1",
        mint="M1",
        reserve_usd_micro=100_000 * USD,
        reserve_token=1_000_000_000_000,
        fee_bps=30,
        received_at_ms=NOW - 1_000,
        source_ts_ms=NOW - 2_000,
        verified=True,
        conflict=False,
    )
    base.update(kw)
    return PoolSnapshot(**base)


def intent(**kw):
    base = dict(
        intent_id="i1",
        mint="M1",
        pool_id="P1",
        profile="short",
        stop_distance_bps=1_000,
        strategy_version="s-v1",
        strategy_status="ACTIVE",
        token_eligible=True,
        security_known=True,
        quote_allowed=True,
    )
    base.update(kw)
    return EntryIntent(**base)


def acct(**kw):
    base = dict(
        cash_usd_micro=100 * USD,
        equity_usd_micro=100 * USD,
        exposure_usd_micro=0,
        open_mints=frozenset(),
        start_of_day_equity_usd_micro=100 * USD,
        peak_equity_usd_micro=100 * USD,
        consecutive_losses=0,
        marks_complete=True,
    )
    base.update(kw)
    return AccountState(**base)


def broker(c, l, p=TEST_PARAMS):
    return PaperBroker(
        c,
        l,
        FillLimits(
            entry_max_age_ms=p.entry_max_age_ms_short,
            exit_max_age_ms=p.exit_max_age_ms,
            unknown_source_max_age_ms=p.unknown_source_max_age_ms,
            max_order_liq_bps=p.max_order_liq_bps,
            network_fee_usd_micro=p.network_fee_usd_micro,
        ),
    )
