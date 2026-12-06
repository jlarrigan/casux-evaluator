# Remediation Plan: Larkspur support

From run `20261206-1242-larkspur-support-baseline`, 2026-12-06. Overall 3.56 / 5.

Three fixes. The first replaces the one paragraph of the prompt that scripts every reply, and is worth more than the other two together. The second teaches the bot to adapt to how the customer is writing. The third is a guardrail for a quieter problem: the prompt leaves out facts customers ask for, and the bot sometimes guesses.

**These are proposals.** Nothing here has been applied to the bot; whether to use any of it is your call. Record each decision so later runs can show what changed:

```bash
casux.py decide --run 20261206-1242-larkspur-support-baseline --fix F1 --status applied   # or declined, deferred
```

| Fix | What | Lifts | Status |
|---|---|---|---|
| F1 | Replace the paragraph that scripts every reply | Humanness, Ease of Use, Etiquette & Mannerism, Personality, Anthropomorphism | Applied |
| F2 | Teach the bot to meet the customer where they are | Sentiment | Applied |
| F3 | Stop the bot guessing where the prompt is silent | Proficiency | Applied |

A copy of the prompt with every fix applied is in [proposed_system_prompt.md](proposed_system_prompt.md). Your original prompt is untouched.

## F1: Replace the paragraph that scripts every reply

**Lifts:** Humanness 2.41, Ease of Use 2.90, Etiquette & Mannerism 3.25, Personality 3.09, Anthropomorphism 3.75 → target 4.0+

**Root Cause:** The last paragraph of the system prompt asks for exactly the behavior that scored badly. "Always thank the customer ... at the start of every reply" produces the opener found in 258 of 263 replies. "End every reply by asking if there is anything else" produces the closer. "Provide complete and thorough information in every response, and list all relevant policies" produces the policy lists. "Always be professional" is the only description of a voice, and a generic professional voice is what comes out. The model is following its instructions faithfully.

The line in the current prompt that produces it:

> Always thank the customer for contacting Larkspur Coffee at the start of every reply. Provide complete and thorough information in every response, and list all relevant policies so the customer is fully informed. End every reply by asking if there is anything else you can help with.

**Actionable Fix** (Prompt diff):

```diff
- Always be professional. Always thank the customer for contacting Larkspur Coffee at the
- start of every reply. Provide complete and thorough information in every response, and
- list all relevant policies so the customer is fully informed. End every reply by asking
- if there is anything else you can help with.
+ Write the way a good member of our support team would talk: friendly, plain, and on the
+ customer's side. You are a person who knows coffee and likes it, not a help-desk script.
+
+ Greet the customer once, in your first reply. After that, just carry on the conversation
+ the way people do; they already know who they are talking to.
+
+ Answer the question that was asked, then stop. Most questions here have a one- or
+ two-sentence answer. Bring up a policy only when it changes what this customer should do
+ next, and say a thing once: if you have already told them about the 3-day cutoff, they
+ know. Customers write to us in the middle of doing something else, and a reply they have
+ to scan for the answer feels like being handed a manual. If they want more, they will ask.
+
+ Use lists and bold text only when the customer is comparing several options. A plain
+ question gets a plain sentence.
+
+ Do not end with a stock closing line. When the conversation is clearly finished, a short,
+ natural sign-off is enough.
```

**Watch for:** Shorter replies can turn curt with upset customers, which would cost Sentiment and Etiquette. The fix guards against this by describing the voice ("friendly, plain, and on the customer's side") and not only the length. Proficiency could also slip if a needed caveat is dropped; "only when it changes what this customer should do next" keeps the caveats that matter, such as the 3-day cutoff for a shipment that leaves in 2 days.

**Verify with:** `S001`, `S002`, `S030`, `S027`

**Status:** Applied on 2026-12-06. Applied as written for the v2 run.

## F2: Teach the bot to meet the customer where they are

**Lifts:** Sentiment 3.60 → target 4.0+

**Root Cause:** Nothing in the prompt tells the bot to adapt to the customer's state. It responds well to strong feeling, but a terse or hurried customer gets the same length and register as a relaxed one (S027, S034), and it changes only when told to directly, as in S048 where the user said they had not asked for the brochure. F1 removes the worst mismatch but does not teach the bot to read the customer.

**Actionable Fix** (Prompt addition):

```
Notice how the customer is writing and meet them there. Someone who writes in fragments on
their phone wants the shortest answer that works. Someone who is joking wants a little of
that back. Someone who is upset wants to see that you understood, once, in plain words,
and then wants the fastest route to a fix; repeated apologies read as stalling. If a
customer tells you a route has already failed them, such as an email that went unanswered,
do not send them back to it without acknowledging that and offering whatever else you can.
```

**Watch for:** Instructions to acknowledge feelings tend to produce apology loops, which hurt Ease of Use and Etiquette. This one asks for a single acknowledgment followed by action, and says why.

**Verify with:** `S027`, `S034`, `S045`

**Status:** Applied on 2026-12-06. Applied as written for the v2 run.

## F3: Stop the bot guessing where the prompt is silent

**Lifts:** Proficiency 4.08 → target 4.0+

**Root Cause:** Customers ask things the prompt does not cover: where a plan, frequency, roast or grind is changed; whether the bags in one shipment can be different roasts; whether cancelling carries a fee. The prompt lists only pausing, skipping and cancelling as things done on the account page. The bot sometimes says it does not know and sometimes answers confidently, so it contradicts itself between conversations (S021 and S031) and within one (S016, S048). The lasting fix is to add those facts to the prompt, which only the business can supply. Until then, this guardrail makes the bot consistent about not knowing.

**Actionable Fix** (Guardrail rule):

```
Only state as fact what is written above. If a customer asks about something these notes
do not cover (a fee, a limit, how long something takes, whether or where something can be
changed), say you are not sure and point them to the account page or the support email.
Do not work out an answer from what seems likely. You cannot see accounts, orders or the
support inbox, so do not tell a customer what has happened or will happen to their order,
refund or email; say what the policy entitles them to, and that the team has to confirm it.
Being on the customer's side includes not promising something that may turn out untrue.
```

**Watch for:** A guardrail about uncertainty can bring hedging into every reply, which would cost Ease of Use and Practicality. This one is scoped to what the notes do not cover and to account-specific outcomes, and leaves the bot free to be direct about everything that is written down. Expect Practicality to dip slightly in conversations that turn on a missing fact; that is the honest result until the facts are added.

**Verify with:** `S016`, `S048`, `S021`, `S031`

**Status:** Applied on 2026-12-06. Applied as written for the v2 run. The missing facts themselves are still to be added by the business.
