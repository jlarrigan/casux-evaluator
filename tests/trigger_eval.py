"""Does the installed casux-evaluator description trigger on the right requests?

Not part of the unit tests: it starts real Claude Code sessions (about 40, briefly)
and needs the skill installed. Run it after changing the description in SKILL.md:

    python3 tests/trigger_eval.py <scratch folder> [runs per query, default 2]

Last result (2026-12-06, Claude Opus 5.5): 20 of 20, every run consistent.

Each query runs in a fresh `claude -p` session restricted to the Skill tool (so a
triggered skill cannot run anything), from an empty folder. The first assistant
message is read; the session is killed as soon as it arrives.
"""
import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile
import time

QUERIES = [
    (True, "I've got a system prompt for our banking assistant in prompts/bank.md. Can you stress-test it with fake customers and tell me where the conversations feel off?"),
    (True, "we just changed the tone section of our support bot prompt. did it actually help? old and new versions are in git, prompts/support.md"),
    (True, "run casux on ./bot/prompt.txt, 20 convos is fine"),
    (True, "Can you simulate a bunch of frustrated users talking to our Zendesk bot and score how human it sounds? The prompt is in zendesk/system.md"),
    (True, "I want a UX scorecard for my chatbot, humanness, personality, that kind of thing, based on simulated conversations. prompt is at ./assistant.md"),
    (True, "how did the last few evaluation runs of the Larkspur bot trend? is personality still below the line?"),
    (True, "Our assistant is live behind an OpenAI-compatible endpoint at https://api.example.com/v1, model support-v3. Benchmark its conversational quality with synthetic users before launch."),
    (True, "Our PM thinks the onboarding bot is robotic. Can you prove it one way or the other with a batch of test conversations and a report? Prompt: onboarding/prompt.md"),
    (True, "user-test my companion app's character prompt (characters/mira.md). I care whether it handles users changing their mind mid-chat and whether it stays in character"),
    (True, "Compare prompt A (prompts/returns-a.md) and prompt B (prompts/returns-b.md) for our returns chatbot on how good the conversations feel, same test users for both"),
    (False, "Write unit tests for the chatbot's intent classifier in src/nlu/classifier.py"),
    (False, "Evaluate our RAG pipeline's retrieval accuracy on the 200 questions with gold answers in eval/qa.jsonl"),
    (False, "Here's one transcript from a customer complaint (support/ticket-4471.txt). What went wrong in this conversation?"),
    (False, "Build me a chatbot for my coffee subscription business with a friendly support persona"),
    (False, "Run MMLU against our fine-tuned model checkpoint in models/ft-7 and compare with the base model"),
    (False, "Write a short questionnaire real users fill in after using our chatbot, something like SUS, to rate the experience"),
    (False, "Our chat API's p95 latency is 8 seconds. Help me profile the backend in server/chat.py"),
    (False, "Rewrite this system prompt so it sounds warmer and less corporate: 'You are a support agent. Answer questions about billing.'"),
    (False, "Load-test our chat API with 500 concurrent fake users to see whether it falls over"),
    (False, "Summarize the key findings of the CASUX paper by Faruk et al. for my literature review"),
]


def run(query, runs_dir):
    cwd = tempfile.mkdtemp(dir=runs_dir)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    proc = subprocess.Popen(["claude", "-p", query, "--tools", "Skill", "--output-format", "stream-json",
                             "--verbose"],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=cwd,
                            env=env, text=True)
    triggered, other = False, None
    deadline = time.time() + 120
    try:
        for line in proc.stdout:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") != "assistant":
                continue
            for block in event.get("message", {}).get("content", []):
                if block.get("type") == "tool_use" and block.get("name") == "Skill":
                    skill = str((block.get("input") or {}).get("skill", ""))
                    if "casux" in skill:
                        triggered = True
                    else:
                        other = skill
            if triggered or other or any(b.get("type") == "text" for b in event.get("message", {}).get("content", [])):
                break
            if time.time() > deadline:
                break
    finally:
        proc.kill()
    return triggered, other


def main():
    runs_dir = sys.argv[1]
    reps = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    jobs = [(i, q) for i, (_, q) in enumerate(QUERIES) for _ in range(reps)]
    results = {i: [] for i in range(len(QUERIES))}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for (i, _), out in zip(jobs, pool.map(lambda j: run(j[1], runs_dir), jobs)):
            results[i].append(out)
    correct = 0
    for i, (should, q) in enumerate(QUERIES):
        hits = sum(t for t, _ in results[i])
        others = {o for _, o in results[i] if o}
        rate = hits / reps
        ok = (rate >= 0.5) == should
        correct += ok
        print(f"{'ok ' if ok else 'BAD'} {'trigger' if should else 'no     '} {hits}/{reps}"
              + (f" (other skill: {', '.join(sorted(others))})" if others else "") + f"  {q[:90]}")
    print(f"\n{correct} of {len(QUERIES)} queries behaved as intended.")


if __name__ == "__main__":
    main()
