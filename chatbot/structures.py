"""Hand-written data structures used by the chatbot (no external dependencies)."""


class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class Queue:
    """FIFO queue backed by a singly linked list. enqueue/dequeue are O(1)."""

    def __init__(self, maxsize=0):
        self._head = self._tail = None
        self._size = 0
        self.maxsize = maxsize  # 0 means unbounded

    def enqueue(self, value):
        if self.maxsize and self._size >= self.maxsize:
            raise OverflowError("queue is full")
        node = _Node(value)
        if self._tail:
            self._tail.next = node
        else:
            self._head = node
        self._tail = node
        self._size += 1

    def dequeue(self):
        if self._head is None:
            raise IndexError("dequeue from empty queue")
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return node.value

    def peek(self):
        if self._head is None:
            raise IndexError("peek from empty queue")
        return self._head.value

    def is_empty(self):
        return self._size == 0

    def __len__(self):
        return self._size

    def __iter__(self):
        node = self._head
        while node:
            yield node.value
            node = node.next


class Trie:
    """Token trie for multi-word keyword matching. Each node is a hash map
    (token -> child); payloads are stored under a reserved end marker."""

    _END = object()

    def __init__(self):
        self.root = {}

    def insert(self, tokens, payload):
        if not tokens:
            return
        node = self.root
        for token in tokens:
            node = node.setdefault(token, {})
        bucket = node.setdefault(self._END, [])
        if payload not in bucket:
            bucket.append(payload)

    def find_all(self, tokens):
        """Yield (start, end, payloads) for every phrase found in `tokens`.
        Cost is O(n * longest_phrase), independent of the number of keywords."""
        for start in range(len(tokens)):
            node = self.root
            for end in range(start, len(tokens)):
                node = node.get(tokens[end])
                if node is None:
                    break
                if self._END in node:
                    yield start, end + 1, node[self._END]


def edit_distance(a, b, limit):
    """Levenshtein distance (two-row DP). Returns limit + 1 once it is exceeded."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > limit:
            return limit + 1
        prev = cur
    return prev[-1]
