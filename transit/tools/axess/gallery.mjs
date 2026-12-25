// This local orbit viewer has no feed or rider-map dependencies.
import { show } from "./studio.mjs";
import { axess } from "./model.mjs";
const picker = document.querySelector("select");
for (const { label, title } of window.examples)
  picker.add(new Option((label ? "#" + label + " · " : "") + title));

let current;
function select() {
  const { label, route, variant } = window.examples[picker.selectedIndex];
  current = axess(label, route, true, variant);
  show(current);
  window.view(-13, 5, -11);
}
picker.onchange = select;
select();
for (const button of document.querySelectorAll("button")) {
  button.onclick = () => window.view(...button.value.split(",").map(Number));
}
// Expose the current model only to the offline validation harness.
window.preview = () => current;
