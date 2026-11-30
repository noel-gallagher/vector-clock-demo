import logging
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock
from uuid import UUID, uuid4

from .clock import VectorClock

NODES = ("A", "B", "C")
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Message:
    id: int
    sender: str
    recipient: str
    timestamp: VectorClock
    delivery_id: UUID


type MessageTransmitter = Callable[[Message], VectorClock]


class Node:

    def __init__(self, name: str):
        self.name = name
        self._index = NODES.index(name)
        self._clock = VectorClock.zero(len(NODES))
        self._pending: dict[int, Message] = {}
        self._receipts: dict[UUID, VectorClock] = {}
        self._next_id = 1
        self._lock = Lock()

    def local_event(self) -> VectorClock:
        with self._lock:
            clock = self._clock.tick(self._index)
            self._clock = clock
        logger.info("node=%s event=local clock=%s", self.name, clock.counters)
        return clock

    def send(self, recipient: str) -> Message:
        if recipient not in NODES:
            raise ValueError(f"Unknown recipient {recipient}")

        with self._lock:
            self._clock = self._clock.tick(self._index)
            message = Message(self._next_id, self.name, recipient, self._clock, uuid4())
            self._pending[message.id] = message
            self._next_id += 1
        logger.info(
            "node=%s event=send message=%d recipient=%s clock=%s",
            self.name, message.id, recipient, message.timestamp.counters,
        )
        return message

    def deliver(
        self, message_id: int, transmit: MessageTransmitter
    ) -> tuple[Message, VectorClock]:
        with self._lock:
            message = self._pending[message_id]
        clock = transmit(message)
        with self._lock:
            self._pending.pop(message_id, None)
        logger.info(
            "node=%s event=delivered message=%d recipient=%s recipient_clock=%s",
            self.name, message_id, message.recipient, clock.counters,
        )
        return message, clock

    def receive(self, message: Message) -> VectorClock:
        if message.recipient != self.name:
            raise ValueError(f"{self.name} cannot receive a message addressed to {message.recipient}")
        with self._lock:
            receipt = self._receipts.get(message.delivery_id)
            if receipt is not None:
                return receipt
            clock = self._clock.merge(message.timestamp).tick(self._index)
            self._clock = clock
            self._receipts[message.delivery_id] = clock
        logger.info(
            "node=%s event=receive sender=%s message=%d message_clock=%s clock=%s",
            self.name, message.sender, message.id, message.timestamp.counters, clock.counters,
        )
        return clock

    def snapshot(self) -> tuple[VectorClock, tuple[Message, ...]]:
        with self._lock:
            return self._clock, tuple(self._pending.values())
