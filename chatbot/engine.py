"""Rule engine: normalisation, typo/suffix handling, conversation memory, FAQ and intent matching.
Pure hand-written rules plus classic data structures; there is no training and no model."""
import re
from collections import namedtuple

from . import knowledge as K
from .structures import Trie, edit_distance

Reply = namedtuple("Reply", "text category intent suggestions")

MAX_INPUT = 500
FAQ_THRESHOLD = 0.6
_WORD = re.compile(r"[a-z0-9]+")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_ORDER = re.compile(r"(?:\border\s*(?:number|no\.?|num|id)?\s*(?:is\s*)?#?|#)\s*([a-z]{0,3}\d{4,10})\b", re.I)
_NAME = re.compile(r"\b(?:my name is|my name's|call me|i am called)\s+([a-z][a-z-]{1,19})\b", re.I)


def tokenize(text):
    """Lowercase and split into alphanumeric tokens; apostrophes are dropped (don't -> dont)."""
    return _WORD.findall(text.lower().replace("'", "").replace("\u2019", ""))


def new_state():
    return {"rotation": {}, "misses": 0, "name": None, "order": None, "email": None, "order_said": None,
            "last_intent": None, "last_text": None, "offer": None, "offered_last": False, "turns": 0}


class Bot:
    def __init__(self):
        self.trie = Trie()
        self.order = {name: i for i, name in enumerate(K.INTENTS)}
        self.faq = {}  # normalised question -> (category, answer, content tokens, context intent)
        vocab = set(K.NEGATIVE) | K.AFFIRM | K.NEGATE
        for words in K.FOLLOW_WORDS.values():
            vocab.update(words)
        for name, spec in K.INTENTS.items():
            for phrase in spec["keywords"]:
                tokens = tokenize(phrase)
                self.trie.insert(tokens, name)
                vocab.update(tokens)
        for question, (category, answer, context) in K.FAQ.items():
            tokens = tokenize(question)
            content = frozenset(t for t in tokens if t not in K.STOPWORDS)
            self.faq[" ".join(tokens)] = (category, answer, content, context)
            vocab.update(content)
        self.vocab = vocab - K.STOPWORDS
        self._by_length = {}  # hash map: word length -> words, prunes the typo search
        for word in self.vocab:
            self._by_length.setdefault(len(word), []).append(word)

    # ---------- normalisation ----------
    def welcome(self):
        return Reply(K.WELCOME, "General", "welcome", K.DEFAULT_SUGGESTIONS)

    def _stem(self, token):
        """Strip common suffixes (orders, cancelled, shipped, refunding) back to a known word."""
        candidates = []
        if token.endswith("ies"):
            candidates.append(token[:-3] + "y")
        if token.endswith("es"):
            candidates.append(token[:-2])
        if token.endswith("s"):
            candidates.append(token[:-1])
        for suffix in ("ed", "ing"):
            if token.endswith(suffix):
                base = token[:-len(suffix)]
                candidates += [base, base + "e"]
                if len(base) > 2 and base[-1] == base[-2]:
                    candidates.append(base[:-1])
        return next((c for c in candidates if c in self.vocab), None)

    def correct(self, token):
        """Map a token to a known keyword: suffix stripping first, then edit distance (same first letter)."""
        if token in self.vocab or token in K.STOPWORDS or len(token) < 4 or token.isdigit():
            return token
        stem = self._stem(token)
        if stem:
            return stem
        limit = 1 if len(token) < 8 else 2
        best = None
        for length in range(len(token) - limit, len(token) + limit + 1):
            for word in self._by_length.get(length, ()):
                if word[0] != token[0]:
                    continue
                d = edit_distance(token, word, limit)
                if d <= limit and (best is None or (d, word) < best):
                    best = (d, word)
        return best[1] if best else token

    def _words(self, text):
        out = []
        for token in tokenize(text):
            out.extend(self.correct(w) for w in K.SLANG.get(token, token).split())
        return out

    # ---------- memory extraction ----------
    def _prepare(self, text, state):
        """Pull an email, order number and name out of the message, remember them, strip them from the text."""
        text = text[:MAX_INPUT].replace("\u2019", "'")
        notes = []
        m = _EMAIL.search(text)
        if m:
            email = m.group(0).lower()
            if state["email"] != email:
                state["email"] = email
                notes.append(f"I've noted {email} as your contact email for this chat.")
            text = _EMAIL.sub(" ", text)
        m = _ORDER.search(text)
        if m:
            order = m.group(1).upper()
            if state["order"] != order:
                state["order"], state["order_said"] = order, order
                notes.append(f"I've noted order #{order} for this chat.")
            text = _ORDER.sub(" ", text)
        m = _NAME.search(text)
        if m:
            name = m.group(1).lower()
            if name not in K.STOPWORDS and name not in self.vocab and name not in {"later", "back", "again"}:
                if state["name"] != name.title():
                    state["name"] = name.title()
                    notes.append(f"Nice to meet you, {state['name']}.")
                text = _NAME.sub(" ", text)
        return text, notes

    # ---------- main entry ----------
    def respond(self, text, state):
        text, notes = self._prepare(text, state)
        tokens = self._words(text)
        has_content = any(t not in K.STOPWORDS for t in tokens)
        if not tokens or (notes and not has_content):
            return self._ack(notes, state) if notes else self._fallback(state, K.EMPTY_INPUT)

        if self._is_negation(tokens):
            state["offer"] = None
            return self._build(state, self._rotate("no_problem", K.NO_PROBLEM, state), "General", "negate", (), tokens, notes)
        if self._is_affirmation(tokens):
            if state["offer"]:
                return self._intent_reply([state["offer"]], state, tokens, notes, allow_offer=False)
            return self._build(state, K.AFFIRM_NO_OFFER, "General", "affirm", K.DEFAULT_SUGGESTIONS, tokens, notes)

        entry = self.faq.get(" ".join(tokens))
        if entry:
            return self._faq_reply(entry, state, tokens, notes)

        scores, spans = self._scores(tokens)
        top = max(scores, key=lambda n: (scores[n], -self.order[n])) if scores else None
        ftype = self._followup_type(tokens)
        if ftype and set(tokens) & K.REFERENCES and (top is None or top in K.FOLLOW_GENERIC or top == state["last_intent"]):
            reply = self._followup_reply(ftype, state, tokens, notes)
            if reply:
                return reply
            # "how long does it take?" with nothing to refer back to: ask instead of guessing
            if top is None:
                return self._build(state, K.CLARIFY, "General", "clarify", K.DEFAULT_SUGGESTIONS, tokens, notes)
        entry = self._fuzzy_faq(tokens)
        if entry:
            return self._faq_reply(entry, state, tokens, notes)
        if scores:
            return self._intent_reply(self._select(scores, spans), state, tokens, notes)
        if set(tokens) & K.NEGATIVE:
            return self._intent_reply(["complaint"], state, tokens, notes)
        if ftype:
            reply = self._followup_reply(ftype, state, tokens, notes)
            if reply:
                return reply
        return self._ack(notes, state) if notes else self._fallback(state)

    # ---------- matching ----------
    def _scores(self, tokens):
        """Score every intent via the trie; also record which token spans each intent matched."""
        scores, spans = {}, {}
        for start, end, names in self.trie.find_all(tokens):
            for name in names:  # longer phrases weigh quadratically more
                scores[name] = scores.get(name, 0) + (end - start) ** 2
                spans.setdefault(name, []).append((start, end))
        return scores, spans

    def _select(self, scores, spans):
        """Best topical intent, plus a second topic if it matched different words (two requests in one message).
        Small-talk is only used when nothing topical matched."""
        ranked = sorted(scores, key=lambda n: (-scores[n], self.order[n]))
        pool = [n for n in ranked if n not in K.GENERIC] or ranked
        first = pool[0]
        for other in pool[1:]:
            if not any(a < d and c < b for a, b in spans[first] for c, d in spans[other]):  # no shared words
                return [first, other]
        return [first]

    def _fuzzy_faq(self, tokens):
        content = frozenset(t for t in tokens if t not in K.STOPWORDS)
        best, best_score = None, FAQ_THRESHOLD
        for entry in self.faq.values():
            union = len(content | entry[2])
            score = len(content & entry[2]) / union if union else 0
            if score >= best_score:
                best, best_score = entry, score
        return best

    @staticmethod
    def _followup_type(tokens):
        words = set(tokens)
        for ftype in ("more", "time", "cost", "how"):  # order matters: "how long" is a time question
            if words & set(K.FOLLOW_WORDS[ftype]):
                return ftype
        return None

    @staticmethod
    def _is_negation(tokens):
        words = set(tokens)
        return words <= K.NEGATE and bool(words & {"no", "nope", "nah", "never", "not"})

    @staticmethod
    def _is_affirmation(tokens):
        words = set(tokens)
        return words <= (K.AFFIRM | K.AFFIRM_FILLER) and bool(words & K.AFFIRM)

    # ---------- reply construction ----------
    @staticmethod
    def _rotate(key, responses, state):
        i = state["rotation"].get(key, 0)
        state["rotation"][key] = i + 1
        return responses[i % len(responses)]

    def _text(self, name, state):
        spec = K.INTENTS[name]
        if name == "repeat":
            return state["last_text"] or K.NOTHING_TO_REPEAT
        if name == "my_name":
            return f"Your name is {state['name']}." if state["name"] else K.NAME_UNKNOWN
        text = self._rotate(name, spec["responses"], state)
        if state["name"] and name in ("greeting", "farewell", "thanks"):
            text = text.replace("!", f", {state['name']}!", 1)
        if name in K.ORDER_INTENTS and state["order"] and state["order_said"] != state["order"]:
            text += f" I've got order #{state['order']} noted for this chat; quote it if you contact an agent."
            state["order_said"] = state["order"]
        if name == "human_agent" and state["email"]:
            text += f" We have {state['email']} noted as your contact address."
        return text

    def _intent_reply(self, names, state, tokens, notes, allow_offer=True):
        spec = K.INTENTS[names[0]]
        text = "\n\n".join(self._text(n, state) for n in names)
        offer = spec["offer"] if len(names) == 1 and allow_offer else None
        track = names[0] if names[0] not in K.GENERIC else None
        return self._build(state, text, spec["category"], names[0], spec["suggestions"], tokens, notes,
                           track=track, offer=offer, keep_last=names[0] == "repeat")

    def _faq_reply(self, entry, state, tokens, notes):
        category, answer, _, context = entry
        return self._build(state, answer, category, "faq", K.INTENTS[context]["suggestions"] or K.DEFAULT_SUGGESTIONS,
                           tokens, notes, track=context)

    def _followup_reply(self, ftype, state, tokens, notes):
        last = state["last_intent"]
        spec = K.INTENTS.get(last)
        text = spec["details"].get(ftype) if spec else None
        if not text and spec and ftype == "more":
            text = K.NO_MORE
        if not text:
            return None
        return self._build(state, text, spec["category"], "followup", spec["suggestions"], tokens, notes, track=last)

    def _ack(self, notes, state):
        follow = K.NOTE_ORDER_FOLLOW if any("order #" in n for n in notes) else K.NOTE_ONLY
        return self._build(state, " ".join(notes) + " " + follow, "General", "note", K.DEFAULT_SUGGESTIONS, ())

    def _fallback(self, state, message=None):
        state["misses"] += 1
        text = K.ESCALATION if state["misses"] >= 3 else (message or self._rotate("fallback", K.FALLBACKS, state))
        last = K.INTENTS.get(state["last_intent"])
        chips = (last and last["suggestions"]) or K.DEFAULT_SUGGESTIONS
        return self._build(state, text, "Fallback", "fallback", chips, (), (), fallback=True)

    def _build(self, state, text, category, intent, suggestions, tokens, notes=(), track=None, offer=None,
               keep_last=False, fallback=False):
        prefix = list(notes)
        if intent not in K.CALM and set(tokens) & K.NEGATIVE:
            prefix.append(self._rotate("empathy", K.EMPATHY, state))
        if offer and not state["offered_last"]:
            text += "\n\n" + offer[0]
            state["offer"], state["offered_last"] = offer[1], True
        else:
            state["offer"], state["offered_last"] = None, False
        if track:
            state["last_intent"] = track
        if not fallback:
            state["misses"] = 0
        state["turns"] += 1
        full = (" ".join(prefix) + "\n\n" if prefix else "") + text
        if not keep_last:
            state["last_text"] = full
        return Reply(full, category, intent, tuple(suggestions))
