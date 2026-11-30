# Vector Clocks

a demo of vector clocks. can be expanded with persistence (ie WAL recovery with snapshotting), conflict resolution (merge strategy when concurrent update detected), etc

Requires Python 3.12+ and uv.

## Start the nodes

Open three terminals and run one of these commands in each. Leave all three running.

```sh
uv run vector-clocks serve A  # 127.0.0.1:8000
uv run vector-clocks serve B  # 127.0.0.1:8001
uv run vector-clocks serve C  # 127.0.0.1:8002
```

Each node starts with its own clock at `[0, 0, 0]`. The counter positions are always A, B, and C. Each server logs events in its own terminal.

## Deliver a message from A to B

Run these commands in a fourth terminal against freshly started nodes.

```sh
uv run vector-clocks send A B
uv run vector-clocks local B
uv run vector-clocks local C
uv run vector-clocks receive A 1
uv run vector-clocks state B
```

| Command | What happens |
| --- | --- |
| `send A B` | A advances to `[1, 0, 0]` and queues a message for B with that timestamp. The command returns message ID `1`. |
| `local B` | B records an event and advances to `[0, 1, 0]` while the message is still queued on A. |
| `local C` | C records an independent event and advances to `[0, 0, 1]`. |
| `receive A 1` | A sends its queued message `1` over HTTP to B. B merges the timestamp and then increments its own counter, reaching `[1, 2, 0]`. |
| `state B` | Prints B's current clock, `[1, 2, 0]`. |

In `receive A 1`, A is the sender that holds the queued message. B is already recorded as the recipient. Use the ID printed by `send` if you've queued earlier messages. A failed delivery leaves the message queued on A for retry.

## Compare the events

```sh
uv run vector-clocks compare 1,0,0 1,2,0  # before
uv run vector-clocks compare 0,0,1 1,2,0  # concurrent
```

The first comparison shows that A's send happened before B's receive. The second shows that C's local event was concurrent with B's receive.

To see A's timestamp reach C through B:

```sh
uv run vector-clocks send B C
uv run vector-clocks receive B 1
```

B sends with `[1, 3, 0]`. C merges that timestamp with its own clock and advances to `[1, 3, 2]`. The first counter shows that C has learned about A's event through B.

## Tests

pytest:

```sh
uv run pytest
```

## lint

ruff check
