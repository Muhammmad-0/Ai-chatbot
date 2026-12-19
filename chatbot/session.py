"""Per-user chat session: validated input goes through a FIFO queue to the engine."""
import threading

from .engine import MAX_INPUT, new_state
from .structures import Queue


class ChatSession:
    QUEUE_LIMIT = 20

    def __init__(self, bot):
        self.bot = bot
        self._lock = threading.Lock()
        self.clear()

    def submit(self, text):
        """Validate and enqueue a message. Raises TypeError/ValueError/OverflowError."""
        if not isinstance(text, str):
            raise TypeError("message must be text")
        text = " ".join(text.split())
        if not text:
            raise ValueError("message is empty")
        if len(text) > MAX_INPUT:
            raise ValueError(f"message is longer than {MAX_INPUT} characters")
        self.queue.enqueue(text)

    def process(self):
        """Drain the queue in arrival order and return the replies."""
        replies = []
        while not self.queue.is_empty():
            replies.append(self.bot.respond(self.queue.dequeue(), self.state))
        return replies

    def send(self, text):
        with self._lock:
            self.submit(text)
            return self.process()

    def clear(self):
        with self._lock:
            self.queue = Queue(self.QUEUE_LIMIT)
            self.state = new_state()
