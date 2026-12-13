# Connecting the target chatbot

The harness needs one thing from a target: given the conversation so far and a new user message, return the bot's reply. Five adapters cover the ways that can happen. Choose at `init`; the choice is stored in the run's `config.json`.

## Contents

- [claude-cli: a system prompt, no API key](#claude-cli)
- [anthropic: a system prompt through the Claude API](#anthropic)
- [openai: any OpenAI-compatible endpoint](#openai)
- [url: a chatbot or agent already running at a URL](#url)
- [command: anything else you can script](#command)
- [manual: a bot only you can reach](#manual)
- [If a reply contains your own details](#if-a-reply-contains-your-own-details)
- [Things to settle before a large run](#things-to-settle-before-a-large-run)

## claude-cli

For "here is my system prompt, test it" when the bot runs on a Claude model. Uses the local `claude` command and its existing sign-in, so there is nothing to install or configure.

```bash
casux.py init --name "Larkspur support" --domain "Coffee subscription support" \
  --adapter claude-cli --model claude-opus-5-5 --system-prompt-file ./prompt.md
```

- `--model`: the model the bot runs on in production. Ask the user if they have not said. If they do not know or do not mind, leave it out and the default (`claude-opus-5-5`) is used.
- The bot runs with the given system prompt and no tools, project files, CLAUDE.md or plugins. Each conversation is its own session.
- **It is close to the prompt alone, not identical.** Claude Code adds a one-line preamble, an environment block (working directory, operating system, date, model) and the signed-in account's email address to every session, and no option removes them. The adapter does three things about it: it runs the bot from a neutral temporary folder, it appends a note to the prompt telling the bot those details belong to the test tool and must not be used, and it scans every reply for the tester's own details (see "If a reply contains your own details" below). When the result has to match production exactly, use the `anthropic` adapter, which sends the prompt and nothing else.
- It tests the prompt, not a deployment. If the real product adds retrieval, tools or a wrapper around the prompt, the results describe the prompt alone. Say so in the report.
- Calls count against the user's Claude Code usage.

## anthropic

The same case through the Claude API, for users who want API-exact behavior or request parameters.

```bash
pip install anthropic
casux.py init --name "..." --domain "..." --adapter anthropic --model claude-opus-5-5 \
  --system-prompt-file ./prompt.md
```

- Credentials come from the environment: `ANTHROPIC_API_KEY`, or a profile from `ant auth login`. Nothing is stored in the run.
- `--extra-body '{"output_config": {"effort": "low"}}'` merges extra request fields into every call, to mirror production settings.
- If the model declines a message, the refusal is recorded as that turn's reply. A real user would have met it too, so it belongs in the transcript.

## openai

For any endpoint that accepts the OpenAI chat-completions format: OpenAI, OpenRouter, a gateway, or a local server such as Ollama or vLLM.

```bash
casux.py init --name "..." --domain "..." --adapter openai \
  --base-url https://api.openai.com/v1 --model <model id> --api-key-env OPENAI_API_KEY \
  --system-prompt-file ./prompt.md
```

- `--api-key-env` takes the **name** of the environment variable. The key itself is never written to disk. Leave it out for local servers that need none.
- `--system-prompt-file` is optional. Leave it out when the endpoint already applies its own prompt (a deployed assistant behind a compatible API).
- The full history is sent on every turn.
- `--extra-body '{"temperature": 0.7}'` adds request fields.

## url

For a chatbot or agent that is already running and answers on an address. This is the adapter for testing the thing itself rather than a prompt: a deployed support bot, an agent behind a webhook, a product API.

```bash
casux.py init --name "..." --domain "..." --adapter url \
  --url https://api.example.com/chat
```

Each turn posts one JSON object:

```json
{
  "message": "the user's new message",
  "session_id": "a uuid, the same for every turn of one conversation",
  "messages": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}],
  "history": [{"role": "user", "content": "..."}],
  "turn": 3
}
```

A stateful endpoint can thread on `session_id` and ignore the rest; a stateless one can rebuild the conversation from `messages`. Sending both means most endpoints work with no configuration at all.

The reply is looked for where endpoints usually put it: `choices[0].message.content`, `reply`, `response`, `answer`, `message`, `output`, `text`, `content`, `result`, the same keys under `data`, and the last entry of `messages`. If yours is somewhere else, say so:

```bash
  --reply-path "result.conversation.last_message.text"
```

Other options, all optional:

| Option | For |
|---|---|
| `--api-key-env MY_TOKEN` | The **name** of the env var holding the key. The key is never written to disk |
| `--auth-header "X-Api-Key: {key}"` | How to send it. Default `Authorization: Bearer {key}` |
| `--header "X-Tenant: acme"` | Any extra header. Repeatable |
| `--message-field prompt` | If the endpoint wants the message under another name |
| `--session-field conversation_id` | Likewise for the session |
| `--request-style openai` | Send a chat-completions body instead (use the `openai` adapter unless you need the extra header options) |
| `--extra-body '{"stream": false}'` | Fields merged into every request |

**Always `ping` first.** It sends two turns and checks the bot still remembers the first at the second. A URL target that silently starts a new session each turn will otherwise produce a set of plausible transcripts and a Robustness score that means nothing.

If `ping` reports that no reply was found, it prints the first 300 characters of the response: find the field holding the text and pass it as `--reply-path`. If the endpoint streams by default, turn streaming off with `--extra-body`; the harness reads one JSON response per turn.

## command

For everything else with an API: a custom REST endpoint, a vendor SDK, a bot behind a websocket. You write a small script; the harness runs it once per turn.

**Contract.** The harness passes one JSON object on stdin:

```json
{
  "scenario_id": "S014",
  "session_id": "6f0c9c0e-...",
  "turn": 3,
  "message": "the new user message",
  "messages": [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."},
    {"role": "user", "content": "the new user message"}
  ],
  "system_prompt": "contents of --system-prompt-file, or empty"
}
```

The script prints the bot's reply, and only the reply, on stdout, and exits 0. Any other exit code is a failure; put the reason on stderr. Exit 75 means "temporary, try again" and the harness retries.

- A **stateless** endpoint uses `messages` (the whole history).
- A **stateful** endpoint uses `session_id` (stable for the whole conversation, unique per conversation) and `message`.

Example for a stateful REST bot:

```python
#!/usr/bin/env python3
import json, os, sys, urllib.request

turn = json.load(sys.stdin)
req = urllib.request.Request(
    "https://bot.example.com/api/chat",
    data=json.dumps({"conversation_id": turn["session_id"], "text": turn["message"]}).encode(),
    headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["BOT_TOKEN"]},
)
try:
    with urllib.request.urlopen(req, timeout=120) as resp:
        print(json.load(resp)["reply"])
except Exception as e:
    print(e, file=sys.stderr)
    sys.exit(75)
```

```bash
casux.py init --name "..." --domain "..." --adapter command --command "python3 /abs/path/adapter.py"
```

Save the adapter script inside the run folder or the user's project so the run can be reproduced. Read secrets from the environment, as above.

If the bot streams, collect the stream and print the final text. If it returns rich content (cards, buttons), print a faithful plain-text rendering, for example `[button: Track my order]`, because the simulated user needs to know what was on screen.

## manual

For a bot with no API you can script: one exposed only as an MCP tool, or a web chat you operate through a browser tool. The simulator fetches each reply itself and hands it to the harness, which records it.

```bash
casux.py init --name "..." --domain "..." --adapter manual
# per turn, after getting the bot's reply by whatever means:
casux.py chat --run <folder> --scenario S014 --message-file msg.txt --reply-file reply.txt
```

This is the one mode where the harness cannot guarantee the transcript, so the rule carries the weight: the reply file holds the bot's output **exactly as returned**, complete, with nothing fixed, trimmed or summarized. Tell the simulator subagents which tool to call and how to keep one bot session per scenario, and add that instruction to their launch prompt. `ping` does not apply here; hold one two-turn exchange by hand first to confirm the bot keeps context.

## If a reply contains your own details

After every turn the harness checks the bot's reply for things it could only have got from the tool running the test: an email address that appears in neither the prompt nor the conversation, the machine's user name or a recognisable part of it, the host name, the home folder path. A hit is recorded on the turn as `leak_suspect`, printed as a warning to the simulator, and listed by `status` and `aggregate`.

How often it happens: while the example was built, the bot used the tester's first name twice in about 470 conversations, once before the harness note existed and once after (it wrote the name, then a note to itself, then corrected the reply). The scan caught both. The note makes it rare; only the `anthropic` adapter rules it out.

Read each flagged conversation with `show`. The check is cautious and can fire on a coincidence, such as a simulated user who happens to share a name with the machine's account. If the reply does carry real details, discard that conversation and record it again:

```bash
casux.py reset --run <folder> --scenario S045
```

Then relaunch a simulator and judges for that scenario id. Do this before the run is shared or committed.

## Things to settle before a large run

- **Run `ping`.** It confirms both that the bot answers and that it remembers the previous turn.
- **Side effects.** If the bot can do real things (refunds, emails, account changes), point the run at a staging or sandbox instance. Simulated users will ask for all of them.
- **Rate limits.** Five simulators run at once by default, so the target sees up to five concurrent calls. For a tightly limited endpoint, launch fewer simulators at a time. The harness retries temporary failures three times with a short backoff.
- **Cost.** A run makes between 5×N and 8×N calls, and every call carries the conversation so far.
- **Timeouts.** 180 seconds per call by default; `--timeout` changes it.
- **Privacy.** Transcripts are stored in the run folder in plain text. If the target is a live product that may return real customer data, keep the run folder out of version control.
