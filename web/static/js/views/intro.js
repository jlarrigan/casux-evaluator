// The introduction page. Two columns: the assistant you can actually talk to,
// sitting above the panel that starts a study; the nine CASUX dimensions as
// cards you turn over on the right.

import { api } from "../api.js";
import { esc } from "../ui.js";
import { assistantHtml, wireAssistant } from "./assistant.js";
import { builderHtml, wireBuilder } from "./builder.js";
import { dimensionIcon } from "./icons.js";

function dimensionCard(dim, index) {
  const anchors = dim.anchors || {};
  const indicators = (dim.indicators || []).slice(0, 4);
  return `<button class="flip" data-key="${esc(dim.key)}" style="--n:${index}"
      aria-label="${esc(dim.name)} — turn over for what it means">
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
      <span class="face back">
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
      <section class="intro-left">${assistantHtml()}</section>

      <section class="intro-right">
        <div class="grid-label">The nine dimensions · <span class="muted">click a card</span></div>
        <div class="dimgrid">${dims.map(dimensionCard).join("")}</div>
      </section>

      <div class="strip">
        <div class="strip-label">Start a study</div>
        ${builderHtml()}
      </div>
    </div>

    <p class="muted small" style="margin:26px auto 0;max-width:72ch;text-align:center">
      CASUX is a nine-dimension user-experience scale for conversational agents (Faruk et al., 2025),
      built as a questionnaire real users fill in. Here, simulated users stand in for them. The scores
      find failure patterns and compare versions of one bot; they are not a measurement of what real
      users would report.</p>`;

  // Turning a card over. Click, Enter and Space all work since it is a button.
  target.querySelectorAll(".flip").forEach((card) => {
    card.addEventListener("click", () => card.classList.toggle("on"));
  });

  wireBuilder(target.querySelector("#builder"), catalogue);
  const closeChat = wireAssistant(target.querySelector(".chat"));

  return () => closeChat();
}
