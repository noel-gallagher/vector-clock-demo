import pytest

from vector_clocks import ClockRelation, VectorClock


def test_tick_increments_only_one_counter_and_preserves_original_clock():
    clock = VectorClock.zero(3)

    assert clock.tick(1).counters == (0, 1, 0)
    assert clock.counters == (0, 0, 0)


@pytest.mark.parametrize("node_index", [-1, 3])
def test_tick_rejects_an_invalid_node_index(node_index):
    with pytest.raises(IndexError):
        VectorClock.zero(3).tick(node_index)


def test_merge_takes_the_maximum_of_each_counter():
    left = VectorClock((2, 0, 1))
    right = VectorClock((1, 3, 1))

    assert left.merge(right).counters == (2, 3, 1)


@pytest.mark.parametrize(
    ("left", "right", "relation"),
    [
        ((1, 1, 0), (1, 2, 0), ClockRelation.BEFORE),
        ((1, 2, 0), (1, 1, 0), ClockRelation.AFTER),
        ((1, 1, 0), (1, 1, 0), ClockRelation.EQUAL),
        ((1, 0, 0), (0, 1, 0), ClockRelation.CONCURRENT),
    ],
)
def test_compare(left, right, relation):
    assert VectorClock(left).compare(VectorClock(right)) == relation


@pytest.mark.parametrize("method", [VectorClock.compare, VectorClock.merge])
def test_operations_reject_clocks_with_different_node_counts(method):
    with pytest.raises(ValueError):
        method(VectorClock((1, 0)), VectorClock((0, 1, 0)))


def test_zero_rejects_a_negative_node_count():
    with pytest.raises(ValueError):
        VectorClock.zero(-1)
