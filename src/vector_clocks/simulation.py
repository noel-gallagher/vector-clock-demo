from typing import Protocol

from .clock import VectorClock
from .node import NODES, Message, Node
from .views import event_view, message_view, receipt_view, state_view


class SimulationError(Exception):
    """An operation on the simulation failed."""


class Simulation(Protocol):
    def state(self, node: str) -> dict: ...
    def local_event(self, node: str) -> dict: ...
    def send(self, sender: str, recipient: str) -> dict: ...
    def deliver(self, sender: str, message_id: int) -> dict: ...


class InMemorySimulation:
    def __init__(self) -> None:
        self._nodes = {name: Node(name) for name in NODES}

    def state(self, node: str) -> dict:
        return state_view(self._node(node))

    def local_event(self, node: str) -> dict:
        return event_view(node, self._node(node).local_event())

    def send(self, sender: str, recipient: str) -> dict:
        sender_node = self._node(sender)
        self._node(recipient)
        return message_view(sender_node.send(recipient))

    def deliver(self, sender: str, message_id: int) -> dict:
        node = self._node(sender)
        if type(message_id) is not int or message_id < 1:
            raise SimulationError("id must be a positive integer")
        try:
            message, clock = node.deliver(message_id, self._receive)
        except KeyError:
            raise SimulationError(f"Unknown pending message: {message_id}") from None
        return receipt_view(message, clock)

    def _node(self, name: str) -> Node:
        try:
            return self._nodes[name]
        except KeyError:
            raise SimulationError(f"Unknown node: {name}") from None

    def _receive(self, message: Message) -> VectorClock:
        return self._node(message.recipient).receive(message)
