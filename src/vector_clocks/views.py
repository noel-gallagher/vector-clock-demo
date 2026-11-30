from .clock import VectorClock
from .node import NODES, Message, Node


def message_view(message: Message) -> dict:
    return {
        "id": message.id,
        "sender": message.sender,
        "recipient": message.recipient,
        "timestamp": list(message.timestamp.counters),
    }


def state_view(node: Node) -> dict:
    clock, pending = node.snapshot()
    return {
        "node": node.name,
        "nodes": list(NODES),
        "clock": list(clock.counters),
        "pending": [message_view(message) for message in pending],
    }


def event_view(node: str, clock: VectorClock) -> dict:
    return {"node": node, "clock": list(clock.counters)}


def receipt_view(message: Message, clock: VectorClock) -> dict:
    return {"id": message.id, "node": message.recipient, "clock": list(clock.counters)}
