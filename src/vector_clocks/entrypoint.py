from functools import partial

from .app import Application
from .cli import run
from .node import NODES, Node
from .server import serve_node
from .transport import HttpSimulation, transmit_message


def _node_addresses(base_port: int) -> dict[str, tuple[str, int]]:
    return {node: ("127.0.0.1", base_port + index) for index, node in enumerate(NODES)}


def _node_urls(addresses: dict[str, tuple[str, int]]) -> dict[str, str]:
    return {node: f"http://{host}:{port}" for node, (host, port) in addresses.items()}


def _connect(base_port: int) -> HttpSimulation:
    return HttpSimulation(_node_urls(_node_addresses(base_port)))


def _start_node(name: str, base_port: int) -> None:
    addresses = _node_addresses(base_port)
    transmit = partial(transmit_message, _node_urls(addresses))
    serve_node(Node(name), addresses[name], transmit)


_HTTP_APPLICATION = Application(create_simulation=_connect, start_node=_start_node)


def main(argv: list[str] | None = None, *, application: Application | None = None) -> None:
    if application is None:
        application = _HTTP_APPLICATION
    run(argv, application=application)
