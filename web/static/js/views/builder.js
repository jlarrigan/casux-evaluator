// The study builder, as it sits in the card under the introduction.
//
// Three steps you pick between the way you pick a panel value: 1 the bot,
// 2 the audience, 3 the study. Only the chosen step's content is shown, so the
// whole thing stays inside half a column.

import { api } from "../api.js";
import { BUCKETS, esc, toast } from "../ui.js";
import { facetIcon, valueIcon } from "./icons.js";

const TARGETS = [
  { id: "claude-cli", adapter: "claude-cli", name: "Claude", sub: "your Claude Code sign-in",
    note: "No API key needed. Claude Code adds its own environment block to the bot's context; the harness tells it to ignore that and scans every reply.",
    needs: ["prompt", "model"], model: "claude-opus-5-5" },
  { id: "anthropic", adapter: "anthropic", name: "Claude API", sub: "your own key",
    note: "The exact test of a production prompt. Needs the anthropic package and credentials in the environment.",
    needs: ["prompt", "model"], model: "claude-opus-5-5" },
  { id: "openai", adapter: "openai", name: "OpenAI", sub: "GPT models",
    note: "GPT models through the official API.",
    needs: ["prompt", "model", "key"], base_url: "https://api.openai.com/v1", model: "gpt-4o" },
  { id: "other-model", adapter: "openai", name: "Another provider", sub: "OpenRouter, Ollama, Groq…",
    note: "Anything speaking the OpenAI chat format: OpenRouter, Together, Groq, Mistral, Ollama, vLLM, Azure.",
    needs: ["prompt", "model", "base_url", "key"], base_url: "" },
  { id: "url", adapter: "url", name: "A bot at a URL", sub: "it already exists",
    note: "Paste the address it answers on. The harness sends the message, the session id and the conversation so far, and finds the reply in the response.",
    needs: ["url"] },
  { id: "command", adapter: "command", name: "My own command", sub: "a script you write",
    note: "A small script that takes one JSON turn on stdin and prints the reply.",
    needs: ["command"] },
  { id: "manual", adapter: "manual", name: "By hand", sub: "you paste the replies",
    note: "You fetch each reply yourself. Nothing can be simulated automatically.",
    needs: [] },
];

const BUCKET_SHARE = { happy_path: 0.30, pivot: 0.25, edge_case: 0.25, emotional: 0.20 };

// More values than this and the card offers a list instead of a tile grid.
// Twelve keeps occupation (10) as tiles and sends only the really long lists
// — industry, language, region — to a dropdown.
const CHIP_LIMIT = 12;


const STEPS = [
  ["bot", "The bot"],
  ["audience", "The audience"],
  ["study", "The study"],
];

/** Whole counts from shares, remainder to the largest fractions — as casux.py does. */
function quotas(n) {
  const raw = Object.entries(BUCKET_SHARE).map(([k, s]) => [k, n * s]);
  const out = Object.fromEntries(raw.map(([k, v]) => [k, Math.floor(v)]));
  let left = n - Object.values(out).reduce((a, b) => a + b, 0);
  raw.sort((a, b) => (b[1] - Math.floor(b[1])) - (a[1] - Math.floor(a[1])));
  for (let i = 0; i < left; i += 1) out[raw[i][0]] += 1;
  return out;
}

export function builderHtml() {
  return `<div class="builder" id="builder">
    <div class="steps-pick" aria-label="Study setup steps">
      ${STEPS.map(([key, name], i) => `<button type="button" class="chip step-chip${
        i === 0 ? " on" : ""}" data-step="${key}"${i === 0 ? ' aria-current="step"' : ""}>
        <i>${i + 1}</i>${esc(name)}<em class="dot" hidden>●</em></button>`).join("")}
    </div>
    <div class="step-body" id="stepbody"></div>
    <div class="builder-foot">
      <button type="button" class="primary" id="create">Create the study</button>
      <a class="btn" href="#/runs">See the runs</a>
      <span class="muted small" id="cost"></span>
    </div>
    <div id="builder-result"></div>
  </div>`;
}

/** A fresh, empty study. Exported so a check can drive the steps without a DOM. */
export function newState() {
  return {
    step: "bot",
    target: TARGETS[0],
    panel: {},                 // facet -> [values]
    preset: null,
    deckIndex: 0,              // which audience card is on top
    fields: { n: "50", judges: "1", scoring: "dimensions", self_report: true, remediation: true },
  };
}

const value = (state, id) => (state.fields[id] ?? "").toString().trim();
const sampleOf = (state) => Math.max(1, Number(state.fields.n) || 50);

/** Is this step carrying everything it has to before a study can be made? */
export function stepReady(step, state) {
  const get = (id) => value(state, id);
  if (step === "bot") {
    const t = state.target;
    if (!get("domain")) return false;
    if (t.needs.includes("url") && !get("url")) return false;
    if (t.needs.includes("prompt") && !get("system_prompt")) return false;
    if (t.needs.includes("command") && !get("command")) return false;
    if (t.needs.includes("base_url") && !get("base_url")) return false;
    return true;
  }
  if (step === "audience") return true;      // an audience is always optional
  return !!get("name");
}

/** The body of one step. Pure: state and catalogue in, HTML out. */
export function stepHtml(step, state, catalogue) {
  const sample = () => sampleOf(state);

  function botStep() {
    const t = state.target;
    const field = (id, label, hint, value) => `
      <label class="mini-field"><span>${esc(label)}</span>
        <input data-field="${id}" value="${esc(state.fields[id] ?? value ?? "")}"
          placeholder="${esc(hint)}"></label>`;
    let extra = "";
    if (t.needs.includes("url")) {
      extra += field("url", "Its URL", "https://api.example.com/chat");
      extra += `<details class="mini-more"><summary>It needs auth, or the reply is somewhere odd</summary>
        <div class="two">
          ${field("api_key_env", "Env var with the key", "MY_BOT_TOKEN")}
          ${field("auth_header", "How to send it", "Authorization: Bearer {key}")}
          ${field("reply_path", "Where the reply is", "data.reply")}
          ${field("message_field", "Message field", "message")}
        </div>
        <p class="muted small" style="margin:0">Leave empty and the harness sends <code>message</code>,
          <code>session_id</code> and the history, then looks where replies usually are.</p></details>`;
    }
    if (t.needs.includes("base_url")) extra += field("base_url", "API base URL", "https://openrouter.ai/api/v1", t.base_url);
    if (t.needs.includes("model")) extra += field("model", "Model", t.model || "model id", t.model);
    if (t.needs.includes("key")) extra += field("api_key_env", "Env var with the key", "OPENAI_API_KEY");
    if (t.needs.includes("command")) extra += field("command", "Command per turn", "python ./my_bot.py");
    if (t.needs.includes("prompt")) {
      extra += `<label class="mini-field"><span>Its system prompt</span>
        <textarea data-field="system_prompt" rows="5"
          placeholder="Paste the prompt under test.">${esc(state.fields.system_prompt || "")}</textarea></label>`;
    }
    return `<div class="opt-grid">
      ${TARGETS.map((option) => `<button type="button" class="opt${
        option.id === t.id ? " on" : ""}" data-target="${option.id}" title="${esc(option.note)}">
        <b>${esc(option.name)}</b><span>${esc(option.sub)}</span></button>`).join("")}
    </div>
    <p class="muted small opt-note">${esc(t.note)}</p>
    ${field("domain", "What the bot is for", "Customer support for a coffee subscription")}
    ${extra}`;
  }

  /** One facet, as a card in the deck. */
  function facetCard(facet, index, position) {
    const picked = state.panel[facet.key] || [];
    const values = facet.groups
      ? facet.groups.flatMap((g) => g.values)
      : (facet.values || []);
    const many = values.length > CHIP_LIMIT;

    const options = many
      ? `<select class="dpick" data-facet="${esc(facet.key)}">
          <option value="">Choose…</option>
          ${facet.groups
            ? facet.groups.map((g) => `<optgroup label="${esc(g.name)}">${g.values.map((v) =>
                `<option value="${esc(v)}">${esc(v)}</option>`).join("")}</optgroup>`).join("")
            : values.map((v) => `<option value="${esc(v)}">${esc(v)}</option>`).join("")}
        </select>
        <div class="chips picked">${picked.map((v) =>
          `<button type="button" class="chip on" data-facet="${esc(facet.key)}"
             data-value="${esc(v)}">${esc(v)} ×</button>`).join("")}</div>`
      : `<div class="tiles">${values.map((v) =>
          `<button type="button" class="tile opt-chip${picked.includes(v) ? " on" : ""}"
             data-facet="${esc(facet.key)}" data-value="${esc(v)}" title="${esc(v)}">
             ${valueIcon(facet.key, v)}<span>${esc(v)}</span>
             <i class="pick" aria-hidden="true">✓</i></button>`).join("")}</div>`;

    const chosen = !picked.length ? "anyone"
      : picked.length === 1 ? `everyone: ${picked[0]}`
      : `${picked.length} groups of ~${Math.floor(sample() / picked.length)}`;

    return `<article class="dcard ${position}" data-facet="${esc(facet.key)}" data-i="${index}">
      <span class="tick" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"
          stroke-linecap="round" stroke-linejoin="round"><path d="M4 12.5l5.5 5.5L20 7"/></svg></span>
      <header class="dcard-head">${facetIcon(facet.key)}
        <div><b>${esc(facet.name)}</b><span>${esc(facet.asks || "")}</span></div></header>
      <div class="dcard-opts">${options}</div>
      ${facet.note ? `<p class="dcard-note">${esc(facet.note)}</p>` : ""}
      <footer class="dcard-foot">
        <span class="chosen">${esc(chosen)}</span>
        <button type="button" class="chip skip" data-skip="${index}">Any — skip</button>
        <button type="button" class="chip go${picked.length ? " on" : ""}" data-go="${index}">Next →</button>
      </footer>
    </article>`;
  }

  function summaryCard(index, position) {
    const rows = catalogue.facets.map((facet) => {
      const picked = state.panel[facet.key] || [];
      if (!picked.length) return "";
      return `<div class="sum-row">${facetIcon(facet.key)}
        <b>${esc(facet.name)}</b>
        <span>${picked.map(esc).join(", ")}</span></div>`;
    }).filter(Boolean).join("");
    return `<article class="dcard summary ${position}" data-i="${index}">
      <header class="dcard-head"><div><b>Your panel</b>
        <span>${rows ? "This is who the bot will meet." : "No audience set — the panel is simply users of this product."}</span></div></header>
      <div class="dcard-opts sum">${rows || ""}</div>
      <footer class="dcard-foot">
        <button type="button" class="chip" data-go="restart">Start again</button>
        <button type="button" class="chip on" data-step-to="study">To the study →</button>
      </footer>
    </article>`;
  }

  function audienceStep() {
    const deck = catalogue.facets;
    const at = Math.max(0, Math.min(state.deckIndex || 0, deck.length));
    const cards = deck.map((facet, i) =>
      facetCard(facet, i, i < at ? "gone" : i === at ? "now" : "soon")).join("")
      + summaryCard(deck.length, deck.length < at ? "gone" : deck.length === at ? "now" : "soon");
    return `<div class="deck" data-count="${deck.length}">
      <div class="deck-top">
        <div class="chips">${catalogue.presets.map((p) =>
          `<button type="button" class="chip preset tiny${state.preset === p.key ? " on" : ""}"
             data-preset="${esc(p.key)}" title="${esc(p.note)}">${esc(p.name)}</button>`).join("")}
          <button type="button" class="chip tiny" data-preset="">Clear</button></div>
      </div>
      <div class="deck-stack">${cards}</div>
      <div class="deck-foot">
        <button type="button" class="chip tiny" data-back="1" ${at === 0 ? "disabled" : ""}>← Back</button>
        <div class="dots">${deck.map((f, i) => `<i class="${
          i === at ? "on" : (state.panel[f.key] || []).length ? "done" : ""}"></i>`).join("")}</div>
        <span class="muted small">${Math.min(at + 1, deck.length + 1)} / ${deck.length + 1}</span>
      </div>
    </div>`;
  }

  function studyStep() {
    const q = quotas(sample());
    const field = (id, label, hint, attrs = "") => `
      <label class="mini-field"><span>${esc(label)}</span>
        <input data-field="${id}" value="${esc(state.fields[id] ?? "")}"
          placeholder="${esc(hint)}" ${attrs}></label>`;
    return `<div class="two">
      ${field("name", "Bot name", "Larkspur support")}
      ${field("label", "This run is…", "baseline")}
    </div>
    <div class="two">
      ${field("n", "Conversations", "50", 'type="number" min="4" max="500"')}
      <label class="mini-field"><span>Judges</span>
        <select data-field="judges">
          <option value="1"${state.fields.judges === "1" ? " selected" : ""}>One</option>
          <option value="2"${state.fields.judges === "2" ? " selected" : ""}>Two, independent</option>
        </select></label>
    </div>
    <div class="strip-cards" style="margin:4px 0 12px">
      ${BUCKETS.map(([key, name]) => `<div class="mini">
        <b>${q[key]}</b><span>${esc(name)}</span></div>`).join("")}
    </div>
    <p class="muted small" style="margin:-6px 0 12px">How the ${sample()} conversations split across the
      four kinds.</p>
    <label class="check small"><input type="checkbox" data-field="self_report"
      ${state.fields.self_report ? "checked" : ""}>
      <span><b>Ask each simulated user to fill in CASUX</b> — the person who held the conversation
        rates it, as a real participant would. The judge scores it separately either way.</span></label>
    <label class="check small"><input type="checkbox" data-field="remediation"
      ${state.fields.remediation ? "checked" : ""}>
      <span><b>Write a remediation plan</b> — ready-to-paste fixes for every dimension below 4.00.</span></label>`;
  }

  return step === "bot" ? botStep() : step === "audience" ? audienceStep() : studyStep();
}

export function wireBuilder(root, catalogue) {
  const state = newState();

  const body = root.querySelector("#stepbody");
  const cost = root.querySelector("#cost");
  const result = root.querySelector("#builder-result");

  const get = (id) => value(state, id);
  const sample = () => sampleOf(state);
  const ready = (step) => stepReady(step, state);

  function draw() {
    body.innerHTML = stepHtml(state.step, state, catalogue);
    root.querySelectorAll(".step-chip").forEach((chip) => {
      const on = chip.dataset.step === state.step;
      chip.classList.toggle("on", on);
      if (on) chip.setAttribute("aria-current", "step"); else chip.removeAttribute("aria-current");
      chip.querySelector(".dot").hidden = !ready(chip.dataset.step);
    });
    const judges = Number(state.fields.judges) || 1;
    const n = sample();
    cost.textContent = `~${n * 5}–${n * 8} calls to the bot, ${n * judges} judge call${
      n * judges === 1 ? "" : "s"}${state.fields.self_report ? `, ${n} questionnaires` : ""}.`;
    wireBody();
  }

  function wireBody() {
    body.querySelectorAll("[data-field]").forEach((node) => {
      const key = node.dataset.field;
      const event = node.type === "checkbox" || node.tagName === "SELECT" ? "change" : "input";
      node.addEventListener(event, () => {
        state.fields[key] = node.type === "checkbox" ? node.checked : node.value;
        // Only these change what else is on screen.
        if (key === "n" || key === "judges" || key === "self_report") draw();
        else root.querySelectorAll(".step-chip").forEach((chip) => {
          chip.querySelector(".dot").hidden = !ready(chip.dataset.step);
        });
      });
    });
    body.querySelectorAll("[data-target]").forEach((button) => {
      button.addEventListener("click", () => {
        state.target = TARGETS.find((t) => t.id === button.dataset.target);
        draw();
      });
    });
    body.querySelectorAll("[data-preset]").forEach((button) => {
      button.addEventListener("click", () => {
        const key = button.dataset.preset;
        state.panel = {};
        state.preset = key || null;
        state.deckIndex = 0;
        if (key) {
          const preset = catalogue.presets.find((p) => p.key === key);
          for (const [facet, shares] of Object.entries(preset.mix)) state.panel[facet] = Object.keys(shares);
        }
        draw();
      });
    });
    body.querySelectorAll("[data-step-to]").forEach((button) => {
      button.addEventListener("click", () => { state.step = button.dataset.stepTo; draw(); });
    });
    wireDeck();
  }

  /** The audience deck drives its own DOM: a redraw mid-swipe would kill it. */
  function wireDeck() {
    const deck = body.querySelector(".deck");
    if (!deck) return;
    const cards = Array.from(deck.querySelectorAll(".dcard"));
    const last = cards.length - 1;                 // the summary card
    const dots = Array.from(deck.querySelectorAll(".dots i"));
    const counter = deck.querySelector(".deck-foot .muted");
    const back = deck.querySelector("[data-back]");
    let advance = null;

    function show(next) {
      clearTimeout(advance);
      state.deckIndex = Math.max(0, Math.min(next, last));
      cards.forEach((card, i) => {
        card.classList.remove("now", "soon", "gone", "ticked");
        card.classList.add(i < state.deckIndex ? "gone" : i === state.deckIndex ? "now" : "soon");
      });
      dots.forEach((dot, i) => {
        const key = cards[i] && cards[i].dataset.facet;
        dot.className = i === state.deckIndex ? "on"
          : (key && (state.panel[key] || []).length) ? "done" : "";
      });
      if (counter) counter.textContent = `${state.deckIndex + 1} / ${cards.length}`;
      if (back) back.disabled = state.deckIndex === 0;
      if (state.deckIndex === last) refreshSummary();
      const card = cards[state.deckIndex];
      const focus = card && card.querySelector(".chip, select");
      if (focus) focus.focus({ preventScroll: true });
    }

    function described(key) {
      const picked = state.panel[key] || [];
      if (!picked.length) return "anyone";
      if (picked.length === 1) return `everyone: ${picked[0]}`;
      return `${picked.length} groups of ~${Math.floor(sampleOf(state) / picked.length)}`;
    }

    function refresh(card, key) {
      const picked = state.panel[key] || [];
      const chosen = card.querySelector(".chosen");
      if (chosen) chosen.textContent = described(key);
      const go = card.querySelector(".chip.go");
      if (go) go.classList.toggle("on", picked.length > 0);
      const bin = card.querySelector(".chips.picked");
      if (bin) {
        bin.innerHTML = picked.map((v) =>
          `<button type="button" class="chip on" data-facet="${esc(key)}"
             data-value="${esc(v)}">${esc(v)} ×</button>`).join("");
        bin.querySelectorAll(".chip").forEach((chip) => chip.addEventListener("click", () => {
          toggle(card, key, chip.dataset.value, false);
        }));
      }
      state.preset = null;
    }

    function refreshSummary() {
      const card = cards[last];
      const bin = card && card.querySelector(".dcard-opts.sum");
      if (!bin) return;
      const rows = catalogue.facets.map((facet) => {
        const picked = state.panel[facet.key] || [];
        if (!picked.length) return "";
        return `<div class="sum-row">${facetIcon(facet.key)}<b>${esc(facet.name)}</b>
          <span>${picked.map(esc).join(", ")}</span></div>`;
      }).filter(Boolean).join("");
      bin.innerHTML = rows;
      const sub = card.querySelector(".dcard-head span");
      if (sub) {
        sub.textContent = rows ? "This is who the bot will meet."
          : "No audience set — the panel is simply users of this product.";
      }
    }

    /** Add or remove one value, then queue the swipe so several can be picked. */
    function toggle(card, key, value, queue = true) {
      const picked = state.panel[key] || (state.panel[key] = []);
      const at = picked.indexOf(value);
      if (at >= 0) picked.splice(at, 1); else picked.push(value);
      if (!picked.length) delete state.panel[key];
      card.querySelectorAll(`.opt-chip[data-value]`).forEach((chip) => {
        chip.classList.toggle("on", (state.panel[key] || []).includes(chip.dataset.value));
      });
      refresh(card, key);
      clearTimeout(advance);
      if (queue && (state.panel[key] || []).length) {
        card.classList.add("ticked");
        advance = setTimeout(() => show(state.deckIndex + 1), 950);
      } else {
        card.classList.remove("ticked");
      }
    }

    cards.forEach((card) => {
      const key = card.dataset.facet;
      card.querySelectorAll(".opt-chip").forEach((chip) => {
        chip.addEventListener("click", () => toggle(card, key, chip.dataset.value));
      });
      const list = card.querySelector("select.dpick");
      if (list) {
        list.addEventListener("change", () => {
          const value = list.value;
          list.value = "";
          if (!value || (state.panel[key] || []).includes(value)) return;
          toggle(card, key, value);
        });
      }
      card.querySelectorAll(".chips.picked .chip").forEach((chip) =>
        chip.addEventListener("click", () => toggle(card, key, chip.dataset.value, false)));
      const skip = card.querySelector("[data-skip]");
      if (skip) {
        skip.addEventListener("click", () => {
          delete state.panel[key];
          card.querySelectorAll(".opt-chip").forEach((chip) => chip.classList.remove("on"));
          refresh(card, key);
          show(state.deckIndex + 1);
        });
      }
      card.querySelectorAll("[data-go]").forEach((button) =>
        button.addEventListener("click", () =>
          show(button.dataset.go === "restart" ? 0 : state.deckIndex + 1)));
    });

    if (back) back.addEventListener("click", () => show(state.deckIndex - 1));
    deck.addEventListener("keydown", (event) => {
      if (event.key === "ArrowRight") show(state.deckIndex + 1);
      if (event.key === "ArrowLeft") show(state.deckIndex - 1);
    });
    show(state.deckIndex || 0);
  }

  root.querySelectorAll(".step-chip").forEach((chip) => {
    chip.addEventListener("click", () => { state.step = chip.dataset.step; draw(); });
  });

  // ------------------------------------------------------------- create

  root.querySelector("#create").addEventListener("click", async (event) => {
    const button = event.currentTarget;
    const missing = STEPS.filter(([key]) => !ready(key));
    if (missing.length) {
      state.step = missing[0][0];
      draw();
      toast(`${missing[0][1]} still needs something.`, "bad");
      return;
    }
    // The industry is simply the deck's first facet now, so the panel holds it.
    const audience = {};
    for (const [facet, values] of Object.entries(state.panel)) {
      if (values.length === 1) audience[facet] = values[0];
      else if (values.length > 1) {
        const share = Number((1 / values.length).toFixed(4));
        const shares = Object.fromEntries(values.map((v) => [v, share]));
        const total = Object.values(shares).reduce((a, b) => a + b, 0);
        shares[values[0]] = Number((shares[values[0]] + (1 - total)).toFixed(4));
        audience[facet] = shares;
      }
    }
    button.disabled = true;
    button.textContent = "Creating…";
    try {
      const created = await api.createRun({
        name: get("name"), label: get("label"), domain: get("domain"),
        n: Number(get("n")) || 50,
        adapter: state.target.adapter,
        url: get("url") || undefined,
        model: get("model") || state.target.model || undefined,
        base_url: get("base_url") || state.target.base_url || undefined,
        api_key_env: get("api_key_env") || undefined,
        auth_header: get("auth_header") || undefined,
        reply_path: get("reply_path") || undefined,
        message_field: get("message_field") || undefined,
        command: get("command") || undefined,
        system_prompt: get("system_prompt") || undefined,
        judges: Number(state.fields.judges) || 1,
        scoring: state.fields.scoring,
        self_report: !!state.fields.self_report,
        remediation: !!state.fields.remediation,
        audience,
      });
      result.innerHTML = `<pre class="code" style="margin-top:12px">${esc(created.stdout)}</pre>`;
      toast("Study created.", "good");
      if (created.run_id) setTimeout(() => { location.hash = `#/run/${created.run_id}`; }, 800);
    } catch (error) {
      result.innerHTML = `<div class="err" style="margin-top:12px">${esc(error.message)}</div>`;
      toast(error.message, "bad");
    } finally {
      button.disabled = false;
      button.textContent = "Create the study";
    }
  });

  draw();
}
