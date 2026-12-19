"""Static rule data: intents (keyword rules), FAQ, follow-up details and canned messages.
Everything here is hand-written; the engine contains no learned or generated behaviour."""

STOPWORDS = frozenset(
    "a an the is are am was were be been to of for in on at it its my me i im you your we our us "
    "can could would should do does did will with and or but how what when where why who which "
    "please want need like get have has there this that these those just about tell know any "
    "some also if so from by as into here now".split()
)
REFERENCES = frozenset("that it this those them one there".split())
NEGATIVE = frozenset("angry furious ridiculous useless terrible awful worst hate unacceptable frustrated "
                     "frustrating annoyed annoying disappointed horrible pathetic scam fed".split())
SLANG = {"u": "you", "ur": "your", "r": "are", "pls": "please", "plz": "please", "thx": "thanks",
         "ty": "thanks", "tnx": "thanks", "msg": "message", "acc": "account", "wanna": "want",
         "idk": "dont know", "cya": "see you", "abt": "about", "gonna": "going", "gotta": "have"}
AFFIRM = frozenset("yes yeah yep yup sure ok okay correct right definitely absolutely".split())
AFFIRM_FILLER = frozenset("please do go ahead that it i would like to sounds good great".split())
NEGATE = frozenset("no nope nah not now never mind im fine good all set its thanks thank you".split())

DEFAULT_SUGGESTIONS = ("Track my order", "Return policy", "Shipping times", "Talk to an agent")
WELCOME = ("Hi, I'm the Support Assistant. I can help with orders, shipping, returns, payments and your "
           "account, and I remember what we've talked about. What do you need?")
FALLBACKS = (
    "I didn't quite catch that. I can help with orders, shipping, returns, payments or your account. Could you rephrase?",
    "I'm not sure I understand. Try a short question such as \"where is my order?\" or pick a topic below.",
)
ESCALATION = ("I'm still not finding the right answer. I can connect you with a human agent "
              "(just say \"talk to an agent\") or you can email support@example.com.")
EMPTY_INPUT = "I couldn't read any words in that message. Try typing your question in plain text."
EMPATHY = ("I'm sorry this has been frustrating.", "I understand, and I'm sorry for the trouble.")
NO_PROBLEM = ("No problem. Anything else I can help with?", "Okay! Just ask if you need anything else.")
AFFIRM_NO_OFFER = "Great. What would you like help with?"
NOTHING_TO_REPEAT = "There's nothing to repeat yet. Ask me something first."
NAME_UNKNOWN = "I don't know your name yet. Tell me with \"my name is ...\" and I'll remember it for this chat."
CLARIFY = ("I'm not sure what you're referring to. Tell me the topic (for example an order, a return or a payment) "
           "and I'll answer that.")
NO_MORE = ("That's everything I have on this topic. For anything specific, ask me directly or email "
           "support@example.com.")
NOTE_ONLY = "What would you like help with?"
NOTE_ORDER_FOLLOW = "You can look it up under Account > Orders, or quote it when you contact an agent."

GENERIC = frozenset("greeting farewell thanks how_are_you who_are_you creator compliment joke offtopic "
                    "not_helpful help order_help repeat my_name".split())  # never combined with a topical answer
FOLLOW_GENERIC = frozenset({"pricing", "help", "order_help", "hours"})      # follow-ups beat these
CALM = frozenset("complaint not_helpful farewell thanks compliment human_agent".split())  # no empathy prefix
ORDER_INTENTS = frozenset("order_tracking order_delayed order_cancel order_change complaint returns refund".split())
FOLLOW_WORDS = {"more": ("more", "elaborate", "explain", "details", "detail"),
                "time": ("long", "days", "soon", "fast", "quick", "quickly", "time", "when"),
                "cost": ("cost", "free", "fee", "fees", "price", "much", "pay", "charge"),
                "how": ("how", "steps", "process", "where")}


def I(category, keywords, responses, suggestions=(), offer=None, details=None):
    return {"category": category, "keywords": keywords, "responses": responses,
            "suggestions": suggestions, "offer": offer, "details": details or {}}


# Intent order matters: it breaks score ties.
INTENTS = {
    "greeting": I("General", ["hello", "hi", "hey", "hiya", "howdy", "good morning", "good afternoon",
                              "good evening", "greetings", "yo"],
                  ["Hello! How can I help you today?", "Hi there! What can I do for you?",
                   "Hey! Ask me about orders, returns, payments or your account."], DEFAULT_SUGGESTIONS),
    "farewell": I("General", ["bye", "goodbye", "see you", "talk later", "thats all", "nothing else", "good night", "take care"],
                  ["Goodbye! Come back any time you need help."]),
    "thanks": I("General", ["thanks", "thank you", "appreciate it", "cheers", "much appreciated"],
                ["You're welcome! Anything else I can help with?", "Happy to help. Let me know if there's more."]),
    "how_are_you": I("Chat", ["how are you", "how are you doing", "hows it going", "whats up", "how do you do", "how is your day"],
                     ["I'm doing well, thanks for asking! How can I help you today?",
                      "All good here. What can I help you with?"]),
    "who_are_you": I("Chat", ["who are you", "what are you", "your name", "are you a bot", "are you human",
                              "are you real", "are you ai", "are you a robot", "introduce yourself"],
                     ["I'm the Support Assistant, a rule-based chatbot. I follow hand-written rules instead of a "
                      "language model, so I stick to support topics: orders, shipping, returns, payments and accounts."],
                     DEFAULT_SUGGESTIONS),
    "creator": I("Chat", ["who made you", "who created you", "who built you", "who programmed you", "how do you work"],
                 ["I'm a rule-based Python project built from classic data structures: a queue, a trie, hash maps and "
                  "edit-distance typo matching. No external AI service is involved."]),
    "compliment": I("Chat", ["good bot", "great job", "well done", "youre great", "youre helpful", "love you", "awesome",
                             "amazing", "perfect", "brilliant", "nice one", "youre the best"],
                    ["Thank you, that's kind! Anything else I can help with?"]),
    "joke": I("Chat", ["joke", "funny", "make me laugh", "tell me something funny"],
              ["Why did the package go to therapy? It had too many delivery issues. Can I help with a real one?",
               "I'd tell a joke about returns, but you'd just send it back."]),
    "not_helpful": I("Chat", ["not helpful", "useless", "wrong answer", "not what i asked", "you dont understand",
                              "thats wrong", "that doesnt help", "no help", "stupid bot"],
                     ["Sorry I missed the mark. Try rephrasing with a few key words, or I can point you to a human agent."],
                     ("Talk to an agent", "Track my order")),
    "offtopic": I("Chat", ["weather", "what time is it", "news", "sports", "movie", "movies", "music", "recipe",
                           "capital of", "homework", "football", "stock market", "horoscope"],
                  ["That's outside what I can help with. I'm built for support questions about orders, shipping, "
                   "returns, payments and accounts."], DEFAULT_SUGGESTIONS),
    "repeat": I("Chat", ["repeat", "say that again", "what did you say", "come again", "pardon", "say again"], [""]),
    "my_name": I("Chat", ["my name", "what is my name", "do you know my name", "who am i", "remember my name"], [""]),
    "help": I("General", ["help", "what can you do", "options", "menu", "assist", "support", "what can i ask", "capabilities"],
              ["I can answer questions about orders and tracking, shipping, returns and refunds, payments, pricing, "
               "your account and more. Pick a topic or just ask in your own words."], DEFAULT_SUGGESTIONS),
    "hours": I("General", ["hours", "opening hours", "business hours", "working hours", "support hours", "opening times",
                           "are you open", "when are you open", "closing time", "open on"],
               ["Our support team is available Monday to Friday, 9:00 to 18:00, and Saturday 10:00 to 14:00. "
                "This assistant is online 24/7."], ("Talk to an agent", "Contact details")),
    "order_help": I("Orders", ["my order", "orders", "order", "order problem", "order issue", "problem with my order",
                               "issue with my order", "help with my order", "question about my order"],
                    ["Happy to help with your order. Is it about tracking, a delay, changing or cancelling it, "
                     "or a damaged item?"],
                    ("Track my order", "My order is late", "Cancel my order", "Item arrived damaged")),
    "order_tracking": I("Orders", ["track", "tracking", "track order", "track my order", "order status", "where is my order",
                                   "wheres my order", "tracking number", "parcel", "package", "shipment status", "where is my package",
                                   "locate my order", "check my order"],
                        ["You can track an order under Account > Orders using your order number. "
                         "The tracking link is also in your shipping confirmation email."],
                        ("Shipping times", "Cancel my order"),
                        ("Has it been taking longer than expected?", "order_delayed"),
                        {"more": "Tracking updates can take up to 24 hours after dispatch. Carriers show in transit, out for delivery and delivered.",
                         "time": "Tracking appears within 24 hours of dispatch, and standard delivery then takes 3-5 business days.",
                         "cost": "Tracking is free on every order.",
                         "how": "Open Account > Orders, select the order, then choose Track."}),
    "order_delayed": I("Orders", ["late", "delayed", "delay", "not received", "havent received", "hasnt arrived", "never arrived",
                                  "taking too long", "still waiting", "missing order", "lost package", "didnt arrive", "overdue",
                                  "my order is late", "where is it", "is late", "are late", "arrived late", "is delayed",
                                  "parcel is late", "package is late", "order is late", "still not here"],
                       ["Sorry about the wait. If your order is more than 7 business days past its estimated date, "
                        "email support@example.com with your order number and we'll investigate or reship it."],
                       ("Track my order", "Talk to an agent"), None,
                       {"more": "Delays are usually caused by carrier backlogs or customs. Tracking shows the latest scan.",
                        "time": "Most delayed orders arrive within 2-3 extra business days. After 7 days we reship or refund.",
                        "cost": "Reshipping a lost order is free.",
                        "how": "Check Account > Orders > Track first, then email support@example.com with your order number."}),
    "order_cancel": I("Orders", ["cancel", "cancelled", "canceled", "cancellation", "cancel order", "cancel my order", "stop my order"],
                      ["Orders can be cancelled until they ship. Open Account > Orders, choose the order and select Cancel. "
                       "If it already shipped, you can return it instead."],
                      ("Return policy", "Refund status"),
                      ("Want to know how returns work if it has already shipped?", "returns"),
                      {"more": "Cancelled orders are refunded in full to the original payment method.",
                       "time": "Cancelling is instant before dispatch; the refund follows in 3-5 business days.",
                       "cost": "Cancelling is free.", "how": "Account > Orders > choose the order > Cancel."}),
    "order_change": I("Orders", ["change my order", "modify order", "edit order", "change address", "change shipping address",
                                 "update address", "wrong address", "wrong size", "change size", "change item", "add item to order"],
                      ["Orders can be edited (address, size, quantity) until they ship: Account > Orders > Edit. "
                       "After dispatch, the quickest fix is to return and reorder."], ("Cancel my order", "Return policy")),
    "shipping": I("Shipping", ["shipping", "ship", "delivery", "deliver", "delivered", "arrive", "delivery time", "shipping cost",
                               "shipping fee", "shipping price", "how much is shipping", "express", "next day", "free shipping",
                               "how long will it take", "carrier", "courier"],
                  ["Standard shipping takes 3-5 business days (free over $50). Express takes 1-2 business days for $12."],
                  ("Track my order", "International shipping"),
                  ("Do you need international shipping info too?", "international_shipping"),
                  {"more": "Orders placed before 14:00 ship the same business day. Weekends and holidays don't count as business days.",
                   "time": "Standard takes 3-5 business days and express 1-2, counted from dispatch.",
                   "cost": "Standard is free over $50 (otherwise $5). Express is $12.",
                   "how": "Choose standard or express at checkout under Delivery."}),
    "international_shipping": I("Shipping", ["international", "internationally", "overseas", "abroad", "customs", "duty", "duties",
                                             "outside the us", "other countries", "ship to canada", "ship to uk", "ship to europe",
                                             "ship to australia", "international shipping"],
                                ["We ship to over 40 countries in 7-14 business days. Customs duties and import taxes "
                                 "are set by your country and paid on delivery."], ("Shipping times", "Track my order")),
    "returns": I("Returns & Refunds", ["return", "returns", "return policy", "send back", "exchange", "swap", "give back", "return label"],
                 ["You can return unused items within 30 days of delivery. Start a return under Account > Orders and print the prepaid label."],
                 ("Refund status", "Talk to an agent"),
                 ("Want to know how refunds work after that?", "refund"),
                 {"more": "Items must be unused and in original packaging. Final-sale items can't be returned.",
                  "time": "You have 30 days from delivery to start a return.",
                  "cost": "Returns are free with the prepaid label, and exchanges ship free too.",
                  "how": "Account > Orders > Return item, pick a reason, print the label and drop the parcel at any carrier point."}),
    "refund": I("Returns & Refunds", ["refund", "refunds", "money back", "refund status", "reimburse", "reimbursement", "get my money",
                                      "credit back", "refunded"],
                ["Refunds go back to your original payment method within 5-7 business days after we receive the returned item."],
                ("Return policy", "Talk to an agent"), None,
                {"more": "Gift card purchases are refunded as store credit. Original shipping is only refunded for faulty items.",
                 "time": "5-7 business days after we receive the item; your bank may add 2-3 days.",
                 "cost": "Refunds are free of charge.",
                 "how": "Refunds start automatically once your return arrives; there's no form to fill in."}),
    "billing_issue": I("Billing", ["charged twice", "double charged", "wrong charge", "unauthorized charge", "overcharged",
                                   "duplicate charge", "charged too much", "unknown charge", "dispute", "chargeback"],
                       ["I'm sorry about the billing problem. Email support@example.com with your order number and the "
                        "charge date and we'll review it within one business day. Pending bank holds usually drop within 3 days."],
                       ("Talk to an agent", "Refund status")),
    "payment": I("Billing", ["payment", "pay", "credit card", "debit card", "paypal", "billing", "charged", "payment methods",
                             "payment failed", "card declined", "apple pay", "google pay", "bank transfer", "installments"],
                 ["We accept Visa, Mastercard, American Express and PayPal. If a payment failed, check your card details "
                  "or try another method. Still stuck? Ask for an agent."],
                 ("Pricing and discounts", "Talk to an agent"), None,
                 {"more": "All payments are encrypted and we never store full card numbers.",
                  "time": "You're charged at checkout; bank pending holds clear in 1-3 days.",
                  "cost": "We never add payment fees.", "how": "Add or change cards under Account > Payment methods."}),
    "pricing": I("Billing", ["price", "prices", "pricing", "cost", "how much", "discount", "coupon", "promo code", "promotion",
                             "sale", "deal", "cheaper", "voucher code", "student discount"],
                 ["Prices are shown on each product page. Enter a promo code at checkout; only one code can be used per order."],
                 ("Payment methods", "Shipping times")),
    "gift_cards": I("Billing", ["gift card", "gift cards", "gift certificate", "store credit"],
                    ["Digital gift cards from $10 to $200 are available and never expire. Redeem them at checkout."],
                    ("Payment methods", "Pricing and discounts")),
    "loyalty": I("Account", ["rewards", "points", "loyalty", "membership", "vip", "reward points", "earn points"],
                 ["You earn 1 point per $1 spent. 100 points equal $5 off, and points never expire while your account is active."],
                 ("Pricing and discounts", "Update my account")),
    "subscription": I("Account", ["subscription", "subscribe", "unsubscribe", "cancel subscription", "renewal", "auto renew",
                                  "newsletter", "marketing emails", "stop emails"],
                      ["Manage subscriptions and emails under Account > Preferences. Unsubscribe links in every email also work immediately."],
                      ("Update my account", "Talk to an agent")),
    "password_reset": I("Account", ["reset password", "forgot password", "forgot my password", "password", "cant login",
                                    "cannot login", "login problem", "locked out", "cant sign in", "login", "sign in"],
                        ["Select Forgot password on the sign-in page and we'll email you a reset link (valid for 30 minutes). "
                         "Check your spam folder if it doesn't arrive."],
                        ("Update my account", "Talk to an agent"), None,
                        {"more": "Reset links work once and expire after 30 minutes.",
                         "time": "The email usually arrives within 2 minutes; check spam if not.",
                         "cost": "Resetting your password is free.",
                         "how": "Sign-in page > Forgot password > enter your email > follow the link."}),
    "account_security": I("Account", ["two factor", "2fa", "hacked", "suspicious", "security", "verification code", "verify",
                                      "verification email", "someone logged in", "unauthorized access", "compromised"],
                          ["If you suspect unauthorized access, reset your password right away and turn on two-factor sign-in under "
                           "Account > Security. Then email support@example.com so we can review activity."],
                          ("Reset my password", "Talk to an agent")),
    "account": I("Account", ["account", "sign up", "register", "create account", "profile", "delete account", "update email",
                             "change email", "change password", "my details"],
                 ["Manage your details, addresses and email under Account > Profile. To create an account, select Sign up and follow the steps."],
                 ("Reset my password", "Talk to an agent")),
    "privacy": I("Account", ["privacy", "personal data", "gdpr", "delete my data", "data policy", "cookies", "my data", "data protection"],
                 ["We only use your data to process orders and support you, and never sell it. Request a copy or deletion "
                  "under Account > Privacy or by emailing privacy@example.com."], ("Update my account", "Contact details")),
    "warranty": I("Products", ["warranty", "guarantee", "repair", "faulty", "defect", "covered", "lifetime"],
                  ["Products carry a 12-month warranty against manufacturing faults. Start a warranty claim under Account > Orders > Report a problem."],
                  ("Return policy", "Talk to an agent")),
    "stock": I("Products", ["in stock", "out of stock", "restock", "available", "availability", "sold out", "back in stock", "when will it be available"],
               ["Stock is shown on each product page. For sold-out items, select Notify me and we'll email you as soon as it's back."],
               ("Pricing and discounts", "Shipping times")),
    "product_info": I("Products", ["size", "sizes", "sizing", "colour", "color", "material", "dimensions", "specs", "fit",
                                   "compatible", "size guide", "what is it made of"],
                      ["Each product page has a size guide, materials and full specifications. Not sure about fit? Returns are free within 30 days."],
                      ("Return policy", "Talk to an agent")),
    "website_issue": I("Support", ["website", "app", "crash", "bug", "error", "slow", "not loading", "glitch", "wont load",
                                   "checkout error", "page wont open", "site is down", "broken link"],
                       ["Sorry about the trouble. Try refreshing, clearing your cache or using another browser. If it still fails, "
                        "email support@example.com with a screenshot and what you were doing."], ("Talk to an agent",)),
    "receipt": I("Billing", ["invoice", "receipt", "vat", "tax invoice", "tax", "proof of purchase", "order confirmation"],
                 ["Invoices and receipts are under Account > Orders > Download invoice. For a VAT invoice with company details, email support@example.com."],
                 ("Payment methods", "Contact details")),
    "store_locations": I("General", ["store", "stores", "location", "visit", "branch", "where are you located", "pickup",
                                     "click and collect", "showroom", "address of your store"],
                         ["We're online-only, but you can collect orders for free from any partner pickup point. Choose Pickup at checkout to see locations."],
                         ("Shipping times", "Contact details")),
    "feedback": I("General", ["feedback", "suggestion", "review", "survey", "rate", "leave a review", "suggest"],
                  ["We'd love your feedback. Leave a review on any product page or email feedback@example.com."]),
    "business": I("General", ["bulk", "wholesale", "business account", "corporate", "partnership", "reseller", "bulk order"],
                  ["For bulk and business orders email business@example.com with your needs, and our team will reply within two business days."],
                  ("Contact details", "Talk to an agent")),
    "contact": I("Support", ["contact", "contact details", "phone number", "email address", "call you", "support email", "reach you", "phone"],
                 ["You can reach us at support@example.com or +1 (555) 010-0199 during support hours."],
                 ("Support hours", "Talk to an agent")),
    "human_agent": I("Support", ["human", "agent", "real person", "representative", "talk to someone", "speak to someone",
                                 "live agent", "operator", "talk to a person", "speak to a human", "customer service"],
                     ["I've noted that you'd like a human agent. Email support@example.com with your order number and we'll reply within one business day."],
                     ("Support hours", "Contact details"), None,
                     {"more": "Agents can handle disputes, damaged items, billing reviews and account problems.",
                      "time": "Agents reply within one business day.", "cost": "Support is always free.",
                      "how": "Email support@example.com with your order number and a short description."}),
    "complaint": I("Support", ["complaint", "complain", "damaged", "broken", "defective", "wrong item", "missing item", "not working",
                               "arrived damaged", "arrived broken", "item damaged", "poor quality", "wrong product", "dont like it"],
                   ["I'm sorry about that. For damaged, missing or wrong items, start a return under Account > Orders and choose "
                    "the reason, or ask for an agent and we'll fix it."], ("Return policy", "Talk to an agent")),
}

# question -> (category, answer, intent used as conversation context)
FAQ = {
    "how long does shipping take": ("Shipping", "Standard shipping takes 3-5 business days; express takes 1-2.", "shipping"),
    "do you ship internationally": ("Shipping", "Yes, we ship to over 40 countries. Delivery takes 7-14 business days.", "international_shipping"),
    "can i change my shipping address": ("Orders", "You can change the address until the order ships: Account > Orders > Edit address.", "order_change"),
    "how can i track my order": ("Orders", "Open Account > Orders and select Track, or use the link in your shipping email.", "order_tracking"),
    "what is your return policy": ("Returns & Refunds", "Unused items can be returned within 30 days of delivery with a prepaid label.", "returns"),
    "what payment methods do you accept": ("Billing", "We accept Visa, Mastercard, American Express and PayPal.", "payment"),
    "is my payment information secure": ("Billing", "Yes. Payments are encrypted and we never store full card numbers.", "payment"),
    "how do i reset my password": ("Account", "Use Forgot password on the sign-in page; the emailed link is valid for 30 minutes.", "password_reset"),
    "how do i contact support": ("Support", "Email support@example.com or call +1 (555) 010-0199 during support hours.", "contact"),
    "do you offer gift cards": ("Billing", "Yes. Digital gift cards from $10 to $200 are available and never expire.", "gift_cards"),
    "can i return a sale item": ("Returns & Refunds", "Sale items can be returned within 30 days unless marked final sale.", "returns"),
    "do you offer free shipping": ("Shipping", "Standard shipping is free on orders over $50.", "shipping"),
}
