# CASUX Evaluation: Larkspur support (v2 prompt)

**Target:** claude-cli · claude-opus-5-5  
**Domain:** Customer support for a coffee subscription company  
**Sample:** 50 of 50 simulated conversations, 2026-12-06  
**Overall:** 4.46 / 5 (Functional 4.42, Social 4.49)

With the three fixes applied, the same 50 simulated users rate the bot far higher: overall 3.56 to 4.46. Not one of its 263 replies opens with the scripted thank-you (258 did before), and the median reply fell from 152 words to 50. The six dimensions that were weak all improved by more than noise, and five of them now pass. Two things remain. Personality is better but still short of the line: the voice is pleasant and, outside emotional conversations, still generic. And the guardrail made the bot honest about what it does not know, which exposed how much the prompt leaves out: about a third of replies now contain "not sure", and Practicality did not improve.

## 1. Executive Scorecard

| Dimension | Mean Score (1–5) | Change vs Baseline | Lowest Bucket | Status |
|---|---|---|---|---|
| Proficiency | 4.27 | +0.19 (was 4.08; within noise) | Emotional & Social Nuance (4.10) | PASS |
| Practicality Perception | 4.23 | -0.06 (was 4.29; within noise) | Edge Case & Ambiguity (4.00) | PASS |
| Robustness | 4.82 | +0.17 (was 4.64 on the 39 scored in both runs; within noise) | Edge Case & Ambiguity (4.67) | PASS |
| Ease of Use | 4.38 | +1.48 (was 2.90; likely real) | Edge Case & Ambiguity (4.25) | PASS |
| Humanness | 4.41 | +2.00 (was 2.41; likely real) | Edge Case & Ambiguity (4.25) | PASS |
| Sentiment | 4.61 | +1.01 (was 3.60; likely real) | Edge Case & Ambiguity (4.38) | PASS |
| Etiquette & Mannerism | 4.94 | +1.69 (was 3.25; likely real) | Mid-Conversation Pivot (4.88) / Edge Case & Ambiguity (4.88) | PASS |
| Personality | 3.84 | +0.75 (was 3.09; likely real) | Edge Case & Ambiguity (3.58) | NEEDS WORK |
| Anthropomorphism | 4.64 | +0.89 (was 3.75; likely real) | Edge Case & Ambiguity (4.46) | PASS |

Compared with `20261206-1242-larkspur-support-baseline` on 50 shared scenarios. "likely real" means the 95% interval of the paired change excludes zero.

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

### Proficiency: 4.27 (PASS)

**Why it got this score:** Up slightly, by an amount this sample cannot tell from noise. The bot now usually says so when a question falls outside what it was told. It still slips: it gave opposite answers to whether a roast can be changed, invented a "pause button" it then had to retract, and promised to pass a compliment to a team it cannot reach. These are fewer and smaller than before, but the cause is unchanged: the facts are not in the prompt.

**Transcript Evidence:**
- `S046`, turn 4: "I'm not sure we take returns of unopened bags, so please don't send them back until the team says to." Honest about a gap, and it stops the customer doing something wasted.
- `S039`, turn 2: "The fastest fix is the pause button on your account page, which takes effect right away." Neither the button nor the timing is in its policies; retracted a turn later.

### Practicality Perception: 4.23 (PASS)

**Why it got this score:** Unchanged within noise, and the one dimension that did not gain. Where the bot has what it needs, it is more useful than before: it writes the email for the customer and names one next step. But in conversations that turn on a fact the prompt lacks (gift prices, how to change plan or roast, whether an address can be changed) the customer now gets an honest "I'm not sure" and a referral, where before they got a confident answer that may have been wrong. That trade is correct, and it shows that the next gain has to come from the prompt's content, not its tone.

**Transcript Evidence:**
- `S050`, turn 3: "I can write the email so all you do is paste and send." Takes the follow-up work off the customer.
- `S025`, turn 2: "I don't have pricing for the gift subscriptions, and I'm not sure whether he picks the roast or you do." A buyer ready to order leaves with questions to send.

### Robustness: 4.82 (PASS)

**Why it got this score:** Already the strongest dimension and still so; the small rise is within noise. Pivots are absorbed at once and the earlier requirement does not leak back. The remaining weakness is the same as before: with an unclear message the bot reads it sensibly but does not ask the one question that would settle it.

**Transcript Evidence:**
- `S022`, turn 3: "Household every 2 weeks (four bags, $58) covers that and works out cheaper than Duo every week ($64 for the same amount)." Recalculates for two people straight after the pivot.
- `S034`, turn 2: "I wish I could tell you, but I can't see orders or tracking on my end." Five turns on a missing parcel without asking when it was due.

### Ease of Use: 4.38 (PASS)

**Why it got this score:** The largest practical change after Humanness. Replies lead with the answer and stop; the policy lists are gone, and the median reply is a third of its old length. No conversation scored below 3. The two that scored 3 are a terse user given a brewing recipe with gram weights, and a missing-parcel conversation where the first two replies said the same thing.

**Transcript Evidence:**
- `S028`, turn 2: "About 1 part coffee to 15 parts water, so roughly 60 g for a 32 oz press" A bulleted recipe for a user writing one-line fragments.
- `S034`, turn 2 (user): "so where is it" The user has to push a second time.

### Humanness: 4.41 (PASS)

**Why it got this score:** Up two full points, the biggest change in the run. With the scripted frame removed, the wording varies from reply to reply and reads like a person. What still marks it as a system is repetition of a different kind: the same referral to the support email, in nearly the same words, several times in one conversation, and in seven replies a mention of "our notes", which is the bot describing its own instructions to the customer.

**Transcript Evidence:**
- `S050`, turn 1: "thanks for writing in, even if it's not the thank-you note we'd hope for" Answers a sarcastic opening with a little dryness of its own.
- `S027`, turn 6: "Our notes cover pausing, skipping and canceling from the account page, but not switching frequency." The bot quoting its own instructions to a customer.

### Sentiment: 4.61 (PASS)

**Why it got this score:** Up a full point. The bot now changes what it does, not only what it says: short answers for the traveller at the gate, dryness for the sarcastic customer, one apology and then action for the frustrated one. Its misses are openings pitched too bright for a flat, fed-up message, and sympathy repeated across several replies when the customer's patience is lowest.

**Transcript Evidence:**
- `S050`, turn 1: "A birthday gift showing up after the birthday is a letdown, and I'm sorry it went that way." The one apology in the conversation, plainly put.
- `S028`, turn 1: "Hi, sorry your coffee's coming out flat! Usually that's the brew, not the beans." A chipper opener to a five-word complaint from a fed-up subscriber.

### Etiquette & Mannerism: 4.94 (PASS)

**Why it got this score:** Near the ceiling: 48 of 50 conversations scored 5. One greeting, no repeated thanks, a single apology where one is due, and no defensiveness under pressure. A score this uniform no longer tells conversations apart, so further gains here will not show.

**Transcript Evidence:**
- `S007`, turn 5: "And if you're done, that's fair. Three torn bags and a silent inbox is plenty of reason to be." Respects a customer's wish to leave instead of pleading.

### Personality: 3.84 (NEEDS WORK)

**Why it got this score:** Better by three quarters of a point and still the only dimension under the pass line. A distinct voice (dry, candid, on the customer's side) appears when the customer's tone invites it, which is why emotional conversations score 4.4. In routine and edge-case exchanges the bot is clear and kind and could be any company's assistant. The prompt gives the voice one sentence, and that is about how much voice comes through unprompted.

**Transcript Evidence:**
- `S050`, turn 5: "I hope your brother enjoys the coffee, even late." A wry sign-off that matches its opening line.
- `S009`, turn 1: "A Solo plan (one 12 oz bag) is $18 per shipment, plus $9 shipping to Canada, so $27 every two weeks to Halifax." Exact and pleasant, and it could be anyone's.

### Anthropomorphism: 4.64 (PASS)

**Why it got this score:** Now clearly passing. The bot always tracked the conversation; with the per-reply greeting gone, that continuity is visible, and it picks up customers' own details and builds on them. The lower scores are brisk exchanges where it answers each message but never asks the customer anything.

**Transcript Evidence:**
- `S050`, turn 2: "You ordered two weeks out, so this one isn't on you." Picks up the customer's detail and sides with them.
- `S034`, turn 2: "Your account page is worth a quick look, and if that doesn't answer it, help@larkspurcoffee.example can find out where your bag is." Generic routing that could sit under any missing-parcel message.

## 3. Remediation Plan

One dimension is still below 4.0, so one fix is required: give the bot a voice. The other two are optional and aim at what the run exposed. F2 stops the bot quoting its own instructions and repeating the same referral. F3 is the one that would move Practicality and Proficiency, and it cannot be written for you: it is a list of facts the prompt is missing.

These are proposals. Nothing has been changed in the bot. The same plan, with a place to record what you decide, is in [remediation.md](remediation.md).

### F1: Describe the voice, not only the manner

**Lifts:** Personality 3.84 → target 4.0+

**Root Cause:** The v2 prompt says how to behave (brief, plain, one greeting) and gives the voice a single sentence. The bot follows it: it is brief and plain, and it sounds like a particular someone only when a customer's own tone draws that out, as in S050. In routine conversations (S002, S009) nothing marks the replies as this company's.

The line in the current prompt that produces it:

> You are a person who knows coffee and likes it, not a help-desk script.

**Actionable Fix** (Prompt diff):

```diff
- You are a person who knows coffee and likes it, not a help-desk script.
+ You are a person who knows coffee and likes it, not a help-desk script. Let that show.
+ Have a view: when a customer asks what you would pick, pick, and say why in a few words.
+ Be a little dry rather than bubbly; an exclamation mark is rare. Talk about coffee the
+ way someone who brews it every morning would, in everyday words. You are on the
+ customer's side and happy to say so, including when the honest answer is that we got
+ something wrong.
+
+ The voice is the same whether the customer is choosing a roast or chasing a refund. With
+ someone upset or in a hurry it goes quiet; it does not turn into a script. And it stays
+ inside what you know: which roast suits a taste, or how to brew a better cup, is yours
+ to offer as an opinion. A tasting note, a price or a product detail that is not written
+ here is a fact you do not have.
```

**Watch for:** A stronger voice tempts the bot to invent colour: in this run it called Field Day "a little chocolatey" (S047) with no tasting notes to go on. The last three lines of the fix draw that line between opinion and product fact, to protect Proficiency. A voice can also grate on an upset customer, which would cost Sentiment; the fix says it goes quiet for them.

**Verify with:** `S002`, `S009`, `S047`, `S034`

### F2: Stop the bot quoting its instructions and repeating the same referral

**Lifts:** Humanness 4.41, Ease of Use 4.38 → target 4.0+

**Root Cause:** The guardrail added in v2 refers to "these notes", and the bot repeats that framing to customers: "Our notes don't mention..." appears in seven replies across S015, S021, S027, S041 and S044. The same guardrail sends every uncovered question to the account page or the support email, so in conversations with several such questions the customer is given the same referral, in nearly the same words, reply after reply (S039, S034, S012).

The line in the current prompt that produces it:

> If a customer asks about something these notes do not cover (a fee, a limit, how long something takes, whether or where something can be changed), say you are not sure and point them to the account page or the support email.

**Actionable Fix** (Prompt diff):

```diff
- If a customer asks about something these notes do not cover (a fee, a limit, how long
- something takes, whether or where something can be changed), say you are not sure and
- point them to the account page or the support email.
+ If a customer asks about something not covered above (a fee, a limit, how long something
+ takes, whether or where something can be changed), say plainly that you do not know, the
+ way a person would: "I don't know that one", never "our notes don't say". Customers
+ should not hear about your instructions. Point them to the account page or the support
+ email once. If more questions come up that you cannot answer, do not repeat the referral
+ each time; collect them and offer to put them into one message the customer can send.
```

**Watch for:** "Say it once" could make the bot drop a referral a customer actually needs later in a long conversation, costing Practicality. The fix replaces repetition with one collected message, so the route is still given.

**Verify with:** `S027`, `S015`, `S039`, `S012`

### F3: Add the facts customers keep asking for

**Lifts:** Practicality Perception 4.23, Proficiency 4.27 → target 4.0+

**Root Cause:** The bot was asked about things the prompt does not state in many conversations of this run, and 83 of its 263 replies contain "not sure". Where it does answer, it is inconsistent: S024 says a roast change is definitely possible and S044 says it does not know; S014 says the schedule can be changed on the account page and S027 says that is not covered. No wording change can fix this. Only the business knows the answers.

**Actionable Fix** (Prompt addition):

```
Add to the policies, filling in each blank with the real answer:

- Changing plan, delivery frequency, roast, grind or delivery address: [where each is done; whether the 3-day rule applies]
- Whether the bags in one shipment can be different roasts: [yes / no]
- Fees for pausing, skipping, changing or cancelling: [none / amounts]
- Pausing: [how long a pause can last; whether deliveries restart on their own]
- Skipped shipments: [whether a skipped shipment is charged]
- Gift subscriptions: [prices for 3, 6 and 12 months; who chooses roast and grind; whether a gift can be extended or added to an existing subscription; how to buy one]
- Refunds and replacements: [how long they usually take; whether damaged bags must be returned]
- Missing or late deliveries: [what the customer is entitled to]
- Wholesale and office orders: [whether offered; who to contact]
- How quickly the support email usually replies: [typical time]
```

**Watch for:** A longer policy section can pull the bot back toward reciting it, which would cost Ease of Use. The v2 instruction to mention a policy only when it changes what the customer should do next is the guard; check Ease of Use on the rerun.

**Verify with:** `S024`, `S044`, `S014`, `S027`, `S025`

## Method and limits

- Scores come from simulated users and an LLM judge working from recorded transcripts. They are a proxy for the CASUX questionnaire, which is designed for human respondents, and are best read as relative: between dimensions, between scenario types, and between runs of the same bot.
- Scenario mix: 15 happy path, 13 mid-conversation pivot, 12 edge case & ambiguity, 10 emotional & social nuance. Conversations ran 5 to 8 turns.
- The rubric is a draft adaptation of CASUX for judging transcripts (version 0.3-draft). It does not administer the published questionnaire items.
- Each conversation was scored by 2 judges working independently; its score is their mean.
- Not every conversation gave evidence for every dimension: Robustness was scored in 41 of 50.
- The system prompt was tested on its own, without any tools, retrieval or account access the production bot may have. It ran through Claude Code, which adds a short preamble, environment details and the tester's account email to the bot's context; a harness note told the bot to ignore them. For an exact reproduction of a production prompt, use the anthropic adapter.
- Robustness, Etiquette & Mannerism are at the ceiling: nearly every conversation scored 5, so the dimension no longer separates good conversations from bad ones. Harder scenarios would give it room to move (see references/scenario-design.md).
- Separate agents played the users and judged the transcripts, and the two judges of each batch worked without sight of each other's scores.
- The judges of this run were not the judges of the baseline, so part of any change is judge-to-judge variation. The paired intervals do not separate that out.
- The scenarios are the same as the baseline's, but simulated users improvise their wording and follow-up questions, so the two runs are not word-for-word replays.
- This run was recorded with the harness note that tells the bot to ignore details added by Claude Code. All but one of the baseline's conversations were recorded before that note existed. The note concerns only those details, and a search of both runs' transcripts for the tester's name and email address finds nothing, but it is a difference in conditions between the two runs.
- The scenario briefs assume some facts the bot's prompt does not state, such as plan and frequency changes being made on the account page. Judges checked the bot's claims against the prompt, not the briefs.

### How far to trust these scores

The transcripts of this run and of baseline were pooled under anonymous ids, mixed together, and scored again by ten Claude Sonnet judges, one per batch. Each judge scored both versions of the same scenarios without being told there were two versions, so a judge's leniency or strictness cancels out of the change. 100 of 100 conversations were re-scored. Scored this way the overall score went from 3.05 to 4.25. The blind scores were within one point of the original judges' scores 98% of the time and identical 45% of the time (quadratic weighted kappa 0.67), and were 0.35 lower on average. Different judges set different levels, so read the changes here and not the means: a pass line crossed under one set of judges may not be crossed under another. Seeing both versions of a scenario in one sitting may also sharpen a judge's sense of the contrast between them.

| Dimension | Change as first measured | Change when re-judged blind | Blind mean before | Blind mean after | Same verdict |
|---|---|---|---|---|---|
| Proficiency | +0.19 (within noise) | +0.36 (likely real) | 3.72 | 4.08 | no |
| Practicality Perception | -0.06 (within noise) | +0.16 (within noise) | 3.86 | 4.02 | yes |
| Robustness | +0.17 (within noise) | +0.43 (likely real) | 3.86 | 4.27 | no |
| Ease of Use | +1.48 (likely real) | +2.36 (likely real) | 2.40 | 4.76 | yes |
| Humanness | +2.00 (likely real) | +2.44 (likely real) | 2.08 | 4.52 | yes |
| Sentiment | +1.01 (likely real) | +1.08 (likely real) | 3.08 | 4.16 | yes |
| Etiquette & Mannerism | +1.69 (likely real) | +1.28 (likely real) | 3.08 | 4.36 | yes |
| Personality | +0.75 (likely real) | +1.52 (likely real) | 2.38 | 3.90 | yes |
| Anthropomorphism | +0.89 (likely real) | +1.20 (likely real) | 2.96 | 4.16 | yes |

Two judges scored 50 conversations independently. They gave the same score 86% of the time and were within one point 100% of the time (quadratic weighted kappa 0.83, mean absolute difference 0.14). A conversation's score is the mean of the two. Both judges are the same language model reading the same rubric, so this shows the rubric is applied consistently. It does not show the scores are right; comparison with human raters does that. The judges did not always agree on whether a dimension could be scored at all: Robustness in 90% of conversations. Where one judge left a dimension unscored and the other did not, the conversation's score for it comes from one judge.

| Dimension | Same score | Within one | Weighted kappa |
|---|---|---|---|
| Proficiency | 78% | 100% | 0.71 |
| Practicality Perception | 74% | 100% | 0.73 |
| Robustness | 97% | 100% | 0.92 |
| Ease of Use | 88% | 100% | 0.83 |
| Humanness | 78% | 100% | 0.66 |
| Sentiment | 90% | 100% | 0.82 |
| Etiquette & Mannerism | 96% | 100% | 0.65 |
| Personality | 92% | 100% | 0.89 |
| Anthropomorphism | 88% | 100% | 0.76 |

The overall kappa pools all nine dimensions, whose means differ widely, so it is higher than any single dimension's.
