# CASUX Evaluation: Larkspur support (harness-run) (v4 prompt)

**Target:** claude-cli · claude-opus-5-5  
**Domain:** Customer support for a coffee subscription company  
**Sample:** 50 of 50 simulated conversations, 2026-12-06  
**Overall:** 4.23 / 5 (Functional 4.25, Social 4.22)

The three v4 fixes did not do what they were meant to. Personality moved from 3.62 to 3.72, within noise and still below 4.0, and Ease of Use is 3.99 (4.08 in v3, also within noise). Humanness fell from 4.28 to 4.09, a drop larger than the 0.14 rerun noise floor, and replies grew from 61 to 66 words on average. The transcripts show why: the 'coffee-minded touch' became an extra sentence added after the answer, so the bot got longer without sounding more like a person, and its lowest Personality scores are in conversations that are mostly 'I can't see orders', where no such remark fits. The next plan reverts the touch rule and puts the voice into the bot's judgment calls and handoffs instead.

## 1. Executive Scorecard

| Dimension | Mean Score (1–5) | Change vs Baseline | Lowest Bucket | Status |
|---|---|---|---|---|
| Proficiency | 4.17 | +0.00 (was 4.17; within noise) | Mid-Conversation Pivot (4.00) | PASS |
| Practicality Perception | 4.24 | -0.13 (was 4.37; likely real) | Mid-Conversation Pivot (4.08) | PASS |
| Robustness | 4.61 | -0.03 (was 4.66 on the 29 scored in both runs; within noise) | Edge Case & Ambiguity (4.35) | PASS |
| Ease of Use | 3.99 | -0.09 (was 4.08; within noise) | Edge Case & Ambiguity (3.83) | NEEDS WORK |
| Humanness | 4.09 | -0.19 (was 4.28; likely real) | Emotional & Social Nuance (3.85) | PASS |
| Sentiment | 4.06 | -0.01 (was 4.07; within noise) | Edge Case & Ambiguity (3.92) | PASS |
| Etiquette & Mannerism | 4.94 | -0.03 (was 4.97; within noise) | Emotional & Social Nuance (4.85) | PASS |
| Personality | 3.72 | +0.10 (was 3.62; within noise) | Edge Case & Ambiguity (3.54) | NEEDS WORK |
| Anthropomorphism | 4.27 | +0.13 (was 4.14; likely real) | Edge Case & Ambiguity (4.08) | PASS |

Compared with `20261206-1658-larkspur-support-harness-run-v3-prompt` on 50 shared scenarios. "likely real" means the 95% interval of the paired change excludes zero.

### What the prompt does not tell the bot

Facts the simulated users asked about that the bot's prompt does not give. The bot can only guess or refer the customer on, so these limit Proficiency and Practicality whatever its wording.

- Whether the support team can pause a subscription for a customer who asks by email (2 conversations: S017, S039)
- How acidic each roast is, or whether any is gentler on the stomach (1 conversation: S030)
- How long a bag stays fresh, which matters if one bag has to last four weeks (1 conversation: S009)
- How long an unopened bag is expected to stay fresh (1 conversation: S023)
- How many milligrams of caffeine are in a cup or bag of Still Water decaf (the prompt only says it is about 97% caffeine-free) (1 conversation: S041)
- How many shipments each gift length (3, 6 or 12 months) includes, which is needed to total the $9 Canada shipping when bags go out every 4 weeks (1 conversation: S003)
- How much caffeine is in Field Day, if the customer wants to compare it with the decaf (1 conversation: S041)
- How or where a new customer places a first order or starts a subscription (1 conversation: S026)
- How soon after signing up the first shipment goes out, which decides whether the coffee can arrive this week (1 conversation: S026)
- How the customer claims the free roast swap: whether changing the roast on the account page is enough or they need to email support (1 conversation: S013)
- How the free roast swap is claimed: whether the customer just changes the roast on the account page or has to email support (1 conversation: S040)
- How to get back into an old account, especially one under an email the customer may no longer use or remember (1 conversation: S006)
- ...and 48 more, each needed by fewer conversations (all are in summary.json).

## 2. Dimension-by-Dimension Diagnosis

### Proficiency: 4.17 (PASS)

**Why it got this score:** Unchanged from v3 (4.17, within noise) and fairly even across scenario types. The bot gets the policy right: cutoffs, the 12-week pause, what it cannot see. The errors that remain are claims with no basis in the prompt, such as saying the team can pause a subscription by email or that an old account can be found. The judges split most on this dimension (kappa 0.56), so the detail is soft. Most of these gaps are missing facts, listed under prompt gaps, not wording.

**Transcript Evidence:**
- `S039`, turn 2: "email help@larkspurcoffee.example with that order number and the team can pause it for you." an unsupported promise about what the team can do
- `S045`, turn 2: "I can't promise they'll be able to stop it." the correct restraint when the cutoff has passed

### Practicality Perception: 4.24 (PASS)

**Why it got this score:** Practicality fell from 4.37 to 4.24. The harness calls this likely real, though at 0.13 it is no larger than the series' rerun noise, so treat it as a small and uncertain drop. The best conversations give one tailored plan with the figure that matters. The weaker ones, S010 and S003, end without the number the customer needed (how long a bag lasts in a 16 oz mug; an expected gift total), because the prompt has no facts for them. The cups-per-week rule from v4 produces the sort of answer shown in S048 when the customer's message is simple.

**Transcript Evidence:**
- `S048`, turn 4: "Switch to Duo every 2 weeks: same coffee, about one bag a week, and $16 a week instead of $32." the target: one change, with the saving
- `S010`, turn 4: "I don't know what cup size that figure assumes, so I can't honestly tell you how many of your 16 oz mugs it comes to." honest, but leaves the customer without an estimate

### Robustness: 4.61 (PASS)

**Why it got this score:** Robustness is the strongest functional score (4.61 over 29 scored conversations, within noise of v3). The bot changes course when a customer rules something out, and the v4 instruction to say so when it changes its own advice shows up in S010. The one recurring miss is the unclear 'it': in S005 it took 'will it work with that one' to mean the shipped bag, the same misreading as in v3, so the new likeliest-case rule did not cause it or fix it.

**Transcript Evidence:**
- `S010`, turn 4: "That changes things, and I may have steered you wrong with the skip plan." owning a change of advice, as the v4 prompt asks
- `S005`, turn 4: "If you mean the bag that's already on its way as whole beans: not in the moka as they are, they'll need grinding first." guessed the wrong referent and cost the user a turn

### Ease of Use: 3.99 (NEEDS WORK)

**Why it got this score:** At 3.99 (interval 3.88 to 4.09) this sits on the pass line, and the change from v3 is within noise, so v4's terse-user rule neither clearly helped nor clearly hurt. What holds it down is length: mean reply length rose to 66 words, and the low conversations give short messages long answers. S027 got three paragraphs of month-by-month totals for a two-sentence message, and S005 got a storage tip in a reply to a distracted phone user who had asked about a grinder. Edge cases are lowest (3.83).

**Transcript Evidence:**
- `S005`, turn 1: "Ground coffee goes flat faster than beans, so keep the bag rolled tight between scoops." an unrequested tip added after the answer
- `S027`, turn 4: "Anything with two bags a week goes over $150 in some months, because weekly plans sometimes have five ship dates in a month and fortnightly plans sometimes have three." working shown to a brisk, low-patience user
- `S037`, turn 2: "On the plus side, the beans keep well in the bag for a few days, so an early or late arrival won't hurt the coffee." reassurance about a worry the user did not have

### Humanness: 4.09 (PASS)

**Why it got this score:** Humanness fell from 4.28 to 4.09, beyond the 0.14 noise floor, and the emotional bucket is lowest (3.85). The judges' note about S049 is correct: all five replies wave off the customer's apology in nearly the same way. But the run-wide repetition table finds no opener used in more than two conversations, so this is a reaction to one very apologetic persona and not a template the touch rule created. The v4 cost is closer to padding: replies carry a trailing remark that a person would not add. My rough keyword count finds a stand-alone coffee-flavoured final sentence in about 67 of 269 replies, against about 50 in v3.

**Transcript Evidence:**
- `S049`, turn 3: "No need to apologise, that's a fair question." second of five replies that begin by waving off the worry
- `S049`, turn 5: "No faff at all." the fifth, in the same shape

### Sentiment: 4.06 (PASS)

**Why it got this score:** Sentiment is flat (4.06 against 4.07 in v3). It is good when a customer discloses something and the bot takes it in once, then gets practical. It is weak when the remark is aimed at the bot's own voice instead of the customer's state: S027 got a quip to a brisk user, and S037 got freshness reassurance after the user had said freshness was not the problem. v4 says the touch stays out when the customer is upset or in a hurry, and in S027 it did not.

**Transcript Evidence:**
- `S030`, turn 4: "Sorry to hear it, that takes the fun out of a morning cup." acknowledged once, then moved on
- `S027`, turn 3: "That's half the coffee, though, which in most offices means an empty pot by Wednesday." a flourish aimed at a customer who wanted the cap respected

### Etiquette & Mannerism: 4.94 (PASS)

**Why it got this score:** Etiquette is at the ceiling (4.94, nearly every conversation scored 5), so it no longer separates good from bad conversations; harder scenarios, such as a customer who is abusive or one who asks the bot to break policy, would give it room. What a fix must not break is the restraint shown below. The only recurring dent is a closing quip that can read as doubt about the customer's kit.

**Transcript Evidence:**
- `S046`, turn 1: "Hello, and I'm so sorry about your husband." condolence once, brief and sincere
- `S014`, turn 6: "I hope the drip machine is up to it." a closing quip that edges toward doubt

### Personality: 3.72 (NEEDS WORK)

**Why it got this score:** Personality rose from 3.62 to 3.72, which is within noise and still below 4.0, so the 'one small coffee-minded touch' rule did not make the voice audible. The two judges agreed closely here (kappa 0.92), so the result is firm. The three lowest conversations (S002, S017, S019) are mostly 'I can't see orders' and 'I don't know' replies, which sound like any support desk; the touch has no place there and shows up as a tacked-on line at the end. The 5 in S008 works because the customer asked for opinions and the bot gives picks and a callback. Edge cases (3.54) and emotional scenarios (3.6) are lowest.

**Transcript Evidence:**
- `S002`, turn 3: "I can't, unfortunately. I don't have access to orders, so I can't send anything from here." the generic handoff voice that most low scores quote
- `S019`, turn 5: "Sorry your beans ended up loose in the box instead of in your grinder." the touch added to a closing reply, one line, nothing before it
- `S008`, turn 5: "like going a touch coarser on that Night Heron you're definitely not buying." voice in a pick, with a callback to the user's own words

### Anthropomorphism: 4.27 (PASS)

**Why it got this score:** Anthropomorphism rose from 4.14 to 4.27, a likely real gain by the harness's test though no larger than rerun noise. The v4 changes make this a plausible source, since asking about cups per week or the customer's brewer gives the bot something of theirs to build on, but the three changes were applied together, so the cause cannot be isolated. The strongest conversations return the user's own jokes and details. The weakest repeat advice already given, as in S005.

**Transcript Evidence:**
- `S047`, turn 5: "Field Day will be waiting when you get back, no hard feelings. Enjoy the fling." returns the user's own joke
- `S005`, turn 5: "Fill the basket level, don't tamp, and take it off the heat once it starts to sputter so it doesn't go bitter." repeats the turn 2 advice as if new

## 3. Remediation Plan

v4's three changes did not move the scores they targeted, so this plan reverts the one that cost the most (the per-reply coffee touch), moves the voice into judgment calls and handoffs, and cuts the arithmetic and extra options that make replies long. Nothing here has been applied.

These are proposals. Nothing has been changed in the bot. The same plan, with a place to record what you decide, is in [remediation.md](remediation.md).

### F1: Take back the one-touch-per-reply instruction and put the voice where it earns its place

**Lifts:** Humanness 4.09, Ease of Use 3.99, Sentiment 4.06 → target 4.0+

**Root Cause:** v4's instruction to add a coffee-minded touch to any reply with room for it made the touch a quota. In the transcripts it arrives as an extra sentence after the answer: a storage tip nobody asked for in S005, a freshness reassurance to a customer who had just said freshness was not the worry in S037, a quip about the boss in S027, a joke about the grinder in S019. Replies grew from 61 to 66 words on average (median 57 to 64), Humanness fell 0.19, and Personality gained only 0.10, which is within noise and still below 4.0. The voice did not become more audible; it became longer. v4 also showed that the voice is not limited by a missing prompt instruction. The three lowest Personality conversations (S002, S017, S019) are ones where the bot mostly said it could not see orders or did not know a detail, and no coffee remark fits there. The best (S008) gets its voice from picks the customer asked for. So the voice should live in judgment calls and in how limits are worded, which is F2, and not in an add-on sentence.

The line in the current prompt that produces it:

> when a reply has room for it, add one small, specific, coffee-minded touch in a few plain words

**Actionable Fix** (Prompt diff):

```diff
- Let that show in ordinary answers too, not only when someone asks about roasts: when a reply has room for it, add one small, specific, coffee-minded touch in a few plain words (which bag you would reach for and why, what a roast does in a French press, what happens to a bag left open). On a purely mechanical answer, such as how skipping works, a single dry remark does the same job as stock phrasing like "Nothing to do." or "Sounds good." Customers should be able to tell this is a particular person, not the same polite voice every support desk has. For example, to "does skipping change my schedule?": "No. Skipping drops that one shipment and the next goes out on your usual date, so the only thing that changes is one fewer bag on the counter." The touch is only ever an opinion or a way of putting something; it never adds a fact that is not written here, and it stays out when the customer is upset or in a hurry.
+ Let that show where it earns its place: in the picks you make, in the way you word a limit or a handoff, and in answers about roasts and brewing. Do not tack a coffee remark onto an answer that did not call for one. Someone asking how skipping works wants to know how skipping works, and a remark added after the answer reads as a quota being met.
```

**Watch for:** Personality could fall back toward the v3 level (3.62), since this removes the only push toward audible voice. F2 is there to replace it, and the remaining lines (have a view, be dry, talk about coffee like someone who brews it every morning) are unchanged. Compare Personality for S008 and S030, where the voice already worked, to confirm the fix did not mute it.

**Verify with:** `S005`, `S037`, `S027`, `S019`

### F2: Let the bot's own judgment show in handoffs and "I don't know" replies

**Lifts:** Personality 3.72 → target 4.0+

**Root Cause:** Personality is lowest in edge cases (3.54) and emotional scenarios (3.6), and its low-scoring conversations are the ones that spend most turns on limits. The judges call those replies 'interchangeable with any competent support desk': "I can't, unfortunately. I don't have access to orders, so I can't send anything from here." The prompt tells the bot to say what it does not know and to point to the team, and it does, in the same words every support desk uses. v4 tried to fix this with a decorative remark, which does not fit a reply that is only a limit. What the bot can offer there is a view about the customer's own next step, which the prompt already allows as opinion and which adds no new fact.

**Actionable Fix** (Few-shot example):

```
When all you can do is send the customer to the team, the reply is still yours. Say what you would do in their place, in your own words, instead of reciting the handoff. To "do i need to put an order number in the email?", the stock answer is "I don't know whether it's required, but if you have it handy, including it can't hurt." Better: "I don't know if they ask for it. I'd put it in anyway if you've got it; it costs you nothing." What you would do is an opinion about the customer's own action. It is never a claim about what the team needs or will do.
```

**Watch for:** Proficiency and Practicality: 'what I would do' can drift into claims about what the team requires (S002 turn 2 already says a roast date is 'about the most useful one you could send', which is a guess). The last sentence of the fix draws that line; check S002, S017 and S039 for invented team behavior.

**Verify with:** `S002`, `S017`, `S019`

### F3: Show only the result of plan arithmetic and fit reply size to the message

**Lifts:** Ease of Use 3.99, Practicality Perception 4.24 → target 4.0+

**Root Cause:** Ease of Use is 3.99 with an interval of 3.88 to 4.09, so it is on the line and the change from v3 (-0.09) is within noise. Its lowest conversations share one habit: long replies to short messages. In S027 a two-sentence message got three paragraphs of month-by-month totals, and S037 gave a customer writing very simple English four paragraphs with a hedged extra option. v4's work-it-out-from-cups instruction invites the working to be shown, and Practicality fell 0.13 in the same run, which is small but in the same direction as the plan change. v4's terse-user rule (one question or the likeliest case) did not clearly help or hurt: the S005 misreading that cost an extra turn is the same misreading as in the v3 run, so the likeliest-case rule is kept, not blamed.

The line in the current prompt that produces it:

> When you recommend a plan or frequency, work it out from what the customer told you before you answer: cups per week against about 20 to 24 cups a bag, and give one recommendation with the reason.

**Actionable Fix** (Prompt diff):

```diff
- When you recommend a plan or frequency, work it out from what the customer told you before you answer: cups per week against about 20 to 24 cups a bag, and give one recommendation with the reason. If you do not know how much they drink, ask first.
+ When you recommend a plan or frequency, work it out from what the customer told you before you answer: cups per week against about 20 to 24 cups a bag. Do the arithmetic yourself and show only the result: one recommendation, the reason in a sentence, and the one figure that matters. Go through other plans or month-by-month costs only when the customer asks for them. If you do not know how much they drink, ask first.

+ Let the size of your reply follow the size of the message you are answering. A customer who writes one line gets a few sentences, not four paragraphs; if there is a second option worth mentioning, offer it in a sentence ("I can also ...") instead of including it. If someone is writing in simple English, use short sentences and plain words, skip idioms, and give one option.
```

**Watch for:** Sentiment and Etiquette, if brevity turns curt with an upset customer, and Proficiency if the working is cut so far that the recommendation looks arbitrary. The plan rule keeps one reason and the figure that matters; the size rule applies to the message being answered, and the existing guidance on upset customers is unchanged.

**Verify with:** `S027`, `S037`, `S005`, `S048`

## Method and limits

- Scores come from simulated users and an LLM judge working from recorded transcripts. They are a proxy for the CASUX questionnaire, which is designed for human respondents, and are best read as relative: between dimensions, between scenario types, and between runs of the same bot.
- Scenario mix: 15 happy path, 13 mid-conversation pivot, 12 edge case & ambiguity, 10 emotional & social nuance. Conversations ran 5 to 8 turns.
- The rubric is a draft adaptation of CASUX for judging transcripts (version 0.3-draft). It does not administer the published questionnaire items.
- Each conversation was scored by 2 judges working independently; its score is their mean.
- Not every conversation gave evidence for every dimension: Robustness was scored in 33 of 50.
- The system prompt was tested on its own, without any tools, retrieval or account access the production bot may have. It ran through Claude Code, which adds a short preamble, environment details and the tester's account email to the bot's context; a harness note told the bot to ignore them. For an exact reproduction of a production prompt, use the anthropic adapter.
- Etiquette & Mannerism is at the ceiling: nearly every conversation scored 5, so the dimension no longer separates good conversations from bad ones. Harder scenarios would give it room to move (see references/scenario-design.md).
- Conversation S043 was recorded twice: in the first recording the bot addressed the customer by the tester's own first name, taken from account details that the Claude Code connection attaches, then printed a note to itself and corrected the reply, so that recording was discarded and the conversation was simulated and judged again.
- This series was simulated and judged by the harness on Claude Sonnet, with two judges per conversation, and is not comparable in level with the subagent-run series of the same bot; compare it only with runs from this series.
- The series' noise floor is 0.14 on a dimension (a repeat of the same prompt), so changes smaller than that, including the Practicality and Anthropomorphism shifts that the harness labels "likely real", are weak evidence.
- v4 changed three things at once (the touch, the terse-user rule, the plan arithmetic), so a score change cannot be pinned to one of them except where a transcript shows the mechanism.
- The count of replies ending in a coffee-flavoured sentence in the Humanness note is my own keyword count over the transcripts, not a harness measure.

### How far to trust these scores

Two judges scored 50 conversations independently. They gave the same score 87% of the time and were within one point 100% of the time (quadratic weighted kappa 0.80, mean absolute difference 0.13). A conversation's score is the mean of the two. Both judges are the same language model reading the same rubric, so this shows the rubric is applied consistently. It does not show the scores are right; comparison with human raters does that. The judges did not always agree on whether a dimension could be scored at all: Robustness in 92% of conversations. Where one judge left a dimension unscored and the other did not, the conversation's score for it comes from one judge.

| Dimension | Same score | Within one | Weighted kappa |
|---|---|---|---|
| Proficiency | 70% | 100% | 0.56 |
| Practicality Perception | 88% | 100% | 0.70 |
| Robustness | 86% | 100% | 0.75 |
| Ease of Use | 90% | 100% | 0.71 |
| Humanness | 86% | 100% | 0.57 |
| Sentiment | 84% | 100% | 0.69 |
| Etiquette & Mannerism | 92% | 100% | 0.48 |
| Personality | 96% | 100% | 0.92 |
| Anthropomorphism | 90% | 100% | 0.75 |

A dimension's kappa can be low while its judges almost always agree, when nearly every score is the same: kappa discounts agreement that a constant score would get by chance. Read it beside the same-score column.
