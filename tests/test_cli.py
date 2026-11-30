import json

import pytest

from vector_clocks import Application, InMemorySimulation, main


@pytest.fixture
def in_memory_application():
    simulation = InMemorySimulation()

    def start_node(name, base_port):
        pytest.fail(f"Unexpected launch of node {name} with base port {base_port}")

    return Application(create_simulation=lambda _: simulation, start_node=start_node)


def test_cli_runs_simulation_commands(capsys, in_memory_application):
    def run(*args):
        main(list(args), application=in_memory_application)
        return json.loads(capsys.readouterr().out)

    assert run("send", "A", "B")["timestamp"] == [1, 0, 0]
    assert run("local", "B")["clock"] == [0, 1, 0]
    assert run("receive", "A", "1") == {"id": 1, "node": "B", "clock": [1, 2, 0]}
    assert run("state", "A")["pending"] == []


def test_cli_reports_a_simulation_error(capsys, in_memory_application):
    with pytest.raises(SystemExit) as error:
        main(["receive", "A", "1"], application=in_memory_application)

    assert error.value.code == 1
    assert "Unknown pending message: 1" in capsys.readouterr().err


def test_entrypoint_uses_injected_application_services(capsys):
    simulation_ports = []
    launched_nodes = []

    def create_simulation(base_port):
        simulation_ports.append(base_port)
        return InMemorySimulation()

    def start_node(name, base_port):
        launched_nodes.append((name, base_port))

    application = Application(create_simulation=create_simulation, start_node=start_node)

    main(["--base-port", "8300", "serve", "B"], application=application)
    assert launched_nodes == [("B", 8300)]
    assert simulation_ports == []

    main(["--base-port", "8400", "local", "C"], application=application)
    assert json.loads(capsys.readouterr().out) == {"node": "C", "clock": [0, 0, 1]}
    assert simulation_ports == [8400]
    assert launched_nodes == [("B", 8300)]


@pytest.mark.parametrize(
    ("left", "right", "relation"),
    [("1,0,0", "1,2,0", "before"), ("0,0,1", "1,2,0", "concurrent")],
)
def test_client_compares_timestamps(left, right, relation, capsys):
    main(["compare", left, right])

    assert capsys.readouterr().out == f"{relation}\n"
