import json
import threading
import unittest
import urllib.error
import urllib.request

from chatbot import Bot, ChatSession
from chatbot.engine import new_state, tokenize
from chatbot.structures import Queue, Trie, edit_distance
from server import make_server


class StructureTests(unittest.TestCase):
    def test_queue_is_fifo(self):
        q = Queue()
        for i in range(5):
            q.enqueue(i)
        self.assertEqual(len(q), 5)
        self.assertEqual(q.peek(), 0)
        self.assertEqual([q.dequeue() for _ in range(5)], [0, 1, 2, 3, 4])
        self.assertTrue(q.is_empty())
        q.enqueue("again")  # tail reset works after emptying
        self.assertEqual(list(q), ["again"])

    def test_queue_limits(self):
        q = Queue(maxsize=1)
        q.enqueue(1)
        with self.assertRaises(OverflowError):
            q.enqueue(2)
        q.dequeue()
        with self.assertRaises(IndexError):
            q.dequeue()
        with self.assertRaises(IndexError):
            q.peek()

    def test_trie_finds_overlapping_phrases(self):
        t = Trie()
        t.insert(["cancel"], "a")
        t.insert(["cancel", "my", "order"], "b")
        t.insert([], "ignored")
        found = {(s, e, tuple(p)) for s, e, p in t.find_all(["please", "cancel", "my", "order"])}
        self.assertEqual(found, {(1, 2, ("a",)), (1, 4, ("b",))})
        self.assertEqual(list(t.find_all(["nothing"])), [])

    def test_edit_distance(self):
        self.assertEqual(edit_distance("refund", "refund", 2), 0)
        self.assertEqual(edit_distance("refnd", "refund", 2), 1)
        self.assertEqual(edit_distance("kitten", "sitting", 5), 3)
        self.assertGreater(edit_distance("abc", "abcdefgh", 2), 2)


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = Bot()

    def ask(self, text, state=None):
        return self.bot.respond(text, state if state is not None else new_state())

    def chat(self, *messages):
        state = new_state()
        return [self.bot.respond(m, state) for m in messages], state

    def test_tokenize(self):
        self.assertEqual(tokenize("Where's my ORDER?!"), ["wheres", "my", "order"])

    def test_realistic_questions(self):
        cases = {
            "Hello!": "greeting", "good morning": "greeting", "ok bye": "farewell", "thanks a lot": "thanks",
            "how are you": "how_are_you", "who are you": "who_are_you", "are you a robot": "who_are_you",
            "who made you": "creator", "you are awesome": "compliment", "tell me a joke": "joke",
            "that is not helpful": "not_helpful", "what is the weather": "offtopic", "what can you do": "help",
            "are you open on saturday": "hours", "what are your business hours": "hours",
            "where's my package": "order_tracking", "i lost my tracking number": "order_tracking",
            "my order is late": "order_delayed", "it never arrived": "order_delayed",
            "i have a problem with my order": "order_help", "i want to cancel": "order_cancel",
            "can i cancelled my order": "order_cancel", "i entered the wrong address": "order_change",
            "when will my delivery arrive": "shipping", "do you ship to canada": "international_shipping",
            "how do i send back an item": "returns", "can i exchange this": "returns",
            "when will i get my money back": "refund", "i was charged twice": "billing_issue",
            "do you accept paypal": "payment", "payment failed": "payment", "is there a promo code": "pricing",
            "how much does it cost": "pricing", "i forgot my password": "password_reset", "cant login": "password_reset",
            "i want to delete my account": "account", "someone hacked my account": "account_security",
            "what happens to my personal data": "privacy", "how do i earn rewards points": "loyalty",
            "i want to unsubscribe from emails": "subscription", "is the blue one in stock": "stock",
            "what size should i get": "product_info", "does it have a warranty": "warranty",
            "the website keeps crashing": "website_issue", "i need an invoice": "receipt",
            "do you have a store": "store_locations", "i want to buy in bulk": "business",
            "what is your phone number": "contact", "i want to speak to a real person": "human_agent",
            "my order arrived damaged": "complaint", "wrong item received": "complaint",
            "do you offer gift cards": "faq", "is my payment information secure": "faq"}
        for text, intent in cases.items():
            self.assertEqual(self.ask(text).intent, intent, text)

    def test_slang_typos_and_suffixes(self):
        self.assertEqual(self.bot.correct("refnd"), "refund")
        self.assertIn(self.bot.correct("shiping"), ("ship", "shipping"))
        self.assertEqual(self.bot.correct("cancelled"), "cancelled")
        self.assertEqual(self.bot.correct("shipped"), "ship")
        self.assertEqual(self.bot.correct("deliveries"), "delivery")
        self.assertEqual(self.bot.correct("most"), "most")  # first-letter rule blocks "cost"
        for text, intent in {"pls i want a refnd": "refund", "wheres my parcell": "order_tracking",
                             "thx": "thanks", "u guys deliverd it late": "order_delayed"}.items():
            self.assertEqual(self.ask(text).intent, intent, text)

    def test_faq_exact_and_fuzzy(self):
        exact = self.ask("What is your return policy?")
        self.assertEqual((exact.intent, exact.category), ("faq", "Returns & Refunds"))
        self.assertIn("30 days", exact.text)
        self.assertIn("3-5 business days", self.ask("how long is shipping going to take").text)

    def test_multiple_requests_in_one_message(self):
        reply = self.ask("i want to cancel my order and get a refund")
        self.assertIn("cancelled until they ship", reply.text)
        self.assertIn("Refunds go back", reply.text)
        self.assertEqual(self.ask("hi i need a refund").intent, "refund")  # small talk never dilutes a topic

    def test_remembers_name_order_and_email(self):
        replies, state = self.chat("my name is sam", "hello", "order number 48213", "where is my order",
                                   "my email is sam@example.com", "talk to an agent", "who am i")
        self.assertIn("Nice to meet you, Sam", replies[0].text)
        self.assertIn("Sam", replies[1].text)
        self.assertEqual(state["order"], "48213")
        self.assertIn("48213", replies[2].text)
        self.assertEqual(state["email"], "sam@example.com")
        self.assertIn("sam@example.com", replies[5].text)
        self.assertIn("Sam", replies[6].text)
        self.assertEqual(self.ask("who am i").intent, "my_name")
        self.assertIn("don't know your name", self.ask("what is my name").text)

    def test_name_and_question_in_one_message(self):
        reply = self.ask("my name is Maya and I need a refund")
        self.assertTrue(reply.text.startswith("Nice to meet you, Maya."))
        self.assertEqual(reply.intent, "refund")

    def test_follow_up_questions_use_context(self):
        replies, _ = self.chat("what is your return policy", "how long do i have", "how much does that cost",
                               "can you explain more", "what about refunds", "how long does it take")
        self.assertEqual([r.intent for r in replies[1:]], ["followup"] * 3 + ["refund", "followup"])
        self.assertIn("30 days", replies[1].text)
        self.assertIn("free", replies[2].text)
        self.assertIn("5-7 business days", replies[5].text)
        self.assertEqual(self.ask("how long does it take").intent, "clarify")  # no context: ask, do not guess

    def test_yes_no_answer_the_bots_own_offer(self):
        replies, state = self.chat("i want to return something", "yes")
        self.assertIn("Want to know how refunds work", replies[0].text)
        self.assertEqual(replies[1].intent, "refund")
        replies, _ = self.chat("i want to return something", "no thanks")
        self.assertEqual(replies[1].intent, "negate")
        self.assertEqual(self.ask("yes").intent, "affirm")
        self.assertEqual(self.ask("no my order is late").intent, "order_delayed")  # "no" + content is not a refusal
        self.assertEqual(self.ask("ok thanks").intent, "thanks")

    def test_offer_is_not_repeated_back_to_back(self):
        replies, _ = self.chat("where is my package", "where is my package")
        self.assertIn("longer than expected", replies[0].text)
        self.assertNotIn("longer than expected", replies[1].text)

    def test_late_parcel_gets_one_focused_answer(self):
        reply = self.ask("i'm so annoyed my parcel is late")
        self.assertEqual(reply.intent, "order_delayed")
        self.assertEqual(reply.text.count("\n\n"), 1)  # empathy line + one answer, no second topic
        replies, _ = self.chat("my parcel is late", "can you explain more", "how long will that take")
        self.assertEqual([r.intent for r in replies[1:]], ["followup", "followup"])

    def test_empathy_and_repeat(self):
        reply = self.ask("this is ridiculous where is my package")
        self.assertTrue(reply.text.startswith("I'm sorry this has been frustrating."))
        self.assertEqual(self.ask("i am so frustrated").intent, "complaint")
        replies, _ = self.chat("hello", "what are your hours", "say that again")
        self.assertEqual(replies[2].text, replies[1].text)
        self.assertIn("nothing to repeat", self.ask("repeat").text)

    def test_fallback_and_escalation(self):
        state = new_state()
        first, second, third = (self.ask("blorp florp", state) for _ in range(3))
        self.assertEqual(first.intent, "fallback")
        self.assertNotEqual(first.text, second.text)
        self.assertIn("human agent", third.text)
        self.assertNotEqual(self.ask("hello", state).intent, "fallback")
        self.assertEqual(state["misses"], 0)

    def test_every_suggestion_chip_gets_a_real_answer(self):
        from chatbot.knowledge import INTENTS, DEFAULT_SUGGESTIONS
        chips = set(DEFAULT_SUGGESTIONS)
        for spec in INTENTS.values():
            chips.update(spec["suggestions"])
        for chip in chips:
            self.assertNotEqual(self.ask(chip).intent, "fallback", chip)

    def test_odd_input(self):
        for text in ("", "   ", "???", "\U0001F600\U0001F600", "12345", "a" * 5000, "<script>alert(1)</script>", "DROP TABLE; --"):
            self.assertEqual(self.ask(text).intent, "fallback", repr(text))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.session = ChatSession(Bot())

    def test_fifo_processing_order(self):
        self.session.submit("hello")
        self.session.submit("where is my order")
        self.session.submit("bye")
        self.assertEqual([r.intent for r in self.session.process()], ["greeting", "order_tracking", "farewell"])
        self.assertEqual(self.session.process(), [])

    def test_memory_persists_across_messages_in_a_session(self):
        self.session.send("my name is Ana")
        self.assertIn("Ana", self.session.send("who am i")[0].text)

    def test_validation(self):
        for bad, exc in ((None, TypeError), (42, TypeError), ("", ValueError), (" \n\t ", ValueError), ("x" * 501, ValueError)):
            with self.assertRaises(exc):
                self.session.submit(bad)
        for _ in range(ChatSession.QUEUE_LIMIT):
            self.session.submit("hi")
        with self.assertRaises(OverflowError):
            self.session.submit("hi")

    def test_clear_resets_memory_and_queue(self):
        self.session.send("my name is Ana")
        self.session.submit("hi")
        self.session.clear()
        self.assertTrue(self.session.queue.is_empty())
        self.assertIsNone(self.session.state["name"])


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = make_server("127.0.0.1", 0)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def call(self, path, payload=None, raw=None):
        data = raw if raw is not None else (None if payload is None else json.dumps(payload).encode())
        req = urllib.request.Request(self.base + path, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as res:
                return res.status, res.read()
        except urllib.error.HTTPError as err:
            return err.code, err.read()

    def test_page_and_welcome(self):
        status, body = self.call("/")
        self.assertEqual(status, 200)
        self.assertIn(b"Support Assistant", body)
        status, body = self.call("/api/welcome")
        self.assertEqual(json.loads(body)["intent"], "welcome")
        self.assertEqual(self.call("/nope")[0], 404)

    def test_chat_and_clear(self):
        status, body = self.call("/api/chat", {"session": "test-session-1", "message": "where is my order"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["replies"][0]["intent"], "order_tracking")
        self.assertEqual(self.call("/api/clear", {"session": "test-session-1"})[0], 200)

    def test_bad_requests(self):
        self.assertEqual(self.call("/api/chat", {"session": "short", "message": "hi"})[0], 400)
        self.assertEqual(self.call("/api/chat", {"session": "test-session-2", "message": ""})[0], 400)
        self.assertEqual(self.call("/api/chat", {"session": "test-session-2", "message": 7})[0], 400)
        self.assertEqual(self.call("/api/chat", raw=b"{not json")[0], 400)
        self.assertEqual(self.call("/api/chat", raw=b"[1,2]")[0], 400)
        self.assertEqual(self.call("/api/chat", raw=b"x" * 5000)[0], 413)
        self.assertEqual(self.call("/api/other", {"session": "test-session-2"})[0], 404)


if __name__ == "__main__":
    unittest.main()
