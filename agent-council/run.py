#!/usr/bin/env python3
"""Agent Council – give a team of Claude agents a topic and watch them work in an animated office.

  python run.py                         open the office; start a topic from the page
  python run.py "topic" [--budget 10]   start a topic right away
  python run.py --demo                  watch a scripted demo (no API key needed)
  python run.py --replay runs/<dir>     replay a recorded session
  python run.py "topic" --no-ui         terminal only
"""
from __future__ import annotations

import argparse
import sys
import threading
import webbrowser
from pathlib import Path

from council.bus import EventBus
from council.config import RUNS_DIR, ConfigError, load_ids
from council.terminal import TerminalPrinter, command_loop


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Agent Council: a self-improving AI team in an animated office.")
    p.add_argument("topic", nargs="?", help="what the council should work on")
    p.add_argument("--budget", type=float, default=10.0, help="hard spending cap per topic in USD (default 10)")
    p.add_argument("--autonomous", action="store_true", help="no human at the gates: approvals are answered automatically")
    p.add_argument("--continue", dest="continue_run", metavar="RUN_DIR", help="build on a previous run's dossier")
    p.add_argument("--demo", action="store_true", help="play the scripted demo (no API calls)")
    p.add_argument("--replay", metavar="RUN_DIR", help="replay a recorded run (runs/<dir>)")
    p.add_argument("--speed", type=float, default=1.0, help="playback speed for --demo/--replay")
    p.add_argument("--no-ui", action="store_true", help="terminal only, no browser office")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true", help="don't open a browser tab automatically")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    bus = EventBus()
    from council.web.app import Hub  # imported late so --help works without FastAPI

    if args.demo or args.replay:
        from council.player import Player, load_recording
        if args.demo:
            from council.demo import build_demo_events
            events, mode = build_demo_events(), "demo"
        else:
            events, mode = load_recording(Path(args.replay)), "replay"
        player = Player(bus, events, speed=args.speed, interactive_gates=(mode == "demo"))
        hub = Hub(bus, mode, player=player)
    else:
        import anthropic
        from council.controller import SessionController
        try:
            ids = load_ids()
        except ConfigError as exc:
            print(exc, file=sys.stderr)
            return 2
        client = anthropic.Anthropic()

        def factory(autonomous: bool = args.autonomous):
            return SessionController(client, bus, ids, runs_dir=RUNS_DIR, autonomous=autonomous)

        hub = Hub(bus, "live", controller_factory=factory,
                  defaults={"budget_usd": args.budget, "autonomous": args.autonomous})
        if args.topic:
            result = hub.command({"cmd": "start", "topic": args.topic, "budget_usd": args.budget,
                                  "autonomous": args.autonomous, "continue_run": args.continue_run})
            if not result.get("ok"):
                print(f"Couldn't start: {result.get('error')}", file=sys.stderr)
                return 1

    if args.no_ui:
        if hub.mode == "live" and not args.topic:
            print("Give a topic when using --no-ui.", file=sys.stderr)
            return 2
        printer = TerminalPrinter(verbose=True)
        bus.subscribe(printer)
        for event in bus.snapshot():
            printer(event)
        hub.on_client_connected()
        done = threading.Event()
        try:
            command_loop(hub, printer, done)
        except KeyboardInterrupt:
            hub.command({"cmd": "finish"})
        return 0

    import uvicorn
    from council.web.app import create_app

    bus.subscribe(TerminalPrinter(verbose=False))  # keep important things visible in the terminal too
    url = f"http://127.0.0.1:{args.port}/"
    print(f"\n  Agent Council office: {url}\n  (Ctrl+C to stop watching – the cloud session keeps its state)\n")
    if not args.no_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    try:
        uvicorn.run(create_app(hub), host="127.0.0.1", port=args.port, log_level="warning")
    finally:
        if hub.controller is not None:
            hub.controller.finish()
    return 0


if __name__ == "__main__":
    sys.exit(main())
