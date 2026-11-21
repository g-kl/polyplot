// Marks the section you are reading in the sidebar. No framework, no build step.
//
// The section you are in is the last heading you scrolled past, not the topmost
// visible one: a section longer than the viewport has no heading on screen at all.
function wireOutline() {
  const items = new Map(
    [...document.querySelectorAll('.navitem[data-slug]')]
      .map((li) => [li.dataset.slug, li]),
  );
  const heads = [...items.keys()]
    .map((slug) => document.getElementById(slug))
    .filter(Boolean);
  if (heads.length < 2) return;

  let queued = false;
  function mark() {
    queued = false;
    const line = window.innerHeight * 0.3;
    let active = heads[0];
    for (const h of heads) {
      if (h.getBoundingClientRect().top > line) break;
      active = h;
    }
    for (const [slug, li] of items) li.classList.toggle('here', slug === active.id);
  }

  addEventListener('scroll', () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(mark);
  }, { passive: true });
  addEventListener('resize', mark, { passive: true });
  mark();
}

window.addEventListener('DOMContentLoaded', wireOutline);
