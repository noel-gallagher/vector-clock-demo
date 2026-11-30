import argparse
import json

from .app import Application
from .clock import VectorClock
from .node import NODES
from .simulation import SimulationError


def _clock(value: str) -> VectorClock:
    try:
        counters = tuple(int(counter) for counter in value.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("Use comma-separated integers") from None
    if any(counter < 0 for counter in counters):
        raise argparse.ArgumentTypeError("Clock counters must be non-negative")
    return VectorClock(counters)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run and explore three vector clock nodes.")
    parser.add_argument(
        "--base-port", type=int, default=8000, help="Port for node A (default: 8000)"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    serve = commands.add_parser("serve", help="Start one node's HTTP server")
    serve.add_argument("node", choices=NODES)

    state = commands.add_parser("state", help="Show a node's clock and pending messages")
    state.add_argument("node", choices=NODES)
    local = commands.add_parser("local", help="Record a local event")
    local.add_argument("node", choices=NODES)

    send = commands.add_parser("send", help="Send a message and return its ID")
    send.add_argument("sender", choices=NODES)
    send.add_argument("recipient", choices=NODES)

    receive = commands.add_parser("receive", help="Deliver a pending message from its sender")
    receive.add_argument("sender", choices=NODES)
    receive.add_argument("id", type=int)

    compare = commands.add_parser("compare", help="Compare two comma-separated clocks")
    compare.add_argument("left", type=_clock)
    compare.add_argument("right", type=_clock)
    return parser


def run(argv: list[str] | None, *, application: Application) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    if not 1 <= args.base_port <= 65536 - len(NODES):
        parser.error("--base-port must leave room for all three node ports")

    try:
        if args.command == "serve":
            application.start_node(args.node, args.base_port)
            return
        if args.command == "compare":
            print(args.left.compare(args.right))
            return

        simulation = application.create_simulation(args.base_port)
        match args.command:
            case "state":
                result = simulation.state(args.node)
            case "local":
                result = simulation.local_event(args.node)
            case "send":
                result = simulation.send(args.sender, args.recipient)
            case "receive":
                result = simulation.deliver(args.sender, args.id)
    except (SimulationError, OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

    print(json.dumps(result, indent=2))
