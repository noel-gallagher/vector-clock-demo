from dataclasses import dataclass
from enum import StrEnum


class ClockRelation(StrEnum):
    BEFORE = "before"
    AFTER = "after"
    EQUAL = "equal"
    CONCURRENT = "concurrent"


@dataclass(frozen=True)
class VectorClock:

    counters: tuple[int, ...]

    @classmethod
    def zero(cls, node_count: int) -> "VectorClock":
        if node_count < 0:
            raise ValueError("node count must be non-negative")
        return cls((0,) * node_count)

    def tick(self, node_index: int) -> "VectorClock":
        if not 0 <= node_index < len(self.counters):
            raise IndexError("node index out of range")

        counters = list(self.counters)
        counters[node_index] += 1
        return VectorClock(tuple(counters))

    def merge(self, other: "VectorClock") -> "VectorClock":
        counters = tuple(
            max(left, right)
            for left, right in zip(self.counters, other.counters, strict=True)
        )
        return VectorClock(counters)

    def compare(self, other: "VectorClock") -> ClockRelation:
        behind = False
        ahead = False
        for left, right in zip(self.counters, other.counters, strict=True):
            behind |= left < right
            ahead |= left > right

        if behind and ahead:
            return ClockRelation.CONCURRENT
        if behind:
            return ClockRelation.BEFORE
        if ahead:
            return ClockRelation.AFTER
        return ClockRelation.EQUAL
