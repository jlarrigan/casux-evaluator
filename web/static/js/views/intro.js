// The introduction page. The assistant you can actually talk to on the left,
// the nine CASUX dimensions as cards on the right, and the panel that starts
// a study running the full width under both. A card opens over the page.

import { api } from "../api.js";
import { esc } from "../ui.js";
import { assistantHtml, wireAssistant } from "./assistant.js";
import { builderHtml, wireBuilder } from "./builder.js";
import { dimensionIcon } from "./icons.js";

/** One card in the grid. It carries only what you need to pick it out of
 *  nine: the mark, which half it belongs to, its name and the question it
 *  asks. Everything else waits until you open it. */
function dimensionCard(dim, index) {
  return `<button class="flip" data-key="${esc(dim.key)}" style="--n:${index}"
      aria-label="${esc(dim.name)} — open what it means">
    <span class="flip-in">
      <span class="face front">
        <span class="face-top">
          ${dimensionIcon(dim.key)}
          <span class="tag ${esc(dim.group)}">${dim.group === "functional" ? "Functional" : "Social"}</span>
        </span>
        <b class="nm">${esc(dim.name)}</b>
        <span class="asks">${esc(dim.asks || "")}</span>
      </span>
    </span>
  </button>`;
}

/** What used to be on the back of the card. There is room here, so every
 *  indicator is listed rather than only the first — the back could fit one
 *  and had to drop the rest, which was a limit of the card, not a decision. */
function dimensionSheet(dim) {
  const anchors = dim.anchors || {};
  const indicators = dim.indicators || [];
  return `
    <button class="dim-close" type="button" aria-label="Close">&#215;</button>
    <div class="dim-sheet-top">
      ${dimensionIcon(dim.key)}
      <span class="tag ${esc(dim.group)}">${
        dim.group === "functional" ? "Functional" : "Social"}</span>
    </div>
    <h2 class="dim-sheet-nm" id="dimname">${esc(dim.name)}</h2>
    <p class="dim-sheet-asks">${esc(dim.asks || "")}</p>
    <div class="dim-sheet-label">What a score means</div>
    <span class="anchor"><i>5</i>${esc(anchors["5"] || "")}</span>
    <span class="anchor"><i>3</i>${esc(anchors["3"] || "")}</span>
    <span class="anchor"><i>1</i>${esc(anchors["1"] || "")}</span>
    ${indicators.length ? `<div class="dim-sheet-label">How a simulated user is asked</div>
      <ul class="dim-items">${indicators.map((one) =>
        `<li>${esc(one.self_item || one.text)}</li>`).join("")}</ul>` : ""}`;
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

    <div class="dim-over" id="dimover" hidden>
      <div class="dim-sheet" role="dialog" aria-modal="true"
           aria-labelledby="dimname" tabindex="-1"></div>
    </div>

    <p class="muted small" style="margin:26px auto 0;max-width:72ch;text-align:center">
      CASUX is a nine-dimension user-experience scale for conversational agents (Faruk et al., 2025),
      built as a questionnaire real users fill in. Here, simulated users stand in for them. The scores
      find failure patterns and compare versions of one bot; they are not a measurement of what real
      users would report.</p>`;

  // Opening a card. It bursts where it stands and the detail arrives over
  // the page. A flip had to hide the thing you were looking at in order to
  // show you the rest of it; this keeps the grid where it was, and gives the
  // detail the room that the back of a 150px card never had.
  const overlay = target.querySelector("#dimover");
  const sheet = overlay.querySelector(".dim-sheet");
  const byKey = new Map(dims.map((dim) => [dim.key, dim]));
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let opener = null;
  let pending = null;

  function close() {
    if (pending) { clearTimeout(pending); pending = null; }
    overlay.hidden = true;
    if (opener) {
      opener.classList.remove("burst");
      opener.focus();          // back to the card you came from, not the top
      opener = null;
    }
  }

  function open(card) {
    const dim = byKey.get(card.dataset.key);
    if (!dim) return;
    if (pending) clearTimeout(pending);
    if (opener && opener !== card) opener.classList.remove("burst");
    opener = card;
    card.classList.remove("burst");
    void card.offsetWidth;     // forces a reflow, so a second click replays it
    card.classList.add("burst");
    // The sheet arrives while the burst is still expanding. Letting the
    // burst finish first reads as two events; overlapping them reads as one
    // movement that started on the card.
    pending = setTimeout(() => {
      sheet.innerHTML = dimensionSheet(dim);
      overlay.hidden = false;
      sheet.focus();
      pending = null;
    }, reduce ? 0 : 150);
  }

  // Click, Enter and Space all work, since each card is a button.
  target.querySelectorAll(".flip").forEach((card) => {
    card.addEventListener("click", () => open(card));
  });
  overlay.addEventListener("click", (event) => {
    // The backdrop closes; the sheet does not, or every click inside it would.
    if (event.target === overlay || event.target.closest(".dim-close")) close();
  });
  const onKey = (event) => { if (event.key === "Escape" && !overlay.hidden) close(); };
  document.addEventListener("keydown", onKey);

  wireBuilder(target.querySelector("#builder"), catalogue);
  const closeChat = wireAssistant(target.querySelector(".chat"));

  return () => {
    document.removeEventListener("keydown", onKey);
    if (pending) clearTimeout(pending);
    closeChat();
  };
}
