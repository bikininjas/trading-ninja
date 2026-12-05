"""Point d'entrée du moteur — papier par défaut, live sous verrous explicites.

    python -m app.main --once
    python -m app.main --cycles 5 --interval 60
    python -m app.main --status

Le mode `live` exige `TRADING_MODE=live`, `EXCHANGE_SANDBOX_MODE=false` et
`I_UNDERSTAND_REAL_MONEY=true`, puis une réconciliation propre au démarrage.
Aucun de ces verrous n'est posé par ce fichier.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime, timedelta, timezone

from app.core.settings import Settings, load_settings
from app.db.repository import PostgresRepository
from app.exchange.kraken import build_exchange, verify_key_permissions
from app.execution.factory import make_broker
from app.llm.client import SignalClient
from app.runtime.orchestrator import CycleReport, Orchestrator
from app.runtime.reconciliation import inspect_exchange
from app.runtime.scheduler import decision_delay_seconds, next_candle_close
from app.runtime.heartbeat import run_with_heartbeat

__all__ = ["main"]


async def _status(repo: PostgresRepository, mode: str) -> None:
    state, cooldown = await repo.state(mode)
    print(f"mode {mode} · état {state}" + (f" · cooldown jusqu'à {cooldown:%Y-%m-%d %H:%M} UTC"
                                          if cooldown else ""))
    for label, table in (("signaux", "llm_signals"), ("décisions", "risk_evaluations"),
                         ("positions", "positions"), ("ordres", "orders")):
        rows = await repo.recent(table, mode, limit=3)
        print(f"\n{label} (3 derniers) :")
        if not rows:
            print("  aucun")
            continue
        for row in rows:
            if table == "llm_signals":
                print(f"  {row['created_at']:%H:%M} {row['symbol']} {row['action']} "
                      f"{row['confidence']:.2f} · {row['market_regime']} · {row['thesis'][:80]}")
            elif table == "risk_evaluations":
                print(f"  {row['created_at']:%H:%M} {row['symbol']} "
                      f"{'APPROUVÉ' if row['approved'] else row['rejection_code']} "
                      f"{row['rejection_details'] or ''}"[:160])
            elif table == "positions":
                print(f"  {row['opened_at']:%H:%M} {row['symbol']} {row['status']} "
                      f"entrée {row['entry_price']} stop {row['stop_loss_price']} "
                      f"net {row['net_pnl_quote']} ({row['exit_reason'] or '—'})")
            else:
                print(f"  {row['created_at']:%H:%M} {row['symbol']} {row['purpose']} "
                      f"{row['status']} {row['requested_amount']} @ {row['average_fill_price']}")


async def _serve(orchestrator: Orchestrator, timeframe: str, *, max_cycles: int = 0,
                 repo: PostgresRepository | None = None) -> None:
    """Boucle alignée sur les clôtures de bougies, pas sur un intervalle fixe."""
    async def keep_database_ready() -> None:
        if repo is None:
            return
        while True:
            try:
                if await repo.ensure_connected():
                    print("connexion PostgreSQL rétablie pendant l’attente", flush=True)
                return
            except Exception as exc:
                print(f"PostgreSQL indisponible pendant l’attente ({type(exc).__name__}) ; nouvel essai dans 10 s", flush=True)
                await asyncio.sleep(10)

    cycle = 0
    while max_cycles <= 0 or cycle < max_cycles:
        await keep_database_ready()
        timeframe = getattr(orchestrator, "decision_timeframe", timeframe)
        next_close = next_candle_close(datetime.now(timezone.utc), timeframe)
        cycle += 1
        report: CycleReport = await orchestrator.run_once()
        suffix = "" if max_cycles <= 0 else f"/{max_cycles}"
        print(f"\n=== cycle {cycle}{suffix} ({report.elapsed_ms} ms) ===")
        for line in report.lines():
            print(line)
        if max_cycles > 0 and cycle >= max_cycles:
            break
        current = getattr(orchestrator, "decision_timeframe", timeframe)
        if current != timeframe:
            timeframe = current
            next_close = next_candle_close(datetime.now(timezone.utc), timeframe)
        now = datetime.now(timezone.utc)
        delay = decision_delay_seconds(timeframe)
        wait = (next_close - now).total_seconds() + delay
        if wait > 0:
            evaluation_at = next_close + timedelta(seconds=delay)
            print(
                f"prochaine bougie {timeframe} clôturée à "
                f"{next_close:%Y-%m-%d %H:%M} UTC ; évaluation à "
                f"{evaluation_at:%Y-%m-%d %H:%M} UTC — attente {wait / 60:.1f} min",
                flush=True,
            )
            loop = asyncio.get_running_loop()
            deadline = loop.time() + wait
            next_notice = loop.time() + 300.0
            while (remaining := deadline - loop.time()) > 0:
                interval = min(30.0, remaining, max(0, next_notice - loop.time()))
                await asyncio.sleep(interval)
                await keep_database_ready()
                reload = getattr(orchestrator, "reload_configuration", None)
                if reload:
                    await reload()
                    current = getattr(orchestrator, "decision_timeframe", timeframe)
                    if current != timeframe:
                        timeframe = current
                        next_close = next_candle_close(datetime.now(timezone.utc), timeframe)
                        evaluation_at = next_close + timedelta(seconds=decision_delay_seconds(timeframe))
                        deadline = loop.time() + max(0, (evaluation_at - datetime.now(timezone.utc)).total_seconds())
                if loop.time() >= next_notice and loop.time() < deadline:
                    print(f"veille active · prochaine évaluation à {evaluation_at:%Y-%m-%d %H:%M} UTC", flush=True)
                    next_notice = loop.time() + 300.0
        else:
            print(
                f"bougie {next_close:%H:%M} UTC clôturée pendant le cycle : "
                "évaluation immédiate",
                flush=True,
            )


async def _run(args: argparse.Namespace, *, settings: Settings | None = None,
               signal_factory=None, candidate_symbols=None, exchange_factory=None) -> int:
    supplied_settings = settings is not None
    settings = settings or load_settings(env_file=args.config)
    if settings.mode == "testnet":
        print(
            "REFUS : Kraken spot n'a pas de testnet dans CCXT 4.5.91. "
            "Utiliser paper, ou live avec les deux verrous.",
            file=sys.stderr,
        )
        return 2

    repo = await PostgresRepository.connect(settings.database())
    try:
        if args.status:
            await _status(repo, settings.execution_mode)
            return 0

        exchange = exchange_factory(settings) if exchange_factory else build_exchange(
            api_key=settings.exchange.api_key, secret=settings.exchange.secret
        )
        exchange.load_markets()
        broker_options = {"fee_override": settings.exchange.taker_fee} if candidate_symbols else {}
        if settings.mode == "live":
            verify_key_permissions(exchange)
            # On ne démarre jamais en live sur un état douteux : une position
            # sans stop couvrant doit être liquidée ou réconciliée avant tout.
            from app.core.coordination import financial_guard
            from app.runtime.execution_recovery import recover_executions
            recovery_broker=make_broker(settings,exchange,settings.exchange.allowed_symbols,repo=repo, **broker_options)
            async with financial_guard(repo,settings.execution_mode):
                await recover_executions(repo,recovery_broker,settings.execution_mode,settings.exchange.quote_currency,include_trades=True)
            plan = await inspect_exchange(
                repo, exchange, settings.execution_mode,
                tuple(dict.fromkeys((*settings.exchange.allowed_symbols,
                                      *(p.symbol for p in await repo.open_positions(settings.execution_mode)))))
                if candidate_symbols else settings.exchange.allowed_symbols,
                quote_currency=settings.exchange.quote_currency,
            )
            if not plan.clean:
                for line in plan.lines():
                    print(line)
                print(
                    "REFUS : réconciliation non propre. Lancer "
                    "`scripts/reconcile.py --mode live --apply --confirm` "
                    "après vérification, puis redémarrer.",
                    file=sys.stderr,
                )
                return 2
        client = signal_factory(exchange) if signal_factory else SignalClient(settings.llm)
        if not args.no_warmup:
            print(f"préchauffage du modèle {settings.llm.model}…", flush=True)
            ready = await client.warmup()
            print("  modèle chargé" if ready else "  ATTENTION : préchauffage impossible, "
                  "les appels risquent de basculer en repli")
        broker = make_broker(settings, exchange, settings.exchange.allowed_symbols, repo=repo, **broker_options)
        orchestrator = Orchestrator(
            settings, repo, exchange, client, broker,
            settings_loader=(None if supplied_settings else
                             lambda **kwargs: load_settings(env_file=args.config, **kwargs)),
            candidate_symbols=(lambda: tuple(symbol for symbol in candidate_symbols()
                                             if symbol in exchange.markets)) if candidate_symbols else None,
        )

        async def work():
            if args.serve:
                await _serve(
                    orchestrator, settings.exchange.daily_timeframe_decision,
                    max_cycles=args.serve_cycles, repo=repo,
                )
                return

            for cycle in range(1, args.cycles + 1):
                report = await orchestrator.run_once()
                print(f"\n=== cycle {cycle}/{args.cycles} ({report.elapsed_ms} ms) ===")
                for line in report.lines():
                    print(line)
                if cycle < args.cycles:
                    await asyncio.sleep(args.interval)

        await run_with_heartbeat(work, settings.database(), settings.execution_mode)
        return 0
    finally:
        original_error = sys.exc_info()[1]
        try:
            await asyncio.wait_for(repo.close(), timeout=3)
        except Exception as exc:
            if original_error is None:
                raise
            print(f"fermeture PostgreSQL impossible ({type(exc).__name__}) ; erreur initiale conservée", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Moteur de trading — mode papier")
    parser.add_argument("--config", help="fichier de configuration explicite (les variables d'environnement restent prioritaires)")
    parser.add_argument("--once", action="store_true", help="un seul cycle (défaut)")
    parser.add_argument("--cycles", type=int, default=1, help="nombre de cycles")
    parser.add_argument("--interval", type=float, default=60.0,
                        help="secondes entre deux cycles (défaut : 60)")
    parser.add_argument("--status", action="store_true", help="affiche l'état et l'historique")
    parser.add_argument("--no-warmup", action="store_true", help="ne pas préchauffer le modèle")
    parser.add_argument(
        "--serve", action="store_true",
        help="boucle alignée sur les bougies clôturées (une évaluation par bougie)",
    )
    parser.add_argument(
        "--serve-cycles", type=int, default=0,
        help="nombre de cycles de --serve avant arrêt (0 = jusqu'à interruption)",
    )
    args = parser.parse_args(argv)
    if args.cycles < 1:
        parser.error("--cycles doit être >= 1")
    if args.serve_cycles < 0:
        parser.error("--serve-cycles doit être >= 0")
    try:
        return asyncio.run(_run(args))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
