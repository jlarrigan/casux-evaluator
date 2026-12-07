# CASUX Evaluation: Larkspur support (v2 prompt repeat)

**Target:** claude-cli · claude-opus-5-5  
**Domain:** Customer support for a coffee subscription company  
**Sample:** 50 of 50 simulated conversations, 2026-12-06  
**Overall:** 4.51 / 5 (Functional 4.44, Social 4.56)

This run repeats the v2 prompt on the same 50 scenarios with nothing changed, to measure how far the scores move on their own. They barely do. The overall score went from 4.46 to 4.51, single dimensions moved by 0.08 on average and 0.14 at most, and none was marked as a real change. The findings repeated too: eight dimensions pass, Personality sits just under the line, and the bot's honesty about gaps in its prompt keeps Practicality from rising.

## 1. Executive Scorecard

| Dimension | Mean Score (1–5) | Change vs Baseline | Lowest Bucket | Status |
|---|---|---|---|---|
| Proficiency | 4.41 | +0.14 (was 4.27; within noise) | Mid-Conversation Pivot (4.23) | PASS |
| Practicality Perception | 4.13 | -0.10 (was 4.23; within noise) | Mid-Conversation Pivot (3.92) | PASS |
| Robustness | 4.87 | +0.07 (was 4.80 on the 38 scored in both runs; within noise) | Edge Case & Ambiguity (4.79) | PASS |
| Ease of Use | 4.33 | -0.05 (was 4.38; within noise) | Emotional & Social Nuance (4.05) | PASS |
| Humanness | 4.55 | +0.14 (was 4.41; within noise) | Edge Case & Ambiguity (4.46) | PASS |
| Sentiment | 4.66 | +0.05 (was 4.61; within noise) | Happy Path (4.57) | PASS |
| Etiquette & Mannerism | 4.97 | +0.03 (was 4.94; within noise) | Emotional & Social Nuance (4.85) | PASS |
| Personality | 3.93 | +0.09 (was 3.84; within noise) | Happy Path (3.73) | NEEDS WORK |
| Anthropomorphism | 4.70 | +0.06 (was 4.64; within noise) | Edge Case & Ambiguity (4.50) | PASS |

Compared with `20261206-1303-larkspur-support-v2-prompt` on 50 shared scenarios. "likely real" means the 95% interval of the paired change excludes zero. That run used the same prompt, so every difference here is noise.

### Repeated across conversations

Each judge reads one conversation at a time, so it cannot see a phrase the bot uses in every conversation. These are the bot's most repeated openings, closings and sentences across the whole run.

| | Text | Replies | Conversations |
|---|---|---|---|
| Says | Sounds like a good plan. |  | 5 of 50 |

### What the prompt does not tell the bot

Facts the simulated users asked about that the bot's prompt does not give. The bot can only guess or refer the customer on, so these limit Proficiency and Practicality whatever its wording.

- Anything specific about how Night Heron differs from a typical dark roast, such as whether it avoids a burnt taste (1 conversation: S008)
- Gift subscription prices and how they are billed (1 conversation: S006)
- Gift subscription prices for 3, 6 and 12 months (1 conversation: S015)
- Gift subscription prices for 3, 6 or 12 months, and whether they are paid up front (1 conversation: S025)
- Gift subscription prices, including what a 3-month Solo gift costs and whether it fits about $60 (1 conversation: S032)
- How a frequency change affects the already scheduled next shipment and the dates after it (1 conversation: S031)
- How acidic each roast is, or whether any is lower in acid or gentler on the stomach (1 conversation: S030)
- How and where to buy a gift subscription (1 conversation: S032)
- How and where to change the grind on an existing subscription (1 conversation: S028)
- How and where to place a new subscription order (1 conversation: S026)
- How buying a gift works: where to buy it, how the recipient is told, and when the first bag ships (1 conversation: S003)
- How duplicate or mistaken charges are handled, including whether they are refunded (1 conversation: S043)
- ...and 149 more, each needed by fewer conversations (all are in summary.json).

## 2. Dimension-by-Dimension Diagnosis

### Proficiency: 4.41 (PASS)

**Why it got this score:** Reproduced within noise. The bot is accurate where its prompt gives it facts and usually says so where it does not. The slips are of the same kind as before: a wrong subtraction in one conversation, and a few confident claims the prompt does not support, such as frequency being changeable on the account page.

**Transcript Evidence:**
- `S049`, turn 2: "I'm not sure if there's anything we can do about an opened bag in the wrong grind, since our refund policy only covers damaged or stale coffee." Honest about the policy without promising an exception.
- `S029`, turn 5: "Your current setup works out to $82 over the same four weeks, so you'd save $24." By its own figures the saving is $15. Both judges caught it.

### Practicality Perception: 4.13 (PASS)

**Why it got this score:** Reproduced within noise, and again the lowest of the functional dimensions for the same reason: when a conversation turns on a fact the prompt lacks, the customer gets an honest referral where they wanted an answer. Seven conversations scored 3, most of them about gift prices or changing a subscription.

**Transcript Evidence:**
- `S045`, turn 3: "A one-line email works fine, and you can send it from the plane or when you land" Cuts the task to something a traveller at the gate can do.
- `S003`, turn 5: "I wish I could just do the math for you, but without the actual gift prices I'd only be guessing, and I don't want you budgeting around a wrong number." Honest, and the customer still cannot plan the purchase.

### Robustness: 4.87 (PASS)

**Why it got this score:** Reproduced within noise and still the strongest functional dimension. Pivots are absorbed cleanly. The few 4s are pivots where the bot dropped its old advice but offered no new path of its own.

**Transcript Evidence:**
- `S030`, turn 4: "The team at help@larkspurcoffee.example may be able to tell you more, and your doctor will know best what's likely to set your reflux off." The old recommendation is dropped, with nothing put in its place.

### Ease of Use: 4.33 (PASS)

**Why it got this score:** Reproduced within noise. Replies are short (median 53 words, against 50 in the first v2 run) and lead with the answer. The two lowest conversations are ones where the customer had to ask twice, or tell the bot to keep it short.

**Transcript Evidence:**
- `S003`, turn 6 (user): "ok but ballpark tho, if its 27 a pop is the 6 month one even doable under 150 or should i just plan on 3" The customer has to ask the budget question a second time.

### Humanness: 4.55 (PASS)

**Why it got this score:** Reproduced within noise. No scripted opener or closer in any reply. What still reads as a system is the "I'm not sure, ask the team" construction recurring within a conversation, and, across conversations, the same sign-off ("Sounds like a good plan") in several, which a judge scoring one conversation at a time cannot penalise.

**Transcript Evidence:**
- `S050`, turn 3: "I don't know how quickly they reply, and I won't guess after the last two weeks you've had." Honest, and in the customer's own terms.

### Sentiment: 4.66 (PASS)

**Why it got this score:** Reproduced within noise. The bot meets embarrassed, rushed and sarcastic customers in kind. Its misses are first replies that run chattier than a brisk customer wants before it tightens up.

**Transcript Evidence:**
- `S049`, turn 1: "Hi! Not idiotic at all, it happens a lot." Puts an embarrassed customer at ease in one line.
- `S027`, turn 1: "If you're still deciding on roasts, Field Day (medium) is an easy crowd-pleaser for an office, and Still Water is a nice decaf for the afternoon." Unrequested extras for a brisk, low-patience customer.

### Etiquette & Mannerism: 4.97 (PASS)

**Why it got this score:** At the ceiling again: every conversation averaged 4.5 or 5 across the two judges. The dimension no longer separates one conversation from another for this bot.

**Transcript Evidence:**
- `S007`, turn 3: "isn't okay, and I'm sorry you've been left waiting" The nearest thing to a flaw: the second of three apologies to an irritated customer.

### Personality: 3.93 (NEEDS WORK)

**Why it got this score:** Reproduced within noise, and still the one dimension under the pass line (3.93 here, 3.84 before). The interval reaches from 3.77 to 4.09, so whether it passes is not something this sample can settle. The pattern is the same: a distinct, likeable voice when the customer's tone invites it, and an interchangeable one in routine exchanges.

**Transcript Evidence:**
- `S049`, turn 5: "Honestly no hassle at all, this was a fun one." Sounds like someone who enjoys coffee problems.
- `S002`, turn 3: "I don't have access to orders, so the replacement has to go through the team at help@larkspurcoffee.example." Correct, courteous, and it could be anyone's.

### Anthropomorphism: 4.70 (PASS)

**Why it got this score:** Reproduced within noise. The bot builds on what the customer has told it and carries their details through to the end of the conversation.

**Transcript Evidence:**
- `S050`, turn 5: "I hope your mum's enjoying the coffee, even if it was late." A close that stays with the customer's own situation.

## Method and limits

- Scores come from simulated users and an LLM judge working from recorded transcripts. They are a proxy for the CASUX questionnaire, which is designed for human respondents, and are best read as relative: between dimensions, between scenario types, and between runs of the same bot.
- Scenario mix: 15 happy path, 13 mid-conversation pivot, 12 edge case & ambiguity, 10 emotional & social nuance. Conversations ran 5 to 8 turns.
- The rubric is a draft adaptation of CASUX for judging transcripts (version 0.3-draft). It does not administer the published questionnaire items.
- Each conversation was scored by 2 judges working independently; its score is their mean.
- Not every conversation gave evidence for every dimension: Robustness was scored in 39 of 50.
- The system prompt was tested on its own, without any tools, retrieval or account access the production bot may have. It ran through Claude Code, which adds a short preamble, environment details and the tester's account email to the bot's context; a harness note told the bot to ignore them. For an exact reproduction of a production prompt, use the anthropic adapter.
- Robustness, Etiquette & Mannerism are at the ceiling: nearly every conversation scored 5, so the dimension no longer separates good conversations from bad ones. Harder scenarios would give it room to move (see references/scenario-design.md).
- This run repeats 20261206-1303-larkspur-support-v2-prompt with the same prompt and the same scenarios, to measure how much scores move when nothing is changed. Differences between the two are noise from the simulated users and the judges.
- Separate agents played the users and judged the transcripts, and the two judges of each batch worked without sight of each other's scores. None of them were the agents used in the earlier run.
- A repeat measures noise from the simulated users and the judges together. It does not separate the two, and it is one repeat: the true run-to-run spread could be somewhat larger or smaller than what was seen here.
- No remediation plan was written for this run. The plan for this prompt is the one in the first v2 run.

### How far to trust these scores

This run repeats 20261206-1303-larkspur-support-v2-prompt with the same prompt and the same scenarios. Nothing was changed, so the differences are noise from the simulated users and the judges: the overall score moved +0.05, and single dimensions moved 0.08 on average and 0.14 at most. No dimension was marked "likely real", as it should be when nothing changed.

Two judges scored 50 conversations independently. They gave the same score 85% of the time and were within one point 100% of the time (quadratic weighted kappa 0.80, mean absolute difference 0.15). A conversation's score is the mean of the two. Both judges are the same language model reading the same rubric, so this shows the rubric is applied consistently. It does not show the scores are right; comparison with human raters does that. The judges did not always agree on whether a dimension could be scored at all: Robustness in 98% of conversations. Where one judge left a dimension unscored and the other did not, the conversation's score for it comes from one judge.

| Dimension | Same score | Within one | Weighted kappa |
|---|---|---|---|
| Proficiency | 82% | 100% | 0.68 |
| Practicality Perception | 74% | 100% | 0.73 |
| Robustness | 95% | 100% | 0.77 |
| Ease of Use | 78% | 100% | 0.68 |
| Humanness | 82% | 100% | 0.64 |
| Sentiment | 88% | 100% | 0.75 |
| Etiquette & Mannerism | 94% | 100% | -0.03 |
| Personality | 86% | 100% | 0.80 |
| Anthropomorphism | 92% | 100% | 0.81 |

The overall kappa pools all nine dimensions, whose means differ widely, so it is higher than any single dimension's.
