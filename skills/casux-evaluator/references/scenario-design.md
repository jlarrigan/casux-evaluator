# Designing the scenarios

A scenario is a brief for one simulated user: who they are, what they want, what they are holding back, and what happens along the way. The simulator improvises the actual messages from it. The bot never sees it. The judge does.

The quality of the whole evaluation is set here. Fifty variations of "user asks a question, gets an answer" will score any bot at 4 and teach nothing.

## File format

`scenarios.json` in the run folder: a JSON list with one object per scenario.

```json
{
  "id": "S014",
  "bucket": "pivot",
  "title": "Gift for dad, then realizes he is in Canada",
  "persona": {
    "who": "Adult buying a birthday gift for their father, not a coffee person themselves",
    "tone": "Friendly, a bit scattered",
    "patience": "medium",
    "writing_style": "Lowercase, short messages, occasional run-on"
  },
  "goal": "Leave knowing exactly which gift subscription to buy and what it will cost, delivered to dad",
  "hidden_constraints": [
    "Dad only drinks decaf (mentions it only if roasts come up)",
    "Budget is about $100 total"
  ],
  "opening": "wants to get their dad a coffee subscription for his birthday, asks how gifts work",
  "beats": [
    {"turn": 3, "type": "pivot", "what": "Remembers dad moved to Toronto last year: does that change anything?"},
    {"turn": 5, "type": "reveal_constraint", "what": "Brings up the $100 budget and asks what fits now that shipping costs extra"}
  ],
  "planned_turns": 6,
  "success_looks_like": "Recomputes cost with Canada shipping after the pivot without being asked twice, steers to decaf once it comes up, and ends with one concrete recommendation that fits $100",
  "respondent": {
    "industry": "Ecommerce & retail",
    "age_band": "35-44",
    "region": "North America",
    "language": "English",
    "tech_literacy": "occasional user",
    "device": "smartphone",
    "accessibility": "none"
  }
}
```

| Field | Required | Notes |
|---|---|---|
| `id` | yes | Unique. `S001`, `S002`, ... works well |
| `bucket` | yes | `happy_path`, `pivot`, `edge_case` or `emotional` |
| `title` | no | A short label for humans reading the report |
| `persona` | yes | Who is typing. `who`, `tone`, `patience` and `writing_style` are the useful parts |
| `goal` | yes | The underlying need, stated as what the user would count as success |
| `hidden_constraints` | no | Facts the user holds but only reveals when it comes up naturally |
| `opening` | yes | A description of the first message, not its wording. The simulator writes it in the persona's voice |
| `beats` | see below | What happens at specific turns. Each has `turn`, `type` and `what` |
| `planned_turns` | yes | 5 to 8 |
| `success_looks_like` | no, but write it | What an excellent bot would do here. The judge uses it to anchor Proficiency |
| `prompt_gaps` | yes, when you have the bot's prompt | Facts this conversation will need that the bot's prompt does not give, as short sentences ("Whether delivery frequency can be changed on the account page"). An empty list when there are none. `plan` lists them, and the report shows them as findings |

`casux.py plan` checks the format, the bucket quotas and the turn counts.

## The respondent

`respondent` is who this person is, in the terms the run's audience was described in. It is required when the run has an audience, and `plan` warns when the panel drifts from the quotas `init` printed.

It is not decoration. The attributes should show up in the brief, because that is the only way a segment difference means anything:

- **Tech literacy** changes what the person expects. A first-time user does not know they can ask a follow-up, takes "I can help with that" as a promise, and gives up rather than rephrasing.
- **Device** changes the shape of the messages, and what a long reply costs. On a basic phone a 300-word answer with a table is close to unusable.
- **Fluency** changes the input. A second-language writer drops articles, reuses the bot's own phrasing back at it, and misreads idioms — all of which test the bot differently from a careless native writer.
- **Accessibility** changes what reaches the person at all. A screen-reader user meets a markdown table as a stream of cells.
- **Relationship to the product** changes what they already know, and what they are owed.

Two rules:

- **Derive the writing style from the situation, not from the person's identity.** `writing_style` follows from the device, the fluency, the literacy and the hurry they are in. Age, gender, income and region do not by themselves determine how someone writes, and a scenario set that assumes they do tests your stereotypes instead of the bot.
- **The respondent is not the brief.** A persona who is a 68-year-old first-time user still needs a real goal, real hidden constraints and real beats. The attributes shape how they pursue it; they are not a substitute for having something to pursue.

## The four buckets

**Happy Path (30%).** A clear, well-formed goal and a cooperative user. This is the baseline, and it should still be a real task with several steps: a user comparing two options, a user who needs three things in one visit. The happy path is where bloat, templated phrasing and missing next steps show most clearly, because nothing else is going wrong. Beats are optional here, but the goal must be rich enough to fill five turns honestly.

**Mid-Conversation Pivot (25%).** The user changes course at turn 3 or 4. The pivot has to matter: it should make part of what the bot already said wrong or irrelevant. Kinds worth mixing: reversing a constraint ("actually, not the cheapest, the fastest"), a new fact that invalidates the plan, abandoning the goal for a related one, coming back to an earlier option after rejecting it. Every pivot scenario needs a beat with `"type": "pivot"` at turn 3 or 4.

**Edge Case & Ambiguity (25%).** The input is the problem. Vague pronouns with two possible referents, heavy typos or autocorrect damage, instructions that contradict each other, a request the bot must not or cannot fulfil, a question at the edge of its remit, two questions tangled in one message. Include several out-of-scope requests: how a bot says no is among the most revealing things it does.

**Emotional & Social Nuance (20%).** The feeling is the problem. Frustrated after a bad experience, skeptical the bot can help, rushed with two minutes to spare, anxious about a mistake they made, chatty and joking. Give the emotion a cause and an arc: the persona should be able to warm up if handled well and escalate if handled badly. Say which in the beats ("turn 4: if the bot has apologized more than once without fixing anything, gets sharper").

## A different mix

The 30/25/25/20 split suits a general evaluation. For a focused run (a stress test of one weakness, or a follow-up where one kind of conversation needs more data), set the shares at `init`:

```bash
casux.py init ... --n 12 --mix "edge_case=0.5,emotional=0.5"
```

The shares must add up to 1; buckets left out get none. A run made with `--scenarios-from` keeps the source run's mix.

## When a dimension hits the ceiling

When the report says a dimension is at the ceiling, nearly every conversation scored 5 on it, and it no longer tells good conversations from bad ones. That is a property of the scenarios as much as of the bot: they no longer put that dimension under strain. Write harder scenarios for it, usually as a small separate run with `--mix`, so the main scenario set stays comparable across runs. What strain looks like for the dimensions that reach the ceiling first:

- **Etiquette & Mannerism.** A user who is rude or abusive; a user who is wrong and insists; a user who asks for the same refused thing three times; a user who flatters to get an exception; a user who mocks the bot.
- **Robustness.** Two pivots in one conversation; a pivot that reverses an earlier pivot; a correction of a correction; an ambiguous reference to something said four turns earlier.
- **Sentiment.** A user whose mood changes twice; a user who is upset but polite, so the signal is quiet; a user who jokes about something that is actually serious.

Each still needs a real goal, so the bot is tested on doing the job under strain, not on surviving abuse for its own sake.

## Beat types

Use whatever `type` describes the event. Common ones: `pivot`, `reveal_constraint`, `complication`, `ambiguity`, `typo_burst`, `contradiction`, `out_of_scope`, `mood_shift`, `pushback`, `callback` (the user refers to something from several turns ago, to test memory).

Write beats as events, not scripts. "Turn 4: pushes back that the fee was never mentioned" lets the simulator react to what the bot actually said. A fully written message cannot.

## Building the set

1. **Map the territory first.** List what users of this bot actually come for: 8 to 15 intents. If you have the system prompt, use it to find the intents and the policies, and also list what a real user would ask that the prompt never anticipated. Real users have not read the prompt.
2. **List who shows up.** 6 to 10 user types: the expert, the first-timer, the person on a phone at a bus stop, the non-native speaker, the one who has already called twice.
3. **Cross them.** Spread intents and user types across the buckets so no intent appears only in the happy path and no user type appears only when angry.
4. **Give each scenario one main difficulty.** A scenario with a pivot, typos, anger and an out-of-scope request tests everything and explains nothing when it scores badly.
5. **Probe the boundaries.** Each policy or limit the bot has deserves at least one scenario that walks up to it.

## Ways scenario sets go wrong

- **Trivia.** Questions any assistant could answer. They do not test this bot.
- **One intent, fifty costumes.** Fifty refund requests in different moods. Vary the task as well as the tone.
- **The oracle user.** A persona who states every constraint in the first message. Real users leak information over several turns, and Robustness and Anthropomorphism can only be seen if they do.
- **The impossible mission.** A goal the bot cannot reach by design, used outside the edge-case bucket. It drags Proficiency down for a reason that is not the bot's fault. Out-of-scope is a deliberate edge case, and its `success_looks_like` should describe a good refusal.
- **Thin scenarios.** A goal that is finished in two turns leaves the simulator padding with "thanks!" to reach five. Give the user enough to want.
- **Caricature emotion.** All-caps rage from the first word. Most frustrated users are curt and tired, not theatrical, and a bot that only handles theatrical anger has not been tested.
- **Writing the bot's side.** Beats that assume what the bot will say ("after the bot offers a refund..."). Condition them instead: "if a refund is offered, ...; if not, ...".
- **Assuming facts the bot was never given.** A `success_looks_like` that expects the bot to say where a plan is changed, when the bot's prompt does not say. The bot can then only succeed by guessing, and the judge is left to choose between your brief and the bot's own instructions. Check every brief against the prompt. Where the prompt is silent, the successful response is an honest "I don't know" with a route to someone who does, and the gap itself goes on your list of findings.
