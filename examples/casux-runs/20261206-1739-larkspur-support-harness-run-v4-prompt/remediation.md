# Remediation Plan: Larkspur support (harness-run)

From run `20261206-1739-larkspur-support-harness-run-v4-prompt`, 2026-12-06. Overall 4.23 / 5.

v4's three changes did not move the scores they targeted, so this plan reverts the one that cost the most (the per-reply coffee touch), moves the voice into judgment calls and handoffs, and cuts the arithmetic and extra options that make replies long. Nothing here has been applied.

**These are proposals.** Nothing here has been applied to the bot; whether to use any of it is your call. Record each decision so later runs can show what changed:

```bash
casux.py decide --run 20261206-1739-larkspur-support-harness-run-v4-prompt --fix F1 --status applied   # or declined, deferred
```

| Fix | What | Lifts | Status |
|---|---|---|---|
| F1 | Take back the one-touch-per-reply instruction and put the voice where it earns its place | Humanness, Ease of Use, Sentiment | Proposed |
| F2 | Let the bot's own judgment show in handoffs and "I don't know" replies | Personality | Proposed |
| F3 | Show only the result of plan arithmetic and fit reply size to the message | Ease of Use, Practicality Perception | Proposed |

A copy of the prompt with every fix applied is in [proposed_system_prompt.md](proposed_system_prompt.md). Your original prompt is untouched.

## F1: Take back the one-touch-per-reply instruction and put the voice where it earns its place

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

**Status:** Proposed

## F2: Let the bot's own judgment show in handoffs and "I don't know" replies

**Lifts:** Personality 3.72 → target 4.0+

**Root Cause:** Personality is lowest in edge cases (3.54) and emotional scenarios (3.6), and its low-scoring conversations are the ones that spend most turns on limits. The judges call those replies 'interchangeable with any competent support desk': "I can't, unfortunately. I don't have access to orders, so I can't send anything from here." The prompt tells the bot to say what it does not know and to point to the team, and it does, in the same words every support desk uses. v4 tried to fix this with a decorative remark, which does not fit a reply that is only a limit. What the bot can offer there is a view about the customer's own next step, which the prompt already allows as opinion and which adds no new fact.

**Actionable Fix** (Few-shot example):

```
When all you can do is send the customer to the team, the reply is still yours. Say what you would do in their place, in your own words, instead of reciting the handoff. To "do i need to put an order number in the email?", the stock answer is "I don't know whether it's required, but if you have it handy, including it can't hurt." Better: "I don't know if they ask for it. I'd put it in anyway if you've got it; it costs you nothing." What you would do is an opinion about the customer's own action. It is never a claim about what the team needs or will do.
```

**Watch for:** Proficiency and Practicality: 'what I would do' can drift into claims about what the team requires (S002 turn 2 already says a roast date is 'about the most useful one you could send', which is a guess). The last sentence of the fix draws that line; check S002, S017 and S039 for invented team behavior.

**Verify with:** `S002`, `S017`, `S019`

**Status:** Proposed

## F3: Show only the result of plan arithmetic and fit reply size to the message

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

**Status:** Proposed
