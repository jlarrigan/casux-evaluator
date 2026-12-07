// Paper that answers the pointer.
//
// A card tilts a few degrees toward the cursor and lifts off the page. The
// angles are written as CSS custom properties and the transform itself lives in
// paper.css, so the whole effect switches off with prefers-reduced-motion and
// never fights a transform the stylesheet already owns.

const MAX = 7;              // degrees; past about 8 it stops reading as paper

// Only cards you look at. The deck has its own swipe, and the builder holds
// form fields — tilting either of those fights what they already do.
const SELECTOR = ".b, .measure, .prog-card";

let bound = false;

function enable(node) {
  if (node.dataset.tilt) return;
  node.dataset.tilt = "1";
  node.classList.add("tilt");

  const move = (event) => {
    const box = node.getBoundingClientRect();
    // -0.5 … 0.5 from the middle of the card, in each direction.
    const x = (event.clientX - box.left) / box.width - 0.5;
    const y = (event.clientY - box.top) / box.height - 0.5;
    node.style.setProperty("--ry", `${(x * MAX * 2).toFixed(2)}deg`);
    node.style.setProperty("--rx", `${(-y * MAX * 2).toFixed(2)}deg`);
  };
  const rest = () => {
    node.style.setProperty("--ry", "0deg");
    node.style.setProperty("--rx", "0deg");
  };

  node.addEventListener("pointermove", move);
  node.addEventListener("pointerleave", rest);
  node.addEventListener("pointercancel", rest);
}

/** Give every card on the page the tilt, including ones drawn since last time. */
export function applyTilt(root = document) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (matchMedia("(pointer: coarse)").matches) return;   // no cursor to follow
  root.querySelectorAll(SELECTOR).forEach(enable);
}

/** Keep applying it as views come and go. */
export function watchTilt(target) {
  applyTilt(target);
  if (bound) return;
  bound = true;
  const observer = new MutationObserver(() => applyTilt(target));
  observer.observe(target, { childList: true, subtree: true });
}
