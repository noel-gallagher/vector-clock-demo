import json
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import UUID

from .clock import VectorClock
from .node import NODES, Message
from .simulation import SimulationError
from .views import message_view


class RequestError(Exception):
    pass


class HttpSimulation:
    def __init__(self, urls: dict[str, str]):
        self._urls = urls

    def state(self, node: str) -> dict:
        return self._request(node, "/state")

    def local_event(self, node: str) -> dict:
        return self._request(node, "/events/local", {})

    def send(self, sender: str, recipient: str) -> dict:
        if recipient not in NODES:
            raise SimulationError(f"Unknown node: {recipient}")
        return self._request(sender, "/messages", {"recipient": recipient})

    def deliver(self, sender: str, message_id: int) -> dict:
        return self._request(sender, "/messages/deliver", {"id": message_id})

    def _request(self, node: str, path: str, payload: dict | None = None) -> dict:
        try:
            url = self._urls[node]
        except KeyError:
            raise SimulationError(f"Unknown node: {node}") from None
        try:
            return request_json(url, path, payload)
        except RequestError as error:
            raise SimulationError(str(error)) from error


def parse_node_name(payload: dict, field: str) -> str:
    name = payload.get(field)
    if name not in NODES:
        raise ValueError(f"{field} must be one of {', '.join(NODES)}")
    return name


def parse_message_id(payload: dict) -> int:
    message_id = payload.get("id")
    if type(message_id) is not int or message_id < 1:
        raise ValueError("id must be a positive integer")
    return message_id


def _parse_clock(counters: object) -> VectorClock:
    if (
        not isinstance(counters, list)
        or len(counters) != len(NODES)
        or any(type(counter) is not int or counter < 0 for counter in counters)
    ):
        raise ValueError("Expected one non-negative integer per node")
    return VectorClock(tuple(counters))


def parse_message(payload: dict) -> Message:
    delivery_id = payload.get("delivery_id")
    if not isinstance(delivery_id, str):
        raise TypeError("delivery_id must be a UUID")
    return Message(
        parse_message_id(payload),
        parse_node_name(payload, "sender"),
        parse_node_name(payload, "recipient"),
        _parse_clock(payload.get("timestamp")),
        UUID(delivery_id),
    )


def transmit_message(peers: dict[str, str], message: Message) -> VectorClock:
    recipient = message.recipient
    payload = message_view(message)
    payload["delivery_id"] = str(message.delivery_id)
    try:
        receipt = request_json(peers[recipient], "/messages/receive", payload, timeout=2)
    except RequestError as error:
        raise RequestError(f"Delivery to {recipient} failed: {error}") from error

    try:
        if receipt.get("node") != recipient or parse_message_id(receipt) != message.id:
            raise ValueError("Receipt does not match the message")
        return _parse_clock(receipt.get("clock"))
    except ValueError as error:
        raise RequestError(f"Invalid acknowledgement from {recipient}") from error


def request_json(
    url: str, path: str, payload: dict | None = None, *, timeout: float = 5
) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {} if payload is None else {"Content-Type": "application/json"}
    request = Request(url.rstrip("/") + path, data=data, headers=headers)
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.load(response)
            if not isinstance(result, dict):
                raise TypeError("Expected a JSON object in the response")
            return result
    except HTTPError as error:
        with error:
            try:
                message = json.load(error).get("error") or error.reason
            except (ValueError, AttributeError, OSError, HTTPException):
                message = error.reason
        raise RequestError(f"HTTP {error.code}: {message}") from error
    except (OSError, HTTPException, TypeError, ValueError) as error:
        raise RequestError(str(error)) from error
