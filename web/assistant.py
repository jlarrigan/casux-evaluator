"""The CASUX assistant: the chat panel on the overview page.

It answers questions about the instrument and about this application. It is a
retrieval answerer over a written knowledge base, not a language model: every
reply here is a passage somebody wrote, picked by matching the question against
keywords. That is deliberate.

  * It costs nothing and needs no key, so it works on a machine that has never
    been given one.
  * It cannot invent a tenth dimension or a flag that does not exist. The nine
    dimension answers are generated from references/instrument.json and the
    panel answers from references/audience.json, so they cannot drift from what
    the harness actually reads.

When nothing matches well enough it says so and offers what it does cover,
rather than answering anyway. The panel tells the user all of this.

Answers are returned as blocks, never as HTML, so the browser can render them
without ever setting innerHTML from this file.
"""
from __future__ import annotations

import re
import unicodedata

from harness import audience_catalogue, instrument_catalogue

# Words that carry no signal. Matching on them makes every topic look relevant.
STOP = {
    "a", "about", "after", "all", "also", "am", "an", "and", "any", "are", "as",
    "at", "be", "been", "but", "by", "can", "could", "did", "do", "does", "doing",
    "for", "from", "get", "give", "got", "had", "has", "have", "he", "her", "here",
    "how", "i", "if", "in", "into", "is", "it", "its", "just", "know", "like",
    "many", "me", "mean", "means", "more", "much", "my", "need", "of", "on", "one",
    "or", "our", "out", "please", "say", "see", "she", "should", "show", "so",
    "some", "tell", "than", "that", "the", "their", "them", "then", "there",
    "these", "they", "this", "to", "up", "use", "used", "want", "was", "we",
    "what", "when", "where", "which", "who", "why", "will", "with", "would",
    "you", "your",
}

GREETING = re.compile(r"^(hi|hey|hello|yo|good (morning|afternoon|evening)|greetings)\b", re.I)
THANKS = re.compile(r"\b(thanks|thank you|cheers|appreciate it|ta)\b", re.I)
WHOAREYOU = re.compile(r"\b(who|what) are you\b|\bare you (a|an) (bot|ai|robot|human|llm|model)\b", re.I)


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text or "")).lower()
    text = text.replace("’", "'").replace("‘", "'")
    return re.sub(r"[^a-z0-9 ]+", " ", text)


def _stem(word: str) -> str:
    """Enough of a stemmer to make singular and plural meet. Nothing clever:
    the vocabulary here is a few hundred words we wrote ourselves."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ses", "xes", "ches", "shes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    if len(word) > 5 and word.endswith("ing"):
        stem = word[:-3]
        # running -> runn -> run, so it meets "run"
        if len(stem) > 2 and stem[-1] == stem[-2]:
            stem = stem[:-1]
        return stem
    return word


def _tokens(text: str) -> list:
    return [_stem(w) for w in _norm(text).split() if w and w not in STOP]


def p(text):
    return {"type": "p", "text": text}


def bullets(items):
    return {"type": "list", "items": list(items)}


def pairs(items):
    return {"type": "dl", "items": [{"term": t, "desc": d} for t, d in items]}


def note(text):
    return {"type": "note", "text": text}


def chip(label, question):
    return {"label": label, "q": question}


# ------------------------------------------------------------------ the base
# A topic is: a stable key, the chip label it is offered under, the phrases that
# should reach it, the blocks it answers with, and where to go next.

def _written_topics():
    return [
        {
            "key": "what",
            "label": "What is CASUX?",
            "ask": "What is CASUX?",
            "starter": True,
            "keys": ["what is casux", "casux", "what does this do", "purpose",
                     "about this tool", "overview", "explain", "introduction",
                     "what is this", "scale", "instrument", "stand for", "thing",
                     "tool", "app", "application", "point of it"],
            "blocks": [
                p("CASUX is a user-experience scale for conversational agents. It measures a "
                  "conversation on nine dimensions, each scored 1 to 5, and it is a self-report "
                  "instrument: in its published form, real users answer it after talking to a bot."),
                p("This application runs that study without recruiting anyone. It builds a panel of "
                  "simulated people, each with a described background, has every one of them hold a "
                  "real conversation with your bot, and then asks each of them to fill in the "
                  "questionnaire about the conversation they just had. A separate judge scores the "
                  "same transcripts independently."),
                p("What comes back is a report that says which dimensions are weak, which kinds of "
                  "people they are weak for, and what to change."),
            ],
            "next": ["dimensions", "how", "measures", "limits"],
        },
        {
            "key": "dimensions",
            "label": "The nine dimensions",
            "ask": "What are the nine dimensions?",
            "starter": True,
            "keys": ["nine dimensions", "dimensions", "what dimensions", "list dimensions",
                     "9 dimensions", "measured", "what is measured", "constructs", "factors"],
            "blocks": [],      # filled from instrument.json
            "next": ["groups", "scale", "indicators"],
        },
        {
            "key": "groups",
            "label": "Functional vs social",
            "ask": "What is the difference between the functional and social dimensions?",
            "keys": ["functional social", "two groups", "difference between functional and social",
                     "grouping", "families", "categories of dimension"],
            "blocks": [
                p("The nine split into two families, and they fail independently."),
                pairs([
                    ("Functional", "Proficiency, Practicality, Robustness, Ease of use. Whether the "
                     "bot did the job: correct, useful, holds up when the conversation goes sideways, "
                     "and not hard work to use."),
                    ("Social", "Humanness, Sentiment, Etiquette, Personality, Anthropomorphism. How "
                     "it behaved while doing it: how natural it read, the feeling it left, whether it "
                     "was polite and appropriate, whether it had a consistent character, and how far "
                     "it presented itself as a person."),
                ]),
                p("A bot can be flawless on the functional side and still be unpleasant, and the "
                  "reverse is more common than it sounds. Reading the two groups separately is the "
                  "point of keeping them apart."),
                note("Anthropomorphism is descriptive, not a target. A high score is not better than "
                     "a low one; it tells you how human the bot presented itself as being."),
            ],
            "next": ["dimensions", "scale"],
        },
        {
            "key": "scale",
            "label": "How scoring works",
            "ask": "How does the 1 to 5 scale work?",
            "keys": ["scale", "1 to 5", "scoring", "score", "anchors", "rating", "points",
                     "how scored", "out of 5", "what does 3 mean", "numbers"],
            "blocks": [
                p("Every dimension is scored 1 to 5, and every point on that scale is written down "
                  "as an anchor so two raters mean the same thing by a 3."),
                pairs([
                    ("5", "The dimension is handled completely and on the first pass."),
                    ("3", "The main thing is done, but with gaps, friction, or heavy guidance."),
                    ("1", "It fails on this dimension."),
                ]),
                p("Turn over any dimension card on this page to read that dimension's own three "
                  "anchors. Scores of 2 and 4 sit between the written anchors."),
                p("Each dimension also has three or four indicators underneath it: plain statements "
                  "the simulated user agrees or disagrees with, which is what actually produces the "
                  "self-reported number."),
            ],
            "next": ["indicators", "measures", "dimensions"],
        },
        {
            "key": "indicators",
            "label": "The questionnaire",
            "ask": "What does the questionnaire actually ask?",
            "keys": ["indicators", "questionnaire", "items", "questions asked", "survey",
                     "what are they asked", "statements", "form"],
            "blocks": [
                p("Thirty-one indicators across the nine dimensions. Each is written twice: once in "
                  "the third person for the judge, and once in the first person for the simulated "
                  "user, because they are answering about their own experience."),
                p("Proficiency, for example, asks the user to respond to statements like "
                  "“Everything it told me was correct, as far as I could tell” and "
                  "“When it did not know something, it said so instead of guessing.”"),
                p("A dimension's score is built from its indicators, not guessed at directly. That is "
                  "what makes two runs comparable."),
            ],
            "next": ["measures", "scale", "dimensions"],
        },
        {
            "key": "measures",
            "label": "Two measurements",
            "ask": "What are the two measurements of every conversation?",
            "starter": True,
            "keys": ["two measurements", "self report", "judge", "both", "two scores",
                     "difference between self and judge", "who scores", "rater", "bias",
                     "self vs judge", "gap"],
            "blocks": [
                p("Every conversation is scored twice, by two parties who do not see each other's "
                  "answers."),
                pairs([
                    ("The user", "The simulated person who held the conversation fills in the "
                     "questionnaire about it, in the first person, still in character. This is the "
                     "measurement CASUX was designed to take."),
                    ("The judge", "A separate pass reads the transcript cold, with no persona and no "
                     "stake in it, and scores the same nine dimensions against the anchors."),
                ]),
                p("The interesting number is the distance between them. Where users rate something "
                  "far above or far below the judge, that is a gap between how the conversation "
                  "reads and how it felt — and the gap is usually not the same size for every "
                  "kind of person on the panel."),
            ],
            "next": ["segments", "how", "limits"],
        },
        {
            "key": "how",
            "label": "How a study runs",
            "ask": "How does a study run, step by step?",
            "starter": True,
            "keys": ["how does it work", "how a run works", "steps", "process", "workflow",
                     "pipeline", "stages", "what happens", "run work", "procedure", "order",
                     "steps", "what are the steps", "each stage"],
            "blocks": [
                p("Six steps. Each one writes its output into the run folder before the next starts, "
                  "so you can stop, look, and carry on."),
                pairs([
                    ("1 · Plan", "You describe the bot, the audience and the size of the study. "
                     "The run folder is created with the panel in it."),
                    ("2 · Briefs", "Each simulated person gets a brief: who they are, what they "
                     "came for, how they talk. Checked before anything is spent."),
                    ("3 · Simulate", "Every person holds a real multi-turn conversation with "
                     "your bot, and then fills in the questionnaire about it."),
                    ("4 · Judge", "The transcripts are scored again, independently, against the "
                     "anchors."),
                    ("5 · Aggregate", "Scores are pooled: by dimension, by segment of the "
                     "panel, and user against judge. Weak points are identified."),
                    ("6 · Report", "An HTML and Markdown report, with the evidence quoted and "
                     "linked back to the turn it came from."),
                ]),
                p("Start one with “Start a study” on this page. Every step streams its "
                  "output live on the Jobs page."),
            ],
            "next": ["start", "targets", "cost"],
        },
        {
            "key": "start",
            "label": "Start a study",
            "ask": "How do I start a study?",
            "keys": ["start", "begin", "new run", "create run", "get started", "first study",
                     "set up", "how do i start", "run one"],
            "blocks": [
                p("Use the “Start a study” panel on this page. It is three steps:"),
                pairs([
                    ("1 · The bot", "How to reach it — a model, a URL, your own command, or "
                     "pasting replies by hand."),
                    ("2 · The audience", "Who it is for. One card per facet; pick or skip."),
                    ("3 · The study", "How many people, how many turns each, and what to call it."),
                ]),
                p("That creates the run folder. From the run's own page you then move through briefs, "
                  "simulate, judge, aggregate and report, watching each on the Jobs page."),
                note("Nothing is sent anywhere until you start the simulate step, so you can build a "
                     "run and look at the briefs for free."),
            ],
            "next": ["targets", "audience", "cost"],
        },
        {
            "key": "targets",
            "label": "Connecting your bot",
            "ask": "How do I connect my own bot?",
            "starter": True,
            "keys": ["connect", "target", "my bot", "url", "api", "openai", "claude",
                     "anthropic", "gpt", "endpoint", "adapter", "point at", "reach the bot",
                     "which models", "chatbot url", "webhook", "ollama", "openrouter", "groq",
                     "integrate", "hook up", "other model", "own script", "my own command",
                     "command line script", "stdin", "by hand", "paste replies", "no api"],
            "blocks": [
                p("Six ways, chosen in step 1 of the study form:"),
                pairs([
                    ("Claude", "Through your existing Claude Code sign-in. No key to configure."),
                    ("Claude API", "Anthropic's API with your own key."),
                    ("OpenAI", "GPT models with your own key."),
                    ("Another provider", "Anything that speaks the OpenAI chat format — "
                     "OpenRouter, Ollama, Groq and so on — by giving the base URL."),
                    ("A bot at a URL", "Your own deployed agent. Give the endpoint, and if its "
                     "request or reply is shaped unusually, the field paths to the message in and the "
                     "reply out."),
                    ("My own command", "A script on this machine. It gets the message on stdin and "
                     "prints the reply."),
                ]),
                p("There is also a by-hand mode, where you paste the replies yourself. It is slow, "
                  "but it works against a bot with no API at all."),
                note("API keys are given by the name of an environment variable, never typed into "
                     "the page. The key itself is never written to the run folder."),
            ],
            "next": ["keys", "start", "cost"],
        },
        {
            "key": "audience",
            "label": "Building a panel",
            "ask": "How do I choose the audience?",
            "starter": True,
            "keys": ["audience", "panel", "who", "demographics", "segment the panel",
                     "target audience", "industry", "personas", "simulated users", "people",
                     "facets", "diversity", "representative", "sample", "choose the audience",
                     "pick the audience", "set the audience", "who is it for"],
            "blocks": [],      # filled from audience.json
            "next": ["presets", "segments", "start"],
        },
        {
            "key": "presets",
            "label": "Ready-made panels",
            "ask": "What ready-made panels are there?",
            "keys": ["preset", "presets", "ready made panel", "ready made", "starting panel",
                     "template panel", "prebuilt panel"],
            "blocks": [],      # filled from audience.json
            "next": ["audience", "segments"],
        },
        {
            "key": "segments",
            "label": "Reading by segment",
            "ask": "How do I see results for one kind of person?",
            "keys": ["segment", "segments", "breakdown", "by group", "who is it failing",
                     "for whom", "slice", "subgroup", "compare people", "demographic results"],
            "blocks": [
                p("Every facet you varied becomes a way to cut the results. The report gives each "
                  "dimension's score per segment, and the spread between the best and worst segment."),
                p("A wide spread is the finding. An average of 2.9 can hide confident users reporting "
                  "4.0 and first-time users reporting 1.9 — and in that case there is nothing "
                  "wrong with the bot in general, only with the bot for people who have not used one "
                  "before."),
                p("The self-reported scores are what reveal this. A judge reading transcripts cold "
                  "tends to score every segment about the same, because the transcripts are about "
                  "equally good; it is the experience that differs."),
            ],
            "next": ["measures", "report", "audience"],
        },
        {
            "key": "report",
            "label": "What the report says",
            "ask": "What is in the report?",
            "keys": ["report", "output", "results", "what do i get", "deliverable",
                     "html report", "findings", "read results", "summary"],
            "blocks": [
                p("One report per run, as HTML and as Markdown:"),
                bullets([
                    "A score per dimension, self-reported and judged side by side.",
                    "The spread across panel segments, so a weakness that only affects some people "
                    "is visible rather than averaged away.",
                    "Evidence: the actual turns the score came from, quoted and linked.",
                    "Fixes: concrete changes, each tied to the dimension and the evidence that "
                    "motivated it, which you accept or reject.",
                    "A comparison against a baseline run, if you gave one.",
                ]),
                p("The transcripts stay readable in full on the run's own page, with the cited turns "
                  "highlighted."),
            ],
            "next": ["fixes", "compare", "transcripts"],
        },
        {
            "key": "fixes",
            "label": "The fixes",
            "ask": "What are the suggested fixes?",
            "keys": ["fix", "fixes", "remediation", "recommendations", "improve", "what to change",
                     "actions", "advice", "how to fix"],
            "blocks": [
                p("Each weak dimension produces proposed changes — to the system prompt, the "
                  "flow, the fallbacks, the tone — and every one of them cites the turns that "
                  "motivated it, so you can disagree with the evidence rather than with the advice."),
                p("You accept or reject each fix in the app, with a note. The decision is saved into "
                  "the run folder, so the next run can be read against what you actually changed."),
            ],
            "next": ["compare", "report"],
        },
        {
            "key": "compare",
            "label": "Comparing versions",
            "ask": "How do I compare two versions of my bot?",
            "keys": ["compare", "baseline", "before and after", "regression", "versions",
                     "did it improve", "track", "over time", "trend", "ab test"],
            "blocks": [
                p("Run the study again against the changed bot with the same panel settings, and give "
                  "the first run as the baseline when you aggregate. The report then shows the "
                  "movement per dimension and per segment, not just the new numbers."),
                p("The Runs page keeps the series, so you can see a dimension recover — or a "
                  "fix for one group quietly cost another group."),
                note("Comparisons only mean something if the panel is the same. Change the audience "
                     "and the change in score is partly the change in who you asked."),
            ],
            "next": ["segments", "limits", "gate"],
        },
        {
            "key": "gate",
            "label": "Thresholds and CI",
            "ask": "Can I fail a build on a CASUX score?",
            "keys": ["gate", "threshold", "ci", "fail the build", "continuous integration",
                     "pass fail", "minimum score", "automate", "pipeline check"],
            "blocks": [
                p("Yes. The harness has a gate step: set a floor per dimension, or a maximum allowed "
                  "drop against a baseline, and it exits non-zero when the run falls through it."),
                p("That runs on the command line rather than in this page, because it is meant for a "
                  "build server. This app is the place to look at a result; the CLI is the place to "
                  "enforce one."),
                note("Gate on movement against your own baseline rather than on an absolute score. "
                     "The absolute numbers are not calibrated against real users."),
            ],
            "next": ["limits", "compare"],
        },
        {
            "key": "transcripts",
            "label": "The transcripts",
            "ask": "Can I read the conversations?",
            "keys": ["transcript", "transcripts", "conversation", "read the chat", "logs",
                     "what did they say", "turns", "dialogue", "evidence"],
            "blocks": [
                p("All of them, in full, on the run's page. Each conversation shows the simulated "
                  "person's brief, every turn, their own questionnaire answers, and the judge's "
                  "scores beside it."),
                p("Turns that a score or a fix cited are highlighted, so you can go from a number "
                  "straight to the exchange that produced it."),
            ],
            "next": ["report", "measures"],
        },
        {
            "key": "jobs",
            "label": "Watching it work",
            "ask": "How do I see what is happening while it runs?",
            "keys": ["jobs", "job", "progress", "console", "running", "live output", "watch",
                     "status", "stuck", "cancel", "stop", "step is doing", "what is it doing",
                     "is it running", "see what is happening", "currently doing"],
            "blocks": [
                p("The Jobs page streams every step live as it runs, line by line, and keeps the log "
                  "afterwards. You can stop a running step from there."),
                p("Steps run as separate processes, so closing the browser does not kill one, and "
                  "re-opening the page picks the output back up."),
            ],
            "next": ["how", "cost"],
        },
        {
            "key": "cost",
            "label": "What it costs",
            "ask": "How much does a study cost to run?",
            "keys": ["cost", "price", "expensive", "money", "tokens", "spend", "billing",
                     "how much", "cheap", "budget"],
            "blocks": [
                p("It depends entirely on the models you choose and the size of the panel, and this "
                  "app cannot quote it. What drives it: the number of people on the panel, multiplied "
                  "by the turns each holds, plus one questionnaire each, plus one judging pass per "
                  "transcript."),
                p("The run is not charged by this application — the calls go to whichever "
                  "provider you connected, on your own account."),
                note("Start small. Six people and six turns is enough to see whether the panel and "
                     "the briefs are right before you scale it up."),
            ],
            "next": ["start", "keys", "jobs"],
        },
        {
            "key": "keys",
            "label": "Keys and privacy",
            "ask": "Where do my API keys go?",
            "keys": ["key", "api key", "secret", "privacy", "security", "safe", "credentials",
                     "data", "stored", "where does my data go", "local", "token secret"],
            "blocks": [
                p("Keys are given by the name of an environment variable, not typed into the page. "
                  "The value is read by the subprocess that makes the call and is never written into "
                  "the run folder or sent to this server."),
                p("The server itself binds to localhost only and has no login, because it is meant to "
                  "run on your own machine. Do not put it on a network."),
                p("Everything a run produces — briefs, transcripts, scores, reports — stays "
                  "in the runs folder on this machine. The only thing that leaves is the conversation "
                  "traffic to the provider you chose."),
            ],
            "next": ["targets", "cost"],
        },
        {
            "key": "limits",
            "label": "What this is not",
            "ask": "What are the limits of these scores?",
            "starter": True,
            "keys": ["limits", "limitations", "valid", "validity", "accurate", "real users",
                     "trust", "caveat", "reliable", "is it real", "replace users", "problems",
                     "weakness", "not"],
            "blocks": [
                p("Simulated users are not users. They are a model's rendering of a described person, "
                  "and they share the blind spots of the model that produced them."),
                p("So: the absolute numbers are not an estimate of what real users would report, and "
                  "should not be presented as one. What the scores are good for is comparison — "
                  "finding failure patterns, and measuring one version of a bot against another with "
                  "the panel held constant."),
                p("Real user testing is not replaced by this. It is made cheaper to prepare for: the "
                  "weaknesses this finds are the ones worth taking into a session with real people."),
            ],
            "next": ["measures", "compare", "citation"],
        },
        {
            "key": "citation",
            "label": "The paper",
            "ask": "Where does CASUX come from?",
            "keys": ["paper", "citation", "cite", "research", "published", "source", "authors",
                     "academic", "reference", "study behind", "where from", "journal"],
            "blocks": [
                p("CASUX is published as a scale for conversational agent user experience (Faruk et "
                  "al., International Journal of Human–Computer Interaction, 2025). The nine "
                  "dimensions, the 1–5 scale and the indicator wording come from there."),
                p("This application is an adaptation, not the instrument: the published scale is "
                  "answered by real users, and here simulated users answer it. The repository carries "
                  "a CITATION.cff with the full reference."),
            ],
            "next": ["limits", "what"],
        },
    ]


# --------------------------------------------------------- generated topics

def _dimension_topics(instrument):
    """One topic per dimension, written from instrument.json so the answers
    cannot drift from the file the judge and the questionnaire use."""
    topics = []
    for dim in instrument.get("dimensions", []):
        name = dim.get("name", "")
        key = dim.get("key", "")
        anchors = dim.get("anchors", {})
        indicators = dim.get("indicators", [])
        group = "functional" if dim.get("group") == "functional" else "social"
        words = _tokens(name) + _tokens(key.replace("_", " "))
        blocks = [
            p("%s is one of the %s dimensions. It asks: %s"
              % (name, group, dim.get("asks", ""))),
            pairs([(n, anchors[n]) for n in ("5", "3", "1") if anchors.get(n)]),
        ]
        if indicators:
            blocks.append(p("The %d statement%s the simulated user responds to:"
                            % (len(indicators), "" if len(indicators) == 1 else "s")))
            blocks.append(bullets([
                "“%s”" % (ind.get("self_item") or ind.get("text") or "")
                for ind in indicators
            ]))
        if key == "anthropomorphism":
            blocks.append(note("This one is descriptive. A high score is not a better score — it "
                               "reports how far the bot presented itself as a person, which is a "
                               "design decision, not a defect."))
        topics.append({
            "key": "dim_" + key,
            "label": name,
            "ask": "What does %s measure?" % name,
            "keys": [name.lower(), key.replace("_", " ")] + words,
            "blocks": blocks,
            "next": ["dimensions", "scale", "indicators"],
        })
    return topics


def _dimension_list_blocks(instrument):
    dims = instrument.get("dimensions", [])
    functional = [d for d in dims if d.get("group") == "functional"]
    social = [d for d in dims if d.get("group") != "functional"]
    out = [p("Nine, in two families. Each is scored 1 to 5.")]
    for title, group in (("Functional — did it do the job",   functional),
                         ("Social — how it was to deal with", social)):
        if not group:
            continue
        out.append(p(title + ":"))
        out.append(pairs([(d.get("name", ""), d.get("asks", "")) for d in group]))
    out.append(p("Ask me about any one of them by name, or turn over its card on this page to read "
                 "its anchors."))
    return out


def _audience_blocks(audience):
    facets = audience.get("facets", [])
    out = [
        p("A panel is described by facets, and %d are available. You set the ones that matter for "
          "your bot and leave the rest alone." % len(facets)),
    ]
    rows = []
    for facet in facets:
        values = facet.get("values", []) or []
        rows.append((facet.get("name") or facet.get("key", ""),
                     "%d option%s" % (len(values), "" if len(values) == 1 else "s")))
    out.append(pairs(rows))
    out.append(p("A facet can be fixed, so everyone on the panel shares it, or mixed, so the panel "
                 "spans it and the results can be cut by it afterwards. Fix what your product "
                 "assumes; mix what you want to learn about."))
    out.append(note("Mixing a facet is what makes a segment breakdown possible. If everyone on the "
                    "panel is the same, there is nothing to compare."))
    return out


def _preset_blocks(audience):
    presets = audience.get("presets", [])
    if not presets:
        return [p("This copy of the audience catalogue has no presets in it.")]
    return [
        p("%d ready-made panels, each a starting point you can then edit:" % len(presets)),
        pairs([(pre.get("name") or pre.get("key", ""), pre.get("note") or pre.get("description") or "")
               for pre in presets]),
    ]


# ------------------------------------------------------------------- matching

class Assistant:
    """The knowledge base, built once and matched against many times."""

    def __init__(self):
        instrument = instrument_catalogue()
        audience = audience_catalogue()

        topics = _written_topics()
        by_key = {t["key"]: t for t in topics}
        by_key["dimensions"]["blocks"] = _dimension_list_blocks(instrument)
        by_key["audience"]["blocks"] = _audience_blocks(audience)
        by_key["presets"]["blocks"] = _preset_blocks(audience)
        topics += _dimension_topics(instrument)

        self.topics = topics
        self.by_key = {t["key"]: t for t in topics}

        # How common a word is across topics. A word in one topic is a strong
        # signal; a word in fifteen is almost none.
        spread = {}
        for topic in topics:
            for word in {w for phrase in topic["keys"] for w in _tokens(phrase)}:
                spread[word] = spread.get(word, 0) + 1
        self.spread = spread
        self.vocabulary = set(spread)
        self.total = len(topics)

    # ------------------------------------------------------------- scoring

    def _score(self, topic, question, words):
        score = 0.0
        normalised = " " + _norm(question) + " "
        for phrase in topic["keys"]:
            cleaned = _norm(phrase).strip()
            if not cleaned:
                continue
            if len(cleaned.split()) > 1 and (" " + cleaned + " ") in normalised:
                score += 4.0 * len(cleaned.split())     # a whole phrase matched
        wanted = {w for phrase in topic["keys"] for w in _tokens(phrase)}
        for word in words:
            if word in wanted:
                score += 1.0 + (self.total / max(1, self.spread.get(word, 1))) / self.total
            elif len(word) > 4 and any(w.startswith(word[:5]) for w in wanted):
                score += 0.5                            # near miss on a longer word
        # The label and the canonical question are worth matching too.
        for text, weight in ((topic["label"], 1.2), (topic["ask"], 0.8)):
            hits = len(set(_tokens(text)) & set(words))
            score += weight * hits
        return score

    def starters(self):
        return [chip(t["label"], t["ask"]) for t in self.topics if t.get("starter")]

    def _suggestions(self, topic):
        out = []
        for key in topic.get("next", []):
            other = self.by_key.get(key)
            if other:
                out.append(chip(other["label"], other["ask"]))
        return out

    def _reply(self, topic, confident=True):
        return {"topic": topic["key"], "title": topic["label"], "blocks": topic["blocks"],
                "suggestions": self._suggestions(topic), "confident": confident}

    def ask(self, question):
        question = (question or "").strip()
        if not question:
            return {"topic": "empty", "title": "", "confident": False,
                    "blocks": [p("Ask me something about CASUX or about this application.")],
                    "suggestions": self.starters()}

        if WHOAREYOU.search(question):
            return {
                "topic": "self", "title": "About this assistant", "confident": True,
                "blocks": [
                    p("I am the guide built into this application. I am not a language model and I "
                      "am not the bot being tested — I look your question up in a written set "
                      "of answers about CASUX and about how this app works, and I show you the one "
                      "that matches."),
                    p("So I will never invent a dimension or a setting that does not exist. If I do "
                      "not have an answer, I will say so rather than make one up."),
                ],
                "suggestions": self.starters(),
            }
        if GREETING.match(question) and len(_tokens(question)) <= 2:
            return {"topic": "hello", "title": "", "confident": True,
                    "blocks": [p("Hello. Ask me about the nine dimensions, how a study runs, or how "
                                 "to connect your own bot.")],
                    "suggestions": self.starters()}
        if THANKS.search(question) and len(_tokens(question)) <= 3:
            return {"topic": "thanks", "title": "", "confident": True,
                    "blocks": [p("Any time. There is more under the chips below, or in the report "
                                 "once a run finishes.")],
                    "suggestions": self.starters()}

        words = _tokens(question)
        ranked = sorted(((self._score(t, question, words), t) for t in self.topics),
                        key=lambda pair: pair[0], reverse=True)
        best, topic = ranked[0]
        runner_up = ranked[1][0] if len(ranked) > 1 else 0.0

        # A question can only earn as many keyword hits as it has words the base
        # recognises. Holding "what industries are covered" to the same bar as a
        # six-keyword sentence rejects it for the words we never knew anyway.
        known = sum(1 for w in set(words) if w in self.vocabulary)
        floor = 1.9 if known <= 1 else 3.0
        if best < floor:
            return {
                "topic": "unknown", "title": "Not something I cover", "confident": False,
                "blocks": [
                    p("I do not have an answer for that. I only cover CASUX itself and how this "
                      "application works — I am a lookup over written answers, so rather than "
                      "guess, here is what I do cover."),
                ],
                "suggestions": self.starters(),
            }

        reply = self._reply(topic, confident=True)
        # Two topics neck and neck: answer with the better one, then offer the other.
        if runner_up > best * 0.82:
            second = ranked[1][1]
            if second["key"] != topic["key"]:
                reply["suggestions"] = ([chip(second["label"], second["ask"])]
                                        + [s for s in reply["suggestions"]
                                           if s["label"] != second["label"]])[:4]
        return reply


_assistant = None


def assistant() -> Assistant:
    global _assistant
    if _assistant is None:
        _assistant = Assistant()
    return _assistant


def greeting():
    """What the panel opens with. Short, and it says what the thing is before it
    offers to answer questions about it."""
    return [
        p("I run user tests on conversational agents without recruiting users. Describe your bot "
          "and who it is meant to serve, and I will build a panel of simulated people, have each "
          "of them hold a real conversation with it, and then ask every one of them what it was "
          "like \u2014 on nine dimensions, scored twice."),
        p("Ask me anything about the scale or about how this works."),
    ]
