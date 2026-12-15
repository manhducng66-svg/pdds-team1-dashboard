// Makes the control bar slimmer once you scroll past the title (Dash loads assets/*.js automatically).
// The bar gets the class "is-stuck"; assets/style.css then hides the small hint lines.
// The height the bar loses is added back as bottom margin, so the page below does not jump.
window.addEventListener("scroll", function () {
  const bar = document.querySelector(".toolbar");
  const summary = document.querySelector(".summary");   // the first block under the bar
  if (!bar || !summary) return;
  const stuck = window.scrollY > 240;
  if (stuck === bar.classList.contains("is-stuck")) return;   // nothing changed

  const topBefore = summary.getBoundingClientRect().top;
  bar.style.marginBottom = "";
  bar.classList.toggle("is-stuck", stuck);
  if (stuck) {
    const lost = topBefore - summary.getBoundingClientRect().top;   // how far the page moved up
    const gap = parseFloat(getComputedStyle(summary).marginTop);    // the normal space above it
    bar.style.marginBottom = (gap + lost) + "px";
  }
});
