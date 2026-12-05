
"""Commandes locales du moteur Kraken PAPER."""

import argparse
import json
import sqlite3
import sys
import time
import tomllib
from decimal import InvalidOperation
from pathlib import Path

import ccxt

from app.core.env import repo_root
from app.market.feed import FeedError
from app.poc.engine import HISTORY_SYMBOLS, backtest, forward
from app.poc.market import account_cash, public_exchange
from app.poc.portfolio import Portfolio, journal, read_journal
from app.poc.strategy import D, Policy

DEFAULT_STATE = repo_root() / "data" / "kraken-refactor.sqlite3"
MAX_CAPITAL = D("9.37")
TRANSIENT_ERRORS = (ccxt.NetworkError, FeedError)


def load_policy(path: Path | None) -> Policy:
    if path is None:
        return Policy()
    with path.open("rb") as file:
        data = tomllib.load(file, parse_float=D)
    for name in ("min_volume", "max_spread", "risk_pct", "exposure", "fee"):
        if name in data:
            data[name] = D(str(data[name]))
    for name in ("scan_size", "slippage_bps", "max_hold_bars"):
        if name in data and type(data[name]) is not int:
            raise ValueError(f"{name} doit être un entier")
    return Policy(**data)


def emit(result: dict, *, file=sys.stdout) -> None:
    print(json.dumps(result, default=str, ensure_ascii=False), file=file, flush=True)


def run(args, policy: Policy) -> int:
    initial = args.capital
    if initial is None and not args.state.exists():
        initial = min(account_cash(), MAX_CAPITAL)

    exchange = public_exchange()
    try:
        if not args.loop:
            with journal(args.state, policy, initial) as portfolio:
                cycle = forward(exchange, portfolio, policy)
                summary = portfolio.summary(policy)
            emit({"cycle": cycle, **summary})
            return 2 if cycle["status"] == "scan_retry" else 0

        emit({"status": "started", "state": str(args.state), "interval_seconds": args.interval})
        while True:
            try:
                with journal(args.state, policy, initial) as portfolio:
                    cycle = forward(exchange, portfolio, policy)
                    equity = portfolio.equity
                initial = None
                if cycle["status"] != "already_scanned":
                    emit({"cycle": cycle, "equity_eur": equity})
            except TRANSIENT_ERRORS as error:
                emit({"status": "retry", "reason": type(error).__name__}, file=sys.stderr)
            time.sleep(args.interval)
    finally:
        exchange.session.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Proof of concept Kraken spot EUR · PAPER")
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("run", help="Exécuter un cycle PAPER ou suivre le portefeuille")
    start.add_argument("--state", type=Path, default=DEFAULT_STATE)
    start.add_argument("--capital", type=D, help="Capital initial fictif. Défaut : EUR disponibles sur Kraken, plafonnés à 9,37.")
    start.add_argument("--policy", type=Path, help="Surcharges de stratégie au format TOML")
    start.add_argument("--loop", action="store_true", help="Continuer à surveiller le portefeuille")
    start.add_argument("--interval", type=int, default=300, help="Intervalle de surveillance en secondes")
    report = commands.add_parser("report", help="Lire le journal PAPER")
    report.add_argument("--state", type=Path, default=DEFAULT_STATE)
    report.add_argument("--trades", action="store_true", help="Inclure tous les trades clôturés")
    replay = commands.add_parser("backtest", help="Rejouer les bougies Kraken avec la politique du PoC")
    replay.add_argument("--days", type=int, default=90)
    replay.add_argument("--symbols", nargs="+", default=HISTORY_SYMBOLS)
    replay.add_argument("--capital", type=D, default=MAX_CAPITAL)
    replay.add_argument("--policy", type=Path)
    commands.add_parser("account", help="Lire les EUR disponibles avec la clé Kraken de .env.local")
    args = parser.parse_args(argv)
    if args.command == "backtest" and not (1 <= args.days <= 107):
        parser.error("--days doit être compris entre 1 et 107 (limite REST OHLC et préchauffage)")
    if args.command == "run" and not (30 <= args.interval <= 3600):
        parser.error("--interval doit être compris entre 30 et 3600 secondes")

    try:
        if args.command == "account":
            emit({"eur_available": account_cash()})
            return 0
        if args.command == "report":
            policy, portfolio = read_journal(args.state)
            result = portfolio.summary(policy)
            if args.trades:
                result["trades"] = portfolio.trades
            emit(result)
            return 0
        policy = load_policy(args.policy)
        if args.command == "run":
            return run(args, policy)

        exchange = public_exchange()
        try:
            emit(backtest(exchange, Portfolio.new(args.capital), policy, tuple(args.symbols), args.days))
        finally:
            exchange.session.close()
        return 0
    except KeyboardInterrupt:
        return 130
    except (ccxt.BaseError, FeedError, sqlite3.Error, OSError, TypeError, InvalidOperation, ValueError) as error:
        # Les erreurs CCXT privées peuvent contenir du texte émis par l'exchange.
        detail = type(error).__name__ if isinstance(error, ccxt.BaseError) else str(error)
        emit({"error": detail}, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
