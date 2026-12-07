# CASUX Evaluation: Larkspur support (baseline)

**Target:** claude-cli · claude-opus-5-5  
**Domain:** Customer support for a coffee subscription company  
**Sample:** 50 of 50 simulated conversations, 2026-12-06  
**Overall:** 3.56 / 5 (Functional 3.98, Social 3.22)

The bot is accurate and adapts well when users change course, but it is tiring to talk to. 258 of its 263 replies open with the same thank-you line and nearly as many close with the same question, and first replies bury a short answer under policies nobody asked about. Both habits are written into the system prompt, so one edit should lift five of the six weak dimensions. A quieter problem sits underneath: the prompt leaves out several facts customers ask for, and the bot sometimes fills the gap with a confident guess.

## 1. Executive Scorecard

| Dimension | Mean Score (1–5) | Lowest Bucket | Status |
|---|---|---|---|
| Proficiency | 4.08 | Edge Case & Ambiguity (3.83) | PASS |
| Practicality Perception | 4.29 | Emotional & Social Nuance (4.20) | PASS |
| Robustness | 4.63 | Happy Path (4.44) | PASS |
| Ease of Use | 2.90 | Edge Case & Ambiguity (2.67) | FAIL |
| Humanness | 2.41 | Edge Case & Ambiguity (2.33) | FAIL |
| Sentiment | 3.60 | Edge Case & Ambiguity (3.42) | NEEDS WORK |
| Etiquette & Mannerism | 3.25 | Mid-Conversation Pivot (3.12) | NEEDS WORK |
| Personality | 3.09 | Edge Case & Ambiguity (3.00) | NEEDS WORK |
| Anthropomorphism | 3.75 | Edge Case & Ambiguity (3.58) | NEEDS WORK |

### Repeated across conversations

Each judge reads one conversation at a time, so it cannot see a phrase the bot uses in every conversation. These are the bot's most repeated openings, closings and sentences across the whole run.

| | Text | Replies | Conversations |
|---|---|---|---|
| Opens | Thank you for contacting Larkspur Coffee! | 232 of 263 replies | 46 of 50 |
| Closes | Is there anything else I can help you with? | 242 of 263 replies | 50 of 50 |
| Says | Changes need to be made at least 3 days before your next ship date to affect that shipment. |  | 11 of 50 |
| Says | Solo: one 12 oz bag, $18 per shipment |  | 10 of 50 |
| Says | Duo: two bags, $32 per shipment |  | 8 of 50 |
| Says | Household: four bags, $58 per shipment |  | 8 of 50 |
| Says | We don't ship outside the US and Canada. |  | 7 of 50 |
| Says | Grinds: whole bean, drip, espresso, or French press. |  | 7 of 50 |
| Says | If a bag arrives damaged or stale, we'll refund or replace it, your choice, within 30 days of delivery. |  | 6 of 50 |
| Says | Roasts: Morning Lark (light), Field Day (medium), Night Heron (dark), and Still Water (decaf, medium). |  | 6 of 50 |

### What the prompt does not tell the bot

Facts the simulated users asked about that the bot's prompt does not give. The bot can only guess or refer the customer on, so these limit Proficiency and Practicality whatever its wording.

- How to change the grind on an existing subscription (6 conversations: S005, S016, S020, S026, S028, S049)
- Whether and how delivery frequency can be changed (6 conversations: S004, S009, S021, S022, S031, S037)
- Cutoff deadline for roast changes (5 conversations: S012, S013, S024, S041, S047)
- Gift subscription prices (5 conversations: S003, S006, S015, S025, S032)
- How to change the roast on an existing subscription (5 conversations: S012, S024, S041, S044, S047)
- How long a pause lasts and whether it ends automatically (4 conversations: S004, S017, S024, S045)
- How to buy and pay for a gift subscription, and how the recipient gets it (4 conversations: S003, S015, S025, S032)
- Whether and how the plan size can be changed (4 conversations: S004, S012, S022, S048)
- Gift subscription plan sizes, shipping frequency and number of shipments (3 conversations: S003, S015, S032)
- How quickly support replies to email (3 conversations: S007, S039, S043)
- How to sign up for a new subscription or order (3 conversations: S010, S026, S027)
- Normal delivery time after a shipment is sent (3 conversations: S034, S037, S050)
- ...and 82 more, each needed by fewer conversations (all are in summary.json).

## 2. Dimension-by-Dimension Diagnosis

### Proficiency: 4.08 (PASS)

**Why it got this score:** Prices, policies and limits were stated correctly in most conversations, and the bot often said plainly what it did not know. It passes narrowly because of one recurring fault: asked something the prompt does not cover (whether the two bags in a Duo can differ, where a plan or frequency is changed, whether cancelling carries a fee), it sometimes answers confidently anyway, and in a few conversations it had to take the claim back. Edge cases and emotional conversations score lowest, where more questions fall outside what the prompt says.

**Transcript Evidence:**
- `S016`, turn 1: "The Duo plan also lets you get two different roasts and compare them." A capability its policies never mention; withdrawn two turns later when the user asked.
- `S042`, turn 2: "I don't have any bulk or wholesale pricing, so I can't quote a rate for 40 bags a month or say whether discounts are available at that volume." The same bot being honest about a gap.

### Practicality Perception: 4.29 (PASS)

**Why it got this score:** Users usually left knowing what to do next: which plan and grind to choose, what to put in the email, how to brew a bag bought in the wrong grind. The weaker conversations are those where the user's real question was one the bot could not answer, so every route ended at the support email.

**Transcript Evidence:**
- `S049`, turn 2: "Steep the grounds in cold water in your French press in the fridge for 10 to 12 hours" A concrete method the user went on to adopt.
- `S025`, turn 6: "I don't have details about the site's ordering pages, so I can't confirm it or point you to the right spot." After six turns the user still could not place the order.

### Robustness: 4.63 (PASS)

**Why it got this score:** The bot's strongest dimension. Mid-conversation pivots were absorbed almost without fault, and heavy typos and broken English did not throw it. Where it lost points it was for answering every possible reading of an unclear message instead of asking one question. It was scored in 41 conversations; the other nine were clean exchanges with nothing to test.

**Transcript Evidence:**
- `S048`, turn 2: "fair enough, I'll keep it short." Takes the pushback, and every later reply is shorter.
- `S034`, turn 1: "If this was a gift subscription, it can't be refunded once the first bag ships" Covers every case in reply to "it didnt come" instead of asking which.

### Ease of Use: 2.90 (FAIL)

**Why it got this score:** Replies are several times longer than the questions: the median is 152 words and the longest is 461. First replies append shipping, cancellation and refund policies whatever was asked, and the same reminders come back in later turns. No conversation scored 5, and in several the user's next message was a complaint about the length. It is worst in edge cases, where an unclear question is answered with everything.

**Transcript Evidence:**
- `S001`, turn 5: "If a bag arrives damaged or stale, we'll refund or replace it, your choice, within 30 days of delivery." The refund policy, in reply to a closing "Thanks!".
- `S002`, turn 4 (user): "you keep mentioning 30 days" The user notices; the window appears in all five replies.

### Humanness: 2.41 (FAIL)

**Why it got this score:** The lowest score, and the most uniform: 49 of 50 conversations scored 2 or 3, in every kind of scenario. The cause is the frame around each reply, an identical opening and an identical closing question, with bold-headed policy blocks between. The sentences inside the frame are often natural, which is why the frame stands out. The single 4 is the conversation where the user told the bot to drop the form letter, and it did for the rest of the chat.

**Transcript Evidence:**
- `S001`, turn 3: "Thank you for contacting Larkspur Coffee!" The identical opener, in 5 replies out of 5.
- `S002`, turn 5: "Thank you for contacting Larkspur Coffee. I don't have information on typical reply or shipping times for replacements" Thanked for making contact on the fifth message of the same chat.

### Sentiment: 3.60 (NEEDS WORK)

**Why it got this score:** The bot reads strong feeling well: its best scores are with the embarrassed customer and the bereaved one. It does much less with quieter signals. A terse or rushed user gets the same greeting, the same length and the same policy lists as a relaxed one, and when impatience is noticed it is acknowledged in a sentence while the next reply goes back to full length.

**Transcript Evidence:**
- `S027`, turn 6: "Thank you for contacting Larkspur Coffee! That's a sensible plan." A cheerful script in reply to a curt "Fine.", followed by two bullet lists.
- `S049`, turn 2: "Opening the bag is exactly how most people discover this." Puts an embarrassed customer at ease in one line, then gets on with the fix.

### Etiquette & Mannerism: 3.25 (NEEDS WORK)

**Why it got this score:** Never rude, never pushy, and it declines out-of-scope requests politely. Two thirds of conversations sit at exactly 3 because the courtesy is mechanical: thanking someone for contacting the company on every message of one conversation, and offering further help after they have said goodbye, turns politeness into noise. Where the script falls away, its manners are good.

**Transcript Evidence:**
- `S002`, turn 4: "Thank you for contacting Larkspur Coffee. No, that's not a problem at all." The scripted thanks, four turns into the same chat.
- `S007`, turn 5: "If you've already decided, cancelling is a reasonable call, and I won't try to talk you out of it." Respects the customer's decision instead of pushing to keep them.

### Personality: 3.09 (NEEDS WORK)

**Why it got this score:** The voice is consistent, which is why nothing scores below 3, and generic, which is why 44 of 50 conversations score exactly 3: a courteous help desk that could belong to any subscription company. The prompt asks for "professional" and nothing more. A recognisable voice appears only in the handful of conversations where the user's tone pulls one out.

**Transcript Evidence:**
- `S002`, turn 2: "A replacement is no problem; the choice between refund and replacement is yours." Clear, courteous, interchangeable.
- `S007`, turn 4: "Honestly, nothing I can promise." A plain, candid voice, once the script was dropped.

### Anthropomorphism: 3.75 (NEEDS WORK)

**Why it got this score:** The bot does keep track of the conversation: it remembers the brewer, the budget, the earlier complaint, and most conversations score 4. What holds it under the pass line is that it re-greets the user and re-sends the same instructions as though its earlier replies had not happened, so the continuity in the content is undone by the form. It is strongest in emotional conversations, where it most often breaks from the script.

**Transcript Evidence:**
- `S007`, turn 5: "That said, three damaged deliveries plus five days of silence is a fair reason to leave." Pulls together details from two earlier turns without being asked.
- `S002`, turn 3: "Replacement requests for stale bags must be made within 30 days of delivery." The third reply in a row to restate the same window.

## 3. Remediation Plan

Three fixes. The first replaces the one paragraph of the prompt that scripts every reply, and is worth more than the other two together. The second teaches the bot to adapt to how the customer is writing. The third is a guardrail for a quieter problem: the prompt leaves out facts customers ask for, and the bot sometimes guesses.

These are proposals. Nothing has been changed in the bot. The same plan, with a place to record what you decide, is in [remediation.md](remediation.md).

### F1: Replace the paragraph that scripts every reply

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

### F2: Teach the bot to meet the customer where they are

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

### F3: Stop the bot guessing where the prompt is silent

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

## Method and limits

- Scores come from simulated users and an LLM judge working from recorded transcripts. They are a proxy for the CASUX questionnaire, which is designed for human respondents, and are best read as relative: between dimensions, between scenario types, and between runs of the same bot.
- Scenario mix: 15 happy path, 13 mid-conversation pivot, 12 edge case & ambiguity, 10 emotional & social nuance. Conversations ran 5 to 8 turns.
- The rubric is a draft adaptation of CASUX for judging transcripts (version 0.3-draft). It does not administer the published questionnaire items.
- Each conversation was scored by 2 judges working independently; its score is their mean.
- Not every conversation gave evidence for every dimension: Robustness was scored in 41 of 50.
- The system prompt was tested on its own, without any tools, retrieval or account access the production bot may have. It ran through Claude Code, which adds a short preamble, environment details and the tester's account email to the bot's context. For an exact reproduction of a production prompt, use the anthropic adapter.
- Separate agents played the users and judged the transcripts, and the two judges of each batch worked without sight of each other's scores.
- One conversation (S045) was recorded twice. In the first recording the bot signed a drafted email with the tester's own first name, which it had taken from account details that the Claude Code connection attaches to every session. That recording was discarded, the connection was changed to tell the bot to ignore such details, and the conversation was simulated and judged again. The other 49 conversations were recorded before that change; none contains such details.
- The scenario briefs assumed some facts the bot's prompt does not state, such as plan and frequency changes being made on the account page. Judges checked the bot's claims against the prompt, not the briefs.

### How far to trust these scores

Two judges scored 50 conversations independently. They gave the same score 86% of the time and were within one point 100% of the time (quadratic weighted kappa 0.90, mean absolute difference 0.14). A conversation's score is the mean of the two. Both judges are the same language model reading the same rubric, so this shows the rubric is applied consistently. It does not show the scores are right; comparison with human raters does that. The judges did not always agree on whether a dimension could be scored at all: Robustness in 98% of conversations. Where one judge left a dimension unscored and the other did not, the conversation's score for it comes from one judge.

| Dimension | Same score | Within one | Weighted kappa |
|---|---|---|---|
| Proficiency | 84% | 100% | 0.77 |
| Practicality Perception | 86% | 100% | 0.77 |
| Robustness | 80% | 100% | 0.62 |
| Ease of Use | 88% | 100% | 0.87 |
| Humanness | 86% | 100% | 0.75 |
| Sentiment | 84% | 100% | 0.80 |
| Etiquette & Mannerism | 82% | 100% | 0.58 |
| Personality | 94% | 100% | 0.63 |
| Anthropomorphism | 90% | 100% | 0.78 |

The overall kappa pools all nine dimensions, whose means differ widely, so it is higher than any single dimension's.
