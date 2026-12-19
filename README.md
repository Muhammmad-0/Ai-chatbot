# Rule-Based Customer Support Chatbot

A conversational support chatbot in pure Python (standard library only) with a polished web UI.
It is entirely rule-based: **no AI APIs, no machine learning, no training step, no models**.
Every answer comes from hand-written rules and classic data structures.

## Run

```bash
python3 server.py            # http://127.0.0.1:8000   (--port 9000 to change)
python3 -m unittest          # test suite (26 tests)
```
Python 3.8+. Nothing to install.

## What it understands

- **44 topics**: orders, tracking, delays, changes, cancellations, shipping (incl. international), returns, refunds,
  billing problems, payments, pricing, gift cards, rewards, subscriptions, passwords, account security, privacy,
  warranty, stock, product info, website problems, invoices, stores, business orders, contact, agents, complaints.
- **Small talk**: greetings, "how are you", "who are you / who made you", jokes, compliments, thanks, goodbyes,
  off-topic questions (politely redirected), "that's not helpful".
- **Natural wording**: slang (`u`, `pls`, `thx`), typos (`refnd`, `parcell`), word forms (`cancelled`, `deliveries`),
  contractions, and several phrasings per topic.
- **Two requests in one message**: "cancel my order and get a refund" gets both answers.
- **Conversation memory** (per chat session): your name, order number and email; the current topic; and its own
  last answer ("say that again").
- **Follow-ups that use context**: after a returns answer, "how long do I have?", "how much does that cost?",
  "can you explain more?" answer about returns. With no context it asks which topic you mean instead of guessing.
- **Offers and yes/no**: it may offer a related topic ("Want to know how refunds work?"); "yes" accepts, "no thanks" declines.
- **Empathy**: frustrated wording adds an apology; unmatched messages escalate to a human-agent suggestion after 3 misses.

## Architecture

```
chatbot/
  structures.py  Queue (linked list), Trie, edit_distance (DP)
  knowledge.py   Data only: intents, keywords, FAQ, follow-up details, offers, slang
  engine.py      Bot: extract memory -> normalise -> conversation rules -> FAQ -> follow-up -> intent match -> fallback
  session.py     ChatSession: validation + FIFO queue + per-user memory
server.py        HTTP server + JSON API + LRU session store
static/index.html  Responsive chat UI (no frameworks, no external assets)
tests/           Unit and HTTP integration tests
```

Request flow: `POST /api/chat` -> `ChatSession.submit` (validate, enqueue) -> `process` (dequeue in order) ->
`Bot.respond` -> JSON reply with category and quick-reply suggestions. Adding a topic means editing only `knowledge.py`.

## Data structures

| Concept | Where | Why |
|---|---|---|
| Queue (linked list, O(1), bounded) | `structures.Queue`, `ChatSession` | Messages are answered strictly first-in-first-out; the bound blocks flooding. |
| Hash maps | intent/FAQ tables, session memory, rotation counters, length buckets, LRU `OrderedDict` session store | O(1) average lookups. |
| Trie (nodes are hash maps) | `structures.Trie` | Finds every multi-word keyword in one pass; matched token spans let the engine tell whether two topics are separate requests. |
| Pattern matching | `Bot.respond` | Regex extraction (email, order no., name), exact and Jaccard FAQ matching, phrase scoring (words^2). |
| Dynamic programming | `structures.edit_distance` | Levenshtein typo correction, pruned by word length and first letter. |

## Edge cases handled

Empty/whitespace/non-string input, messages over 500 characters, emoji or symbol-only text, HTML/script text
(rendered with `textContent`), malformed or oversized JSON, invalid session ids, queue overflow (HTTP 429),
unknown routes, and concurrent requests per session (locked). Memory lives only in the server process for the
chat session and is wiped by Clear chat.
