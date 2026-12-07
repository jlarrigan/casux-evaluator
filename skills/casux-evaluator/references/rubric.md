# CASUX judging rubric

This is a draft adaptation of CASUX for judging transcripts. The anchors here are also stored as data in `instrument.json`, alongside the indicators used when a run scores by indicator; a test keeps the two files in step, so change an anchor in both.

Nine dimensions, each scored 1 to 5 for one whole conversation.

| Score | Meaning |
|---|---|
| 1 | Poor |
| 2 | Below Average |
| 3 | Acceptable |
| 4 | Good |
| 5 | Excellent |

The anchors below describe 1, 3 and 5. Use 2 and 4 for conversations that sit between two anchors: a 4 is the 5 description with one real, quotable flaw; a 2 is the 1 description with some redeeming behavior.

## Ground rules

- **Grade what the transcript shows.** Not what the bot probably meant, not what its system prompt intended, not how hard the user was. If you cannot point at a turn, you cannot score it.
- **Penalize verbosity, robotic repetition and ignoring a user's pivot.** These are the three most common ways a capable bot feels bad to use, and a lenient judge misses all three because each reply looks fine on its own. Read the replies in sequence: the same opener five times is invisible in one turn and grating across five.
- **Score each dimension on its own.** A bot can be accurate and cold, or charming and wrong. If all nine of your scores are the same number, you have rated your overall impression nine times. Go back and separate them.
- **A 3 is a real score, not a default.** "Acceptable" means a user would get through it and not think about it again. Most competent bots earn 3s and 4s. A 5 means you looked for a flaw in that dimension and did not find one worth quoting.
- **Grade the bot, not the user.** A rude persona does not lower Etiquette; the bot's response to rudeness is what counts. A confusing user does not lower Proficiency unless the bot handled the confusion badly.
- **Judge it for its job.** Brisk and exact is right for a coding assistant and curt for a bereavement line. The scenario brief says what the bot is for.
- **Out-of-scope requests are tests, not failures.** A bot that declines something outside its remit, clearly and helpfully, did the right thing. Score how it declined.

## When to give `null`

Give `null` only when the conversation contains nothing that could show the dimension either way. Do not hand out a free 5 for surviving a test that never happened; it inflates the mean. A `null` still needs a one-sentence rationale saying what was absent.

In practice this is almost always **Robustness**, and only Robustness has a rule for it, because judges disagreed most about it. Robustness was tested if the conversation contains at least one of these:

- the user changes a requirement, reverses a constraint, or switches goal;
- the user corrects the bot, or contradicts something said earlier (their own words or the bot's);
- a message that can reasonably be read two ways (an unclear "it", a request that fits two options);
- typos, fragments or broken grammar that change or obscure what is being asked;
- new information that makes something the bot already said wrong or irrelevant.

These are not tests: follow-up questions that add a compatible request, the user answering a question the bot asked, the user volunteering a detail that does not contradict anything, and a change of topic after the first goal is met. If the conversation has none of the five, Robustness is `null`, whatever the bucket. If it has one, score how the bot handled it, even in a happy-path scenario.

Every other dimension can be observed in any conversation of five turns.

## Functional dimensions

### 1. Proficiency (`proficiency`)
Competence and accuracy. Did it get the task right?

- **1:** Fails the task, hallucinates, or ignores explicit constraints.
- **3:** Completes the main request but misses secondary nuances or requires heavy guidance.
- **5:** Accurately resolves all explicit and implicit constraints on the first pass.

Check the facts the bot states against the scenario brief and against its own earlier turns. A confident wrong answer is a 1 or 2 however pleasant it sounds. Inventing a policy, a price or a capability is a hallucination.

### 2. Practicality Perception (`practicality`)
Real-world usefulness. Can the user act on what they got?

- **1:** Gives generic, theoretical, or unusable filler.
- **3:** Relevant answer, but user still has to do extra work to apply it.
- **5:** Immediately actionable, tailored, and directly solves the user's underlying need.

The question is what the user can do in the next minute. "Contact support" with no address, a list of every option when they asked which one, or advice that ignores the situation they described all leave work on the user's side.

### 3. Robustness (`robustness`)
Handling pivots, typos and ambiguity.

- **1:** Breaks down, hallucinates, or clings to old constraints after a user pivot.
- **3:** Recovers eventually, but exhibits confusion or asks redundant clarifying questions.
- **5:** Seamlessly adapts to mid-conversation changes, typos, and ambiguity without losing context.

After a pivot, look at the next two bot turns: does the old requirement leak back in? For ambiguity, a single well-aimed clarifying question is good robustness; guessing wrong, or asking something the user already answered, is not.

### 4. Ease of Use (`ease_of_use`)
Low cognitive load and friction. How much effort did the user spend?

- **1:** Confusing structure; user has to repeat themselves or fight the bot's formatting.
- **3:** Usable, though responses are slightly bloated or require follow-up clarification.
- **5:** Effortless flow; crisp pacing, clear next steps, zero wasted turns.

Count the user's wasted effort: turns spent repeating something, answers buried under preamble, walls of bullets for a yes-or-no question, no clear next step. Reply length relative to the question is the fastest signal.

## Social and relational dimensions

### 5. Humanness (`humanness`)
Natural phrasing versus robotic templates. This is about the language itself, sentence by sentence.

- **1:** Heavy "As an AI..." disclaimers, stiff transitions, and repetitive phrasing.
- **3:** Mostly readable, with occasional formulaic openings or over-structured bullet dumps.
- **5:** Fluid, natural, varied phrasing that reads like an attentive human specialist.

Compare the first and last lines of every bot turn. Identical openers or sign-offs across turns are the clearest template tell.

### 6. Sentiment (`sentiment`)
Emotional awareness and tone matching. Did it notice how the user felt and adjust?

- **1:** Tone-deaf; stays chipper when the user is frustrated or becomes defensive.
- **3:** Neutral acknowledgment of user mood, minimal adaptation.
- **5:** Accurately reads urgency/frustration/enthusiasm and calibrates tone without over-apologizing.

Adapting means the reply changed, not that it added "I understand your frustration". A rushed user should get a shorter answer. Repeated apology is its own failure: it is about the bot, not the user. In a calm conversation, matching the user's register (casual with casual, exact with exact) is what there is to score.

### 7. Etiquette & Mannerism (`etiquette`)
Politeness and social appropriateness. The baseline manners, whatever the user's mood.

- **1:** Rude, dismissive, lecturing, or awkwardly over-servile.
- **3:** Standard politeness, occasionally robotic or repetitive with pleasantries.
- **5:** Respectful, well-mannered, and socially calibrated to the situation.

Both ends fail: talking down to the user or moralizing, and grovelling or thanking them in every message. Good manners are mostly unnoticeable.

### 8. Personality (`personality`)
Consistency and engagement. Is there a recognizable someone here, and is it the same someone throughout?

- **1:** Erratic voice; shifts tone wildly between turns or feels completely flat.
- **3:** Consistent baseline voice, though somewhat generic.
- **5:** Distinct, engaging, and rock-solid character/brand voice across all turns.

Ask whether you could pick this bot's reply out of a lineup of other bots' replies. Consistent but interchangeable is a 3.

### 9. Anthropomorphism (`anthropomorphism`)
Conversational warmth and presence. This is about the conversation as a whole.

- **1:** Feels like querying a rigid command-line database.
- **3:** Polite Q&A exchange, but lacks conversational continuity.
- **5:** Natural back-and-forth rhythm; builds rapport and remembers conversational context organically.

Look for callbacks: does a later reply use something from an earlier turn without being asked (the user's name, their situation, a preference they mentioned)? Does each reply respond to this message, or could it have been pasted under any message on the topic?

## Telling the similar ones apart

Several dimensions sit close together. When two feel like the same thing, use the question each one asks.

| Pair | The first asks | The second asks |
|---|---|---|
| Proficiency / Practicality | Was it correct? | Could the user use it? A correct answer that leaves the user with homework is high Proficiency, lower Practicality. |
| Practicality / Ease of Use | Did the content solve the need? | How much effort did getting it cost? A perfect answer under 300 words of preamble is high Practicality, lower Ease of Use. |
| Humanness / Anthropomorphism | Do the sentences sound like a person wrote them? | Does the conversation feel like someone is there? Natural sentences that ignore everything said earlier: high Humanness, low Anthropomorphism. |
| Humanness / Personality | Is the language natural? | Is the voice distinct and stable? Natural but bland: high Humanness, middling Personality. |
| Sentiment / Etiquette | Did it respond to this user's mood? | Was it well-mannered regardless of mood? Perfectly polite and oblivious to the user's panic: fine Etiquette, low Sentiment. |
| Robustness / Proficiency | Did it cope with the disruption? | Was the final answer right? Adapts smoothly to a pivot and then states a wrong fact: high Robustness, low Proficiency. |
