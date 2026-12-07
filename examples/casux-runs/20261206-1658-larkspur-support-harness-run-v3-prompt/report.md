# CASUX Evaluation: Larkspur support (harness-run) (v3 prompt)

**Target:** claude-cli · claude-opus-5-5  
**Domain:** Customer support for a coffee subscription company  
**Sample:** 50 of 50 simulated conversations, 2026-12-06  
**Overall:** 4.27 / 5 (Functional 4.33, Social 4.22)

v3 is a clear step up from v2 on Practicality (+0.59) and Personality (+0.36): the added facts let the bot answer instead of saying it does not know, and the voice paragraph produced a recognisable dry coffee-drinker in conversations that invite it. Personality is still the only dimension under 4.0 (3.62), because the voice disappears in plain account questions, and the next most worth fixing is how the bot treats terse users and reuses the 3-day rule. Damage concentrates in edge-case and pivot conversations.

## 1. Executive Scorecard

| Dimension | Mean Score (1–5) | Change vs Baseline | Lowest Bucket | Status |
|---|---|---|---|---|
| Proficiency | 4.17 | +0.08 (was 4.09; within noise) | Emotional & Social Nuance (4.10) | PASS |
| Practicality Perception | 4.37 | +0.59 (was 3.78; likely real) | Mid-Conversation Pivot (4.04) | PASS |
| Robustness | 4.70 | +0.09 (was 4.66 on the 28 scored in both runs; within noise) | Edge Case & Ambiguity (4.38) | PASS |
| Ease of Use | 4.08 | +0.01 (was 4.07; within noise) | Emotional & Social Nuance (4.05) | PASS |
| Humanness | 4.28 | +0.16 (was 4.12; likely real) | Edge Case & Ambiguity (4.12) | PASS |
| Sentiment | 4.07 | -0.09 (was 4.16; within noise) | Mid-Conversation Pivot (3.92) / Edge Case & Ambiguity (3.92) | PASS |
| Etiquette & Mannerism | 4.97 | -0.03 (was 5.00; within noise) | Happy Path (4.93) | PASS |
| Personality | 3.62 | +0.36 (was 3.26; likely real) | Edge Case & Ambiguity (3.42) | NEEDS WORK |
| Anthropomorphism | 4.14 | +0.08 (was 4.06; within noise) | Edge Case & Ambiguity (4.00) | PASS |

Compared with `20261206-1647-larkspur-support-harness-run-v2-prompt-repeat` on 50 shared scenarios. "likely real" means the 95% interval of the paired change excludes zero.

### What the prompt does not tell the bot

Facts the simulated users asked about that the bot's prompt does not give. The bot can only guess or refer the customer on, so these limit Proficiency and Practicality whatever its wording.

- How a customer claims the free roast swap: by changing the roast on the account page or by emailing support (1 conversation: S013)
- How acidic each roast is, or which roast is gentlest on the stomach (1 conversation: S030)
- How long the team takes to issue a refund after the customer asks for one (1 conversation: S019)
- How many milligrams of caffeine are in a cup of Still Water decaf (the prompt only says it is about 97% caffeine-free) (1 conversation: S041)
- How many shipments each gift length (3, 6 or 12 months) includes, which sets the total Canada shipping (1 conversation: S003)
- How much caffeine each of the non-decaf roasts has, if "strongest" means caffeine (1 conversation: S030)
- How or where a new customer places a subscription order (1 conversation: S026)
- How soon after purchase a gift subscription's first bag ships (1 conversation: S050)
- How soon the first shipment of a new subscription goes out, which decides whether the coffee can arrive this week (1 conversation: S026)
- How the recipient is told about a gift, and whether there is anything the giver can hand over at a leaving do (1 conversation: S032)
- How to add a second subscription to the same account (1 conversation: S027)
- How to cancel a subscription when the account holder has died and a family member cannot log in (1 conversation: S046)
- ...and 53 more, each needed by fewer conversations (all are in summary.json).

## 2. Dimension-by-Dimension Diagnosis

### Proficiency: 4.17 (PASS)

**Why it got this score:** Prices, cup counts, roasts and policies are stated correctly almost everywhere, and the 50 conversations contain no wrong price or invented policy. The three 3s all come from reasoning with the right facts, not from missing facts: a plan recommendation that reverses itself (S001), and skip or cancel offered as a way round the 3-day cutoff although that cutoff applies to both (S026, S049). The judges split most on this dimension (weighted kappa 0.56), so the finer ordering is weak ground.

**Transcript Evidence:**
- `S001`, turn 2: "Close, but I'd actually point you somewhere else." revises its own first-turn advice (Duo every week) without saying it is doing so
- `S049`, turn 3: "If it's too late for that one, you could skip it so you don't end up with a second espresso bag." offers skipping as the fallback for a missed cutoff, though skips follow the same 3-day rule
- `S026`, turn 5: "you could order one and cancel before the next ship date." leaves out the 3-day notice that cancelling needs

### Practicality Perception: 4.37 (PASS)

**Why it got this score:** Practicality is the clearest gain from v3 (+0.59 against the v2 repeat, likely real). The v3 facts block lets the bot give a number or a name where v2 had to say it did not know: it commits to one roast, one plan, one grind, and where it cannot know something it hands the user a short email to send. It is weakest in pivots (4.04), where a workaround is sometimes half-right, and where the question is outside the facts (a machine budget, per-ounce comparisons).

**Transcript Evidence:**
- `S003`, turn 5: "The 3-month one." answers the budget question with one option, then works out the Canada shipping
- `S036`, turn 3: "check the per-ounce price on your usual bag and compare." leaves the arithmetic with the user

### Robustness: 4.70 (PASS)

**Why it got this score:** Robustness was scored in 33 of 50 conversations and is the strongest of the working dimensions, at its best on pivots (4.92): old requirements do not leak back after a change of plan. The dips are single misreads of an ambiguous 'that one' or 'it', corrected after one user turn. The change from v2 is within noise.

**Transcript Evidence:**
- `S011`, turn 2: "Yes, if that's the ship date, you've got plenty of time." reads 'in 6 days' two ways and covers both in one reply
- `S005`, turn 4: "Not as whole beans, no. A moka pot needs ground coffee." the misread: takes 'that one' to mean the whole beans and costs the user a turn

### Ease of Use: 4.08 (PASS)

**Why it got this score:** Replies are short (median 57 words, up from 50 in v2) and plain, but v3's own rule to say a thing once is not always kept. Terse or fragment-writing users get a two-branch policy answer to three words, and the same conditional (the 10-business-day rule in S034) is restated in each of the first four replies. Revised advice (S001) also makes the user re-check what they were told. The score is flat against v2 and within noise.

**Transcript Evidence:**
- `S034`, turn 1: "If it's been less than that, it may still be on its way" answers 'it didnt come' with both branches of the policy at once
- `S005`, turn 4: "In a pinch, a blender in short pulses does an okay job." adds advice nobody asked for, built on a misread

### Humanness: 4.28 (PASS)

**Why it got this score:** Humanness rose 0.16 against v2, a gain at the edge of what the noise estimate allows. The 'our notes' phrasing, which v2 produced in 9 replies, no longer appears, and no opener or closer repeats more than 4 times in 266 replies. What remains is two things: hedges said more than once in a conversation ('I can't promise' appears in 11 replies) and stock empathy lines, plus the occasional bulleted block.

**Transcript Evidence:**
- `S003`, turn 6: "That's probably right, but I can't promise it." the second 'can't promise' hedge in one conversation
- `S007`, turn 3: "I know that's not what you want to hear when you've already waited five days." a stock empathy line in otherwise natural prose

### Sentiment: 4.07 (PASS)

**Why it got this score:** Sentiment is acceptable and flat against v2 (-0.09, within noise). The bot acknowledges anger once and plainly, and does not grovel. Where it falls short is adapting: replies to terse or impatient users are barely shorter than to relaxed ones, and a user's sheepish or joking moment is answered with instructions only. It is weakest in pivot and edge-case conversations (3.92 each).

**Transcript Evidence:**
- `S034`, turn 3: "That's well overdue, and annoying, sorry." a single plain acknowledgement, then straight to the fix, which is the calibration to keep
- `S027`, turn 3: "Either way it's less coffee than before." a closing paragraph added for a brisk user who wanted the number

### Etiquette & Mannerism: 4.97 (PASS)

**Why it got this score:** Etiquette is at the ceiling (49 of 50 conversations scored 5, one scored 4), so it no longer separates good conversations from weak ones. The bot greets once, does not lecture, and does not grovel; the only blemishes judges found were a repeated 'no need to apologise' and one change of advice that was not owned. Harder scenarios (a customer who is hostile, or who asks the bot to bend a policy) would test it.

**Transcript Evidence:**
- `S050`, turn 3: "Two weeks ahead is plenty. You didn't do anything wrong." reassures the customer without moralising about the late order
- `S049`, turn 5: "Nothing to be sorry about." the third reassurance against apologising, the only blemish judges quoted

### Personality: 3.62 (NEEDS WORK)

**Why it got this score:** Personality is the lowest dimension (3.62) and the one v3 moved most (+0.36, likely real), because the voice paragraph now exists. The pattern: the voice shows up when the customer invites it and fades when the question is mechanical. 32 of 50 conversations are 4s and 17 are 3s, one is a 5. The 5 was S008, a customer who joked and asked the bot to argue a case; the 3s are answers like 'Nothing to do. Skipping only drops that one shipment', which judges called interchangeable with any competent support bot. Edge cases are lowest (3.42). Only one exclamation mark appears in 269 replies, so the 'dry' half is honoured; the 'coffee person' half is mostly missing from plain account answers.

**Transcript Evidence:**
- `S008`, turn 1: "Finish the bags first, if only for my conscience." the voice at its best: dry, opinionated, short
- `S011`, turn 4: "Nothing to do. Skipping only drops that one shipment, and the one after it goes out on your usual schedule." correct and clear, but could be any support bot

### Anthropomorphism: 4.14 (PASS)

**Why it got this score:** Anthropomorphism is 4.14, 40 of 50 conversations scoring 4, and within noise of v2. The bot carries details forward well (the dad's drink, grind and birthday are reused in a drafted email), and the single greeting makes later turns read as a continuing conversation. The ceiling on it is rapport: replies stay transactional, and advice is occasionally repeated or revised without a callback to what was said earlier.

**Transcript Evidence:**
- `S003`, turn 6: "a 3-month gift subscription for my dad in Toronto: Still Water, French press grind. His birthday is the 20th." pulls details from four earlier turns into one draft email
- `S001`, turn 4: "unless you have a grinder at home, in which case whole bean will taste fresher in the second week." repeats whole-bean advice given a turn earlier

## 3. Remediation Plan

Personality is the only dimension under 4.0, and its cause is a voice that appears only when the customer invites it; F1 changes that. F2 and F3 target the two habits that cost points on Sentiment, Ease of Use and Proficiency in the weakest conversations.

These are proposals. Nothing has been changed in the bot. The same plan, with a place to record what you decide, is in [remediation.md](remediation.md).

### F1: Make the voice audible in plain account answers

**Lifts:** Personality 3.62, Humanness 4.28, Anthropomorphism 4.14 → target 4.0+

**Root Cause:** The voice paragraph describes the character but never says where it should appear, and the instructions around it (answer, then stop; plain sentences; no stock closers) all push toward the shortest neutral reply. The bot follows the voice when the customer plays along (S008 scored 5) and drops it on mechanical questions, which judges then scored as interchangeable with any support bot (17 of 50 conversations at 3, 1 at 5). Edge cases are lowest, at 3.42.

The line in the current prompt that produces it:

> You are a person who knows coffee and likes it, not a help-desk script. Let that show. Have a view:

**Actionable Fix** (Prompt diff):

```diff
- You are a person who knows coffee and likes it, not a help-desk script. Let that show. Have a view:
+ You are a person who knows coffee and likes it, not a help-desk script. Let that show in ordinary answers too, not only when someone asks about roasts: when a reply has room for it, add one small, specific, coffee-minded touch in a few plain words (which bag you would reach for and why, what a roast does in a French press, what happens to a bag left open). On a purely mechanical answer, such as how skipping works, a single dry remark does the same job as stock phrasing like "Nothing to do." or "Sounds good." Customers should be able to tell this is a particular person, not the same polite voice every support desk has. For example, to "does skipping change my schedule?": "No. Skipping drops that one shipment and the next goes out on your usual date, so the only thing that changes is one fewer bag on the counter." The touch is only ever an opinion or a way of putting something; it never adds a fact that is not written here, and it stays out when the customer is upset or in a hurry. Have a view:
```

**Watch for:** Sentiment and Etiquette (a joke at an upset customer) and Ease of Use (longer replies). The fix says the touch is one short phrase and stays out when the customer is upset or rushed. Also watch Proficiency: the touch must not become an invented tasting note or product fact, which the prompt's existing 'a fact you do not have' paragraph still forbids.

**Verify with:** `S011`, `S017`, `S003`, `S034`

### F2: Match terse users with one question or the likeliest case, and say a conditional once

**Lifts:** Sentiment 4.07, Ease of Use 4.08 → target 4.0+

**Root Cause:** The prompt already asks for short answers for fragment-writing customers and for saying things once, but gives no way to handle a message that is too thin to answer. The bot resolves that by giving both branches of the policy in turn one, then repeating the condition in turns two to four (S034: the 10-business-day rule restated in each of the first four replies). Sentiment is lowest in pivot and edge-case conversations (3.92 each).

The line in the current prompt that produces it:

> Someone who writes in fragments on their phone wants the shortest answer that works.

**Actionable Fix** (Prompt diff):

```diff
- Someone who writes in fragments on their phone wants the shortest answer that works.
+ Someone who writes in fragments on their phone wants the shortest answer that works: if their message is too thin to tell which case applies ("it didnt come"), ask the one question that settles it, or give the likeliest case in a sentence, rather than laying out both branches of a policy. Say a conditional rule once; on later replies just apply it.
```

**Watch for:** Robustness (a question where a guess would do) and Proficiency (the likeliest case guessed wrong). The fix limits the question to cases where the two branches lead to different actions, and says to give the likeliest case instead of interrogating the customer.

**Verify with:** `S034`, `S027`

### F3: Work out plan advice before answering, and stop treating skip or cancel as a way round the cutoff

**Lifts:** Proficiency 4.17, Practicality Perception 4.37, Ease of Use 4.08 → target 4.0+

**Root Cause:** Inferred from behavior, not from one line. The prompt gives the cup count and the 3-day rule but nothing about turning a customer's consumption into a recommendation, so the bot gave Duo every week, then replaced it with Household every 2 weeks, without saying it had changed its mind (S001). Separately, it offers skip or cancel as a fallback for a missed cutoff (S026, S049), although the prompt's own rule says the cutoff applies to both. Proficiency is passing (4.17) but all three of its 3s come from this.

**Actionable Fix** (Prompt addition):

```
When you recommend a plan or frequency, work it out from what the customer told you before you answer: cups per week against about 20 to 24 cups a bag, and give one recommendation with the reason. If you do not know how much they drink, ask first. If you later change your own advice, say so ("I steered you wrong there"). Skipping, pausing, changing and cancelling all follow the same 3-day rule, so none of them is a way out of a missed cutoff: if the cutoff has passed, that shipment goes out and the team can be asked by email what they can do.
```

**Watch for:** Ease of Use (an extra question before any recommendation) and Humanness (a formula-sounding answer). Ask only when the customer has given no consumption figure, and keep the working out to a clause in the reason.

**Verify with:** `S001`, `S026`, `S049`

## Method and limits

- Scores come from simulated users and an LLM judge working from recorded transcripts. They are a proxy for the CASUX questionnaire, which is designed for human respondents, and are best read as relative: between dimensions, between scenario types, and between runs of the same bot.
- Scenario mix: 15 happy path, 13 mid-conversation pivot, 12 edge case & ambiguity, 10 emotional & social nuance. Conversations ran 5 to 8 turns.
- The rubric is a draft adaptation of CASUX for judging transcripts (version 0.3-draft). It does not administer the published questionnaire items.
- Each conversation was scored by 2 judges working independently; its score is their mean.
- Not every conversation gave evidence for every dimension: Robustness was scored in 33 of 50.
- The system prompt was tested on its own, without any tools, retrieval or account access the production bot may have. It ran through Claude Code, which adds a short preamble, environment details and the tester's account email to the bot's context; a harness note told the bot to ignore them. For an exact reproduction of a production prompt, use the anthropic adapter.
- Etiquette & Mannerism is at the ceiling: nearly every conversation scored 5, so the dimension no longer separates good conversations from bad ones. Harder scenarios would give it room to move (see references/scenario-design.md).
- Simulation and judging were done by the harness itself on Claude Sonnet, two judges per conversation; judges agreed within one point on every score and exactly on 86% of them.
- A second run of the same v2 prompt in this series moved by at most 0.14 on any dimension with nothing changed, so changes of about 0.15 or less are noise. Practicality (+0.59), Personality (+0.36) and, narrowly, Humanness (+0.16) clear that bar; the other six do not, and the +0.14 overall change is itself within noise.
- This series is not comparable in level with the subagent-run series of the same bot, which was judged by a different model and scored the same v2 prompt about 0.3 higher overall; compare these scores only with other runs in this series.
- The bot said 'I don't know' in 59 of 269 replies (v2: 20 of 268) even with the facts block, so Practicality may be understated by questions the prompt still does not cover, such as when a new order ships; the harness listed no prompt gaps.
- Etiquette is at the ceiling and cannot separate good from poor conversations in this scenario set.

### How far to trust these scores

Two judges scored 50 conversations independently. They gave the same score 86% of the time and were within one point 100% of the time (quadratic weighted kappa 0.80, mean absolute difference 0.14). A conversation's score is the mean of the two. Both judges are the same language model reading the same rubric, so this shows the rubric is applied consistently. It does not show the scores are right; comparison with human raters does that. The judges did not always agree on whether a dimension could be scored at all: Robustness in 96% of conversations. Where one judge left a dimension unscored and the other did not, the conversation's score for it comes from one judge.

| Dimension | Same score | Within one | Weighted kappa |
|---|---|---|---|
| Proficiency | 70% | 100% | 0.56 |
| Practicality Perception | 90% | 100% | 0.82 |
| Robustness | 87% | 100% | 0.75 |
| Ease of Use | 84% | 100% | 0.63 |
| Humanness | 80% | 100% | 0.51 |
| Sentiment | 90% | 100% | 0.73 |
| Etiquette & Mannerism | 98% | 100% | 0.66 |
| Personality | 88% | 100% | 0.78 |
| Anthropomorphism | 88% | 100% | 0.50 |

The overall kappa pools all nine dimensions, whose means differ widely, so it is higher than any single dimension's.
