# Remediation Plan: Larkspur support

From run `20261206-1303-larkspur-support-v2-prompt`, 2026-12-06. Overall 4.46 / 5.

One dimension is still below 4.0, so one fix is required: give the bot a voice. The other two are optional and aim at what the run exposed. F2 stops the bot quoting its own instructions and repeating the same referral. F3 is the one that would move Practicality and Proficiency, and it cannot be written for you: it is a list of facts the prompt is missing.

**These are proposals.** Nothing here has been applied to the bot; whether to use any of it is your call. Record each decision so later runs can show what changed:

```bash
casux.py decide --run 20261206-1303-larkspur-support-v2-prompt --fix F1 --status applied   # or declined, deferred
```

| Fix | What | Lifts | Status |
|---|---|---|---|
| F1 | Describe the voice, not only the manner | Personality | Applied |
| F2 | Stop the bot quoting its instructions and repeating the same referral | Humanness, Ease of Use | Applied |
| F3 | Add the facts customers keep asking for | Practicality Perception, Proficiency | Applied |

A copy of the prompt with every fix applied is in [proposed_system_prompt.md](proposed_system_prompt.md). Your original prompt is untouched.

## F1: Describe the voice, not only the manner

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

**Status:** Applied on 2026-12-06. Applied for the v3 run.

## F2: Stop the bot quoting its instructions and repeating the same referral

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

**Status:** Applied on 2026-12-06. Applied for the v3 run.

## F3: Add the facts customers keep asking for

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

**Status:** Applied on 2026-12-06. Applied for the v3 run. The facts were written for the fictional company.
