import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .node import MessageTransmitter, Node
from .transport import (
    RequestError,
    parse_message,
    parse_message_id,
    parse_node_name,
)
from .views import event_view, message_view, receipt_view, state_view

logger = logging.getLogger(__name__)


class NodeServer(ThreadingHTTPServer):
    def __init__(
        self, address: tuple[str, int], node: Node, transmit: MessageTransmitter
    ) -> None:
        self.node = node
        self.transmit = transmit
        super().__init__(address, NodeHandler)


def serve_node(
    node: Node, address: tuple[str, int], transmit: MessageTransmitter
) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with NodeServer(address, node, transmit) as server:
        host, port = server.server_address
        print(f"Node {node.name} listening on http://{host}:{port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


class NodeHandler(BaseHTTPRequestHandler):
    server: NodeServer
    timeout = 5

    def do_GET(self) -> None:
        if self.path != "/state":
            self._respond(404, {"error": "Unknown endpoint"})
            return

        self._respond(200, state_view(self.server.node))

    def do_POST(self) -> None:
        try:
            status, result = self._apply_event()
        except (TypeError, ValueError) as error:
            self._respond(400, {"error": str(error)})
        except KeyError as error:
            self._respond(404, {"error": f"Unknown pending message: {error.args[0]}"})
        except RequestError as error:
            logger.warning(
                "node=%s event=delivery_failed error=%s", self.server.node.name, error
            )
            self._respond(502, {"error": str(error)})
        else:
            self._respond(status, result)

    def _apply_event(self) -> tuple[int, dict]:
        node = self.server.node
        match self.path:
            case "/events/local":
                self._read_json()
                return 200, event_view(node.name, node.local_event())
            case "/messages":
                recipient = parse_node_name(self._read_json(), "recipient")
                return 201, message_view(node.send(recipient))
            case "/messages/deliver":
                message_id = parse_message_id(self._read_json())
                message, clock = node.deliver(message_id, self.server.transmit)
            case "/messages/receive":
                message = parse_message(self._read_json())
                clock = node.receive(message)
            case _:
                return 404, {"error": "Unknown endpoint"}
        return 200, receipt_view(message, clock)

    def _read_json(self) -> dict:
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Expected an application/json request body")

        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 4096:
            raise ValueError("Expected a JSON body of up to 4096 bytes")

        try:
            body = json.loads(self.rfile.read(length))
        except (ValueError, RecursionError):
            raise ValueError("Invalid JSON body") from None
        if not isinstance(body, dict):
            raise TypeError("Expected a JSON object")
        return body

    def _respond(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
