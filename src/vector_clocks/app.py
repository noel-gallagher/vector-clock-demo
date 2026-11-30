from collections.abc import Callable
from dataclasses import dataclass

from .simulation import Simulation

type SimulationFactory = Callable[[int], Simulation]
type NodeLauncher = Callable[[str, int], None]


@dataclass(frozen=True, kw_only=True)
class Application:
    create_simulation: SimulationFactory
    start_node: NodeLauncher
