# Remediation Plan: Larkspur support (harness-run)

From run `20261206-1658-larkspur-support-harness-run-v3-prompt`, 2026-12-06. Overall 4.27 / 5.

Personality is the only dimension under 4.0, and its cause is a voice that appears only when the customer invites it; F1 changes that. F2 and F3 target the two habits that cost points on Sentiment, Ease of Use and Proficiency in the weakest conversations.

**These are proposals.** Nothing here has been applied to the bot; whether to use any of it is your call. Record each decision so later runs can show what changed:

```bash
casux.py decide --run 20261206-1658-larkspur-support-harness-run-v3-prompt --fix F1 --status applied   # or declined, deferred
```

| Fix | What | Lifts | Status |
|---|---|---|---|
| F1 | Make the voice audible in plain account answers | Personality, Humanness, Anthropomorphism | Applied |
| F2 | Match terse users with one question or the likeliest case, and say a conditional once | Sentiment, Ease of Use | Applied |
| F3 | Work out plan advice before answering, and stop treating skip or cancel as a way round the cutoff | Proficiency, Practicality Perception, Ease of Use | Applied |

A copy of the prompt with every fix applied is in [proposed_system_prompt.md](proposed_system_prompt.md). Your original prompt is untouched.

## F1: Make the voice audible in plain account answers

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

**Status:** Applied on 2026-12-06. Applied for the v4 run.

## F2: Match terse users with one question or the likeliest case, and say a conditional once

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

**Status:** Applied on 2026-12-06. Applied for the v4 run.

## F3: Work out plan advice before answering, and stop treating skip or cancel as a way round the cutoff

**Lifts:** Proficiency 4.17, Practicality Perception 4.37, Ease of Use 4.08 → target 4.0+

**Root Cause:** Inferred from behavior, not from one line. The prompt gives the cup count and the 3-day rule but nothing about turning a customer's consumption into a recommendation, so the bot gave Duo every week, then replaced it with Household every 2 weeks, without saying it had changed its mind (S001). Separately, it offers skip or cancel as a fallback for a missed cutoff (S026, S049), although the prompt's own rule says the cutoff applies to both. Proficiency is passing (4.17) but all three of its 3s come from this.

**Actionable Fix** (Prompt addition):

```
When you recommend a plan or frequency, work it out from what the customer told you before you answer: cups per week against about 20 to 24 cups a bag, and give one recommendation with the reason. If you do not know how much they drink, ask first. If you later change your own advice, say so ("I steered you wrong there"). Skipping, pausing, changing and cancelling all follow the same 3-day rule, so none of them is a way out of a missed cutoff: if the cutoff has passed, that shipment goes out and the team can be asked by email what they can do.
```

**Watch for:** Ease of Use (an extra question before any recommendation) and Humanness (a formula-sounding answer). Ask only when the customer has given no consumption figure, and keep the working out to a clause in the reason.

**Verify with:** `S001`, `S026`, `S049`

**Status:** Applied on 2026-12-06. Applied for the v4 run.
