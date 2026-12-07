"""Two interchangeable priority queues for the searches.

Both hold (priority, item) pairs, pop the smallest priority first, and break
ties in insertion order, so both give the same results; they differ only in
speed. ``HeapQueue`` is the chosen structure; ``SortedListQueue`` is the
straightforward alternative compared against it in SPEC.md.

Invariants (both classes):
  * ``pop`` returns the entry with the smallest priority; among equal
    priorities, the one pushed first.
  * ``len(queue)`` is the number of entries pushed and not yet popped.
"""

import heapq
from bisect import insort
from itertools import count


class HeapQueue:
    """Binary-heap priority queue. push and pop are O(log n)."""

    def __init__(self):
        self._heap = []
        self._tie = count()

    def push(self, priority, item):
        heapq.heappush(self._heap, (priority, next(self._tie), item))

    def pop(self):
        """Remove and return (priority, item) with the smallest priority."""
        priority, _, item = heapq.heappop(self._heap)
        return priority, item

    def __len__(self):
        return len(self._heap)


class SortedListQueue:
    """Always-sorted list priority queue.

    push keeps the list sorted with ``insort`` (O(log n) to find the spot but
    O(n) to shift entries); pop takes the front and shifts the rest, O(n).
    """

    def __init__(self):
        self._items = []
        self._tie = count()

    def push(self, priority, item):
        insort(self._items, (priority, next(self._tie), item))

    def pop(self):
        """Remove and return (priority, item) with the smallest priority."""
        priority, _, item = self._items.pop(0)
        return priority, item

    def __len__(self):
        return len(self._items)
