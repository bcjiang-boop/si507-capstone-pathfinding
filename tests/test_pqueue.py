import random

import pytest

from pathing.pqueue import HeapQueue, SortedListQueue

QUEUES = [HeapQueue, SortedListQueue]


@pytest.mark.parametrize("Q", QUEUES)
def test_pops_smallest_priority_first(Q):
    q = Q()
    for p, item in [(5, "e"), (1, "a"), (3, "c"), (2, "b"), (4, "d")]:
        q.push(p, item)
    assert [q.pop()[1] for _ in range(5)] == ["a", "b", "c", "d", "e"]


@pytest.mark.parametrize("Q", QUEUES)
def test_ties_come_out_in_insertion_order(Q):
    q = Q()
    for item in "xyz":
        q.push(1.0, item)
    assert [q.pop()[1] for _ in range(3)] == ["x", "y", "z"]


@pytest.mark.parametrize("Q", QUEUES)
def test_items_need_not_be_comparable(Q):
    q = Q()
    q.push(1, {"a": 1})
    q.push(1, {"b": 2})  # dicts cannot be ordered; ties must not compare them
    assert len(q) == 2
    q.pop()
    q.pop()
    assert len(q) == 0


@pytest.mark.parametrize("Q", QUEUES)
def test_pop_empty_raises(Q):
    with pytest.raises(IndexError):
        Q().pop()


def test_both_queues_agree_on_random_operations():
    rng = random.Random(1)
    a, b = HeapQueue(), SortedListQueue()
    for i in range(500):
        if len(a) and rng.random() < 0.4:
            assert a.pop() == b.pop()
        else:
            p = rng.randint(0, 20)
            a.push(p, i)
            b.push(p, i)
    while len(a):
        assert a.pop() == b.pop()
