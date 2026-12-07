// The introduction page. Two columns: the agent introducing itself above a
// strip of the four conversation types on the left, and the nine CASUX
// dimensions as cards you turn over on the right.

import { api } from "../api.js";
import { esc } from "../ui.js";
import { builderHtml, wireBuilder } from "./builder.js";
import { dimensionIcon } from "./icons.js";

const LINES = [
  "Hello. I run user tests on chatbots — without users.",
  "Tell me about your bot and who it is meant to serve, and I will build a panel of simulated people, have each of them hold a real conversation with it, and then ask them what it was like.",
  "Nine dimensions. Two measurements of every conversation. One report that says what is weak, for whom, and how to fix it.",
];

/** A simple figure, drawn to match the sketch rather than to be a portrait. */
function avatar() {
  return `<svg class="agent" viewBox="0 0 120 130" aria-hidden="true">
    <circle cx="60" cy="38" r="31" fill="var(--surface)" stroke="var(--ink)" stroke-width="3.5"/>
    <circle cx="48" cy="33" r="3.6" fill="var(--ink)"/>
    <circle cx="72" cy="33" r="3.6" fill="var(--ink)"/>
    <path d="M44 46 Q60 60 76 46" fill="none" stroke="var(--ink)" stroke-width="3.5"
      stroke-linecap="round"/>
    <path d="M60 69 Q22 74 16 128 L104 128 Q98 74 60 69 Z" fill="var(--surface)"
      stroke="var(--ink)" stroke-width="3.5" stroke-linejoin="round"/>
  </svg>`;
}

function dimensionCard(dim, index) {
  const anchors = dim.anchors || {};
  const indicators = (dim.indicators || []).slice(0, 4);
  return `<button class="flip" data-key="${esc(dim.key)}" style="--n:${index}"
      aria-label="${esc(dim.name)} — turn over for what it means" aria-pressed="false"
      aria-describedby="back-${esc(dim.key)}">
    <span class="flip-in">
      <span class="face front">
        <span class="face-top">
          ${dimensionIcon(dim.key)}
          <span class="tag ${esc(dim.group)}">${dim.group === "functional" ? "Functional" : "Social"}</span>
        </span>
        <b class="nm">${esc(dim.name)}</b>
        <span class="asks">${esc(dim.asks || "")}</span>
        <span class="turn">turn over</span>
      </span>
      <span class="face back" id="back-${esc(dim.key)}">
        <span class="face-top">${dimensionIcon(dim.key, "dicon sm")}</span>
        <b class="nm">${esc(dim.name)}</b>
        <span class="anchor"><i>5</i>${esc(anchors["5"] || "")}</span>
        <span class="anchor"><i>3</i>${esc(anchors["3"] || "")}</span>
        <span class="anchor"><i>1</i>${esc(anchors["1"] || "")}</span>
        ${indicators.length ? `<span class="items">Asked as: “${
          esc(indicators[0].self_item || indicators[0].text)}”</span>` : ""}
      </span>
    </span>
  </button>`;
}

export async function render(target, _params) {
  const [instrument, catalogue] = await Promise.all([api.instrument(), api.audience()]);
  const dims = instrument.dimensions || [];

  target.innerHTML = `
    <div class="intro">
      <section class="intro-left">
        <div class="say">
          ${avatar()}
          <div class="bubble"><p class="sr-only">${LINES.map(esc).join(" ")}</p><div id="bubble" aria-hidden="true"><p class="said"></p></div></div>
        </div>

        <div class="strip">
          <div class="strip-label">Start a study</div>
          ${builderHtml()}
        </div>
      </section>

      <section class="intro-right">
        <div class="grid-label">The nine dimensions · <span class="muted">click a card</span></div>
        <div class="dimgrid">${dims.map(dimensionCard).join("")}</div>
      </section>
    </div>

    <p class="muted small" style="margin:26px auto 0;max-width:72ch;text-align:center">
      CASUX is a nine-dimension user-experience scale for conversational agents (Faruk et al., 2025),
      built as a questionnaire real users fill in. Here, simulated users stand in for them. The scores
      find failure patterns and compare versions of one bot; they are not a measurement of what real
      users would report.</p>`;

  // The agent says its piece rather than having it already written down.
  const said = target.querySelector(".said");
  const bubble = target.querySelector("#bubble");
  let line = 0;
  let at = 0;
  let timer = null;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  function type() {
    if (line >= LINES.length) return;
    if (at === 0 && line > 0) {
      const p = document.createElement("p");
      p.className = "said";
      bubble.appendChild(p);
    }
    const node = bubble.lastElementChild;
    if (!node) return;          // the view was replaced while a tick was pending
    at += 1;
    node.textContent = LINES[line].slice(0, at);
    if (at >= LINES[line].length) {
      line += 1;
      at = 0;
      timer = setTimeout(type, 420);
    } else {
      timer = setTimeout(type, 12);
    }
  }

  if (reduce) {
    bubble.innerHTML = LINES.map((text) => `<p class="said">${esc(text)}</p>`).join("");
  } else {
    said.textContent = "";
    timer = setTimeout(type, 260);
  }

  // Turning a card over. Click, Enter and Space all work since it is a button.
  target.querySelectorAll(".flip").forEach((card) => {
    card.addEventListener("click", () => {
      card.setAttribute("aria-pressed", String(card.classList.toggle("on")));
    });
  });

  wireBuilder(target.querySelector("#builder"), catalogue);

  return () => clearTimeout(timer);
}
