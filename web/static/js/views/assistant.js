// The assistant panel at the top of the overview page.
//
// A real chat: the agent introduces itself, and then you can ask it things.
// Answers come back from /api/ask as blocks — paragraphs, lists, term/meaning
// pairs — never as HTML, and are built here with the DOM API, so nothing the
// server sends is ever parsed as markup.

import { api } from "../api.js";

const PLACEHOLDER = "Ask a question…";

/** The assistant's face. Flat, geometric, and the same figure as the brand. */
function face() {
  return `<svg class="chat-av" viewBox="0 0 44 44" aria-hidden="true">
    <circle cx="22" cy="22" r="21" class="av-disc"/>
    <circle cx="22" cy="17" r="6.6" class="av-ink"/>
    <path d="M22 26.5c-6.6 0-11.4 4-12.4 10.2a21 21 0 0 0 24.8 0C33.4 30.5 28.6 26.5 22 26.5Z"
      class="av-ink"/>
  </svg>`;
}

function sendIcon() {
  return `<svg viewBox="0 0 24 24" aria-hidden="true" class="ic">
    <path d="M3.4 20.4 21.9 12 3.4 3.6 3.4 10.1 16.5 12 3.4 13.9Z" fill="currentColor"/>
  </svg>`;
}

export function assistantHtml() {
  return `<section class="chat" aria-label="CASUX assistant">
  <header class="chat-top">
    ${face()}
    <div class="chat-who">
      <p class="chat-name">CASUX Assistant <span class="chat-kind">Guide</span></p>
      <p class="chat-state"><i class="live" aria-hidden="true"></i>Online · Ask me about CASUX
        or this app</p>
    </div>
    <button type="button" class="chat-reset ghost" data-act="reset"
      title="Start the conversation again" aria-label="Start the conversation again">↺</button>
  </header>

  <div class="chat-log" id="chatlog" role="log" aria-live="polite" aria-label="Conversation"></div>

  <div class="chat-quick" id="chatquick" role="group" aria-label="Suggested questions"></div>

  <form class="chat-ask" id="chatask">
    <label class="vh" for="chatq">Ask the assistant a question</label>
    <input class="chat-field" id="chatq" name="q" type="text" maxlength="400" autocomplete="off"
      placeholder="${PLACEHOLDER}">
    <button class="chat-send primary" type="submit" aria-label="Send the question">${sendIcon()}</button>
  </form>

  <p class="chat-foot">Looked up in the CASUX instrument and this app's own documentation. No model
    is called, and nothing you type here leaves this machine.</p>
</section>`;
}

// ----------------------------------------------------------------- rendering

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

function clock() {
  return new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

/** One block from the server, as DOM. Unknown types are ignored rather than
 *  guessed at, so a newer server cannot inject anything odd into an old page.
 *
 *  Pass `jobs` and the structure is built with its text left empty, each
 *  element pushed on in reading order for the typewriter to fill. The shape of
 *  the answer is therefore identical whether it is typed or not. */
function blockNode(block, jobs) {
  if (!block || typeof block !== "object") return null;
  const fill = (node, value) => {
    if (jobs) jobs.push({ el: node, text: value || "" });
    else node.textContent = value || "";
    return node;
  };
  if (block.type === "p") return fill(el("p", "b-p"), block.text);
  if (block.type === "note") {
    const note = el("p", "b-note");
    note.appendChild(el("b", null, "Note "));
    note.appendChild(fill(el("span"), block.text));
    return note;
  }
  if (block.type === "list") {
    const list = el("ul", "b-list");
    (block.items || []).forEach((item) => list.appendChild(fill(el("li"), item)));
    return list;
  }
  if (block.type === "dl") {
    const list = el("dl", "b-dl");
    (block.items || []).forEach((item) => {
      list.appendChild(fill(el("dt"), item.term));
      list.appendChild(fill(el("dd"), item.desc));
    });
    return list;
  }
  return null;
}

function bubbleNode(className) {
  const row = el("div", `msg ${className}`);
  if (className === "from-bot") row.insertAdjacentHTML("beforeend", face());
  const body = el("div", "msg-body");
  row.appendChild(body);
  return { row, body };
}

export function wireAssistant(root) {
  if (!root) return () => {};
  const log = root.querySelector("#chatlog");
  const quick = root.querySelector("#chatquick");
  const form = root.querySelector("#chatask");
  const field = root.querySelector("#chatq");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  let timers = [];
  let dead = false;
  let starters = [];
  let busy = false;

  const later = (fn, ms) => { const id = setTimeout(fn, ms); timers.push(id); return id; };
  const stopTimers = () => { timers.forEach(clearTimeout); timers = []; };
  const toBottom = () => { log.scrollTop = log.scrollHeight; };

  function stamp(body) {
    body.appendChild(el("span", "msg-time", clock()));
  }

  function userMessage(text) {
    const { row, body } = bubbleNode("from-me");
    body.appendChild(el("p", "b-p", text));
    stamp(body);
    log.appendChild(row);
    toBottom();
  }

  // ------------------------------------------------------------ typing
  // The assistant writes its answers out rather than pasting them in, at a
  // rate near a fast touch-typist's, so the words arrive at about the speed
  // you read them. A long answer would take half a minute at that rate, so
  // there is a ceiling: past roughly four hundred characters the writing
  // speeds up to land inside TYPE_LONGEST. Four lines and forty both read as
  // writing, and neither makes you wait.
  const TYPE_TICK = 16;        // ms between frames
  const TYPE_RATE = 85;        // characters a second, for a short message
  const TYPE_LONGEST = 5000;   // ms: the most any one message may take
  let finishTyping = null;     // set while something is being written

  function typeInto(jobs, whenDone) {
    const total = jobs.reduce((n, job) => n + job.text.length, 0);
    if (!total) { whenDone(); return; }
    const span = Math.min((total / TYPE_RATE) * 1000, TYPE_LONGEST);
    const perTick = Math.max(1, Math.ceil(total / (span / TYPE_TICK)));
    const caret = el("span", "caret");
    let at = 0;        // index into jobs
    let into = 0;      // characters written of jobs[at]
    let tick = null;

    const done = () => {
      if (tick) clearTimeout(tick);
      tick = null;
      for (; at < jobs.length; at += 1) jobs[at].el.textContent = jobs[at].text;
      caret.remove();
      finishTyping = null;
      whenDone();
    };
    finishTyping = done;

    const step = () => {
      if (dead) return;
      let budget = perTick;
      while (budget > 0 && at < jobs.length) {
        const job = jobs[at];
        const take = Math.min(budget, job.text.length - into);
        into += take;
        budget -= take;
        job.el.textContent = job.text.slice(0, into);
        if (into < job.text.length) break;
        at += 1;
        into = 0;
      }
      if (at >= jobs.length) { done(); return; }
      jobs[at].el.appendChild(caret);     // the cursor follows the writing
      toBottom();
      tick = later(step, TYPE_TICK);
    };
    step();
  }

  /** A bot message, written out a few characters at a time. With motion
   *  reduced, or when the panel is being reset, it simply appears. */
  function botMessage(blocks, { title, instant, onDone } = {}) {
    const { row, body } = bubbleNode("from-bot");
    log.appendChild(row);
    if (title) body.appendChild(el("p", "msg-title", title));

    const end = () => {
      stamp(body);
      toBottom();
      if (onDone) onDone();
    };

    if (instant || reduce || !blocks.length) {
      blocks.forEach((block) => {
        const node = blockNode(block);
        if (node) body.appendChild(node);
      });
      end();
      return;
    }

    const jobs = [];
    blocks.forEach((block) => {
      const node = blockNode(block, jobs);
      if (node) body.appendChild(node);
    });
    toBottom();
    typeInto(jobs, end);
  }

  function thinking() {
    const { row, body } = bubbleNode("from-bot");
    row.classList.add("is-thinking");
    const dots = el("span", "typing");
    dots.setAttribute("aria-label", "Looking that up");
    dots.appendChild(el("i"));
    dots.appendChild(el("i"));
    dots.appendChild(el("i"));
    body.appendChild(dots);
    log.appendChild(row);
    toBottom();
    return row;
  }

  function setChips(items) {
    quick.textContent = "";
    (items || []).forEach((item) => {
      const button = el("button", "qchip", item.label);
      button.type = "button";
      button.dataset.q = item.q;
      quick.appendChild(button);
    });
    quick.hidden = !(items || []).length;
  }

  function errorMessage(text) {
    botMessage([{ type: "p", text }], { instant: true });
  }

  async function ask(question) {
    if (busy || !question.trim()) return;
    if (finishTyping) finishTyping();   // never write two answers at once
    busy = true;
    field.value = "";
    setChips([]);
    userMessage(question.trim());
    const pending = thinking();
    try {
      const reply = await api.ask(question.trim());
      if (dead) return;
      pending.remove();
      const next = reply.suggestions && reply.suggestions.length
        ? reply.suggestions : starters;
      // The chips arrive when it has finished writing, not before: offering
      // the next question mid-sentence is what makes a panel feel canned.
      botMessage(reply.blocks || [], {
        title: reply.confident ? null : reply.title,
        onDone: () => setChips(next),
      });
    } catch (error) {
      if (dead) return;
      pending.remove();
      errorMessage(`I could not reach the server to look that up — ${error.message}`);
      setChips(starters);
    } finally {
      busy = false;
      if (!dead) field.focus();
    }
  }

  async function open(instant) {
    if (finishTyping) finishTyping();
    log.textContent = "";
    setChips([]);
    try {
      const intro = await api.askStart();
      if (dead) return;
      starters = intro.suggestions || [];
      botMessage(intro.greeting || [], { instant, onDone: () => setChips(starters) });
    } catch (error) {
      if (dead) return;
      errorMessage(`The assistant could not start — ${error.message}`);
    }
  }

  // Clicking the log, or pressing Escape, puts the rest of the answer up at
  // once. Watching a machine type is charming exactly once.
  log.addEventListener("click", () => { if (finishTyping) finishTyping(); });
  field.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && finishTyping) finishTyping();
  });

  quick.addEventListener("click", (event) => {
    const button = event.target.closest(".qchip");
    if (button) ask(button.dataset.q);
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    ask(field.value);
  });

  root.querySelector("[data-act=reset]").addEventListener("click", () => {
    stopTimers();
    open(true);
  });

  open(false);

  return () => { dead = true; stopTimers(); };
}
