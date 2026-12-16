(function () {
  const main = document.getElementById("main");
  const SECTIONS = window.SECTIONS;
  const DAYS = window.DAYS;
  const sectionById = Object.fromEntries(SECTIONS.map((s) => [s.id, s]));
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const pad = (n) => String(n).padStart(2, "0");
  const isWritten = (d) => d.status === "written" || d.status === "video";

  const state = { audience: "business", filter: "all" };
  try {
    const saved = localStorage.getItem("fs30-audience");
    if (saved === "business" || saved === "developer") state.audience = saved;
  } catch {}

  const clock = (seconds) => `${Math.floor(seconds / 60)}:${pad(seconds % 60)}`;

  function setAudience(audience) {
    state.audience = audience;
    try { localStorage.setItem("fs30-audience", audience); } catch {}
    document.querySelectorAll("[data-audience]").forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.audience === audience)));
  }

  function status(d) {
    const notes = [];
    if (d.preview) notes.push("Preview");
    if (d.gated) notes.push("Limited Access");
    const main = d.status === "video"
      ? `Video <span class="num">${d.seconds ? clock(d.seconds) : ""}</span>`
      : d.status === "written" ? "Ready to read" : "Planned";
    return main + (notes.length ? `<small>${notes.join(", ")}</small>` : "");
  }

  function row(d) {
    const ready = isWritten(d);
    const title = ready
      ? `<a href="#/day/${d.slug}">${esc(d.title)}</a>`
      : `<b>${esc(d.title)}</b>`;
    return `<tr class="${ready ? "ready" : "planned"}" id="day-${d.n}">
      <td class="c-day num">${pad(d.n)}</td>
      <td class="c-title">${title}<p>${esc(d.outcome)}</p></td>
      <td class="c-lane">${esc(state.audience === "business" ? d.business : d.build)}</td>
      <td class="c-level">${esc(d.level || "")}</td>
      <td class="c-status">${status(d)}</td>
    </tr>`;
  }

  function renderGallery() {
    document.title = "Foundry Speech in 30 Days";
    const videos = DAYS.filter((d) => d.status === "video");
    const latest = videos[videos.length - 1];
    const first = DAYS.find(isWritten);

    const chips = [{ id: "all", name: "All 30 days" }, ...SECTIONS].map((s) =>
      `<button type="button" class="chip" data-filter="${s.id}" aria-pressed="${state.filter === s.id}">${esc(s.name)}</button>`).join("");

    const groups = SECTIONS.filter((s) => state.filter === "all" || state.filter === s.id).map((s) => {
      const days = DAYS.filter((d) => d.section === s.id);
      const range = days.length > 1 ? `Days ${days[0].n} to ${days[days.length - 1].n}` : `Day ${days[0].n}`;
      return `<tbody id="section-${s.id}">
        <tr class="group"><th colspan="5" scope="rowgroup"><h3>${esc(s.name)}</h3><span class="blurb">${esc(s.blurb)}</span><span class="range num">${range}</span></th></tr>
        ${days.map(row).join("")}
      </tbody>`;
    }).join("");

    const sheet = latest ? `
        <div class="sheet">
          <div class="sheet-head"><p class="sheet-title">Day ${latest.n}: ${esc(latest.title.split(":")[0])}</p><span class="num">${latest.seconds ? clock(latest.seconds) : ""}</span></div>
          <video controls preload="metadata" poster="../days/${latest.slug}/media/poster.jpg" src="../days/${latest.slug}/media/demo.mp4" aria-label="Video demo for day ${latest.n}"></video>
          <p class="sheet-note">The narration, voices and avatar in this demo are AI-generated.</p>
        </div>` : "";

    main.innerHTML = `
      <section class="hero"><div class="wrap hero-grid">
        <div>
          <h1>Thirty days of Foundry Speech demos.</h1>
          <p class="lead">A video demo, a business page and runnable code each day.</p>
          <div class="actions">
            ${first ? `<a class="btn btn--primary" href="#/day/${first.slug}">Watch day ${first.n}</a>` : ""}
            <a class="btn" href="#programme" data-scroll="programme">See all 30 days</a>
          </div>
        </div>${sheet}
      </div></section>
      <section class="programme wrap" id="programme">
        <div class="programme-head">
          <h2>The programme</h2>
          <p><span class="num">${videos.length}</span> of <span class="num">${DAYS.length}</span> days are recorded. A day with a link is ready to watch, read and run. The rest are planned.</p>
        </div>
        <div class="filters" role="group" aria-label="Filter by section">${chips}</div>
        <div class="sheet">
          <table class="days">
            <thead><tr><th scope="col">Day</th><th scope="col">Lesson</th><th scope="col">${state.audience === "business" ? "Why it matters" : "What you build"}</th><th scope="col" class="c-level">Level</th><th scope="col">Status</th></tr></thead>
            ${groups || '<tbody><tr><td colspan="5" class="empty">No days in this section.</td></tr></tbody>'}
          </table>
        </div>
      </section>`;
  }

  function splitLanes(markdown) {
    const b = markdown.indexOf("\n## Business lane");
    const d = markdown.indexOf("\n## Developer lane");
    if (b < 0 || d < 0) return null;
    const trim = (s) => s.replace(/\n---\s*$/g, "").replace(/\s+$/, "");
    return { head: trim(markdown.slice(0, b)), business: trim(markdown.slice(b, d)), developer: trim(markdown.slice(d)) };
  }

  async function renderDay(slug) {
    const day = DAYS.find((d) => d.slug === slug);
    if (!day) { location.hash = "#/"; return; }
    const section = sectionById[day.section];
    const baseDir = `../days/${slug}/`;
    document.title = `Day ${day.n}: ${day.title} — Foundry Speech in 30 Days`;

    const video = day.status === "video"
      ? `<video controls preload="metadata" poster="${baseDir}media/poster.jpg" src="${baseDir}media/demo.mp4"></video>`
      : `<p>The video demo for this day has not been recorded yet. The playbook page and code below are ready.</p>`;

    main.innerHTML = `
      <div class="wrap day">
        <p class="crumb"><a class="back" href="#/">All 30 days</a><span>${esc(section.name)}</span></p>
        <header class="day-head">
          <span class="daynum num" aria-hidden="true">${pad(day.n)}</span>
          <div><h1>${esc(day.title)}</h1><p class="lead">${esc(day.outcome)}</p></div>
        </header>
        <div class="day-cols">
          <div class="sheet videoslot">${video}</div>
          <div class="prose facts" id="facts"></div>
          <div>
            <div class="tabs"><div class="switch" role="tablist" aria-label="Choose a lane">
              <button type="button" role="tab" id="tab-business" aria-controls="lane" data-lane="business">Business lane</button>
              <button type="button" role="tab" id="tab-developer" aria-controls="lane" data-lane="developer">Developer lane</button>
            </div></div>
            <div class="prose" id="lane" role="tabpanel" tabindex="0"><p>Loading…</p></div>
          </div>
        </div>
      </div>`;
    window.scrollTo(0, 0);

    let lanes = null;
    try {
      const response = await fetch(`${baseDir}README.md`);
      if (!response.ok) throw new Error(String(response.status));
      lanes = splitLanes(await response.text());
    } catch {}
    const lane = document.getElementById("lane");
    if (!lane) return; // navigated away while loading
    if (!lanes) {
      lane.innerHTML = '<div class="notice">This day page could not be loaded. Start the gallery from the repo root with <code>python3 serve.py</code>, then open <code>/site/</code>.</div>';
      return;
    }

    // Keep only the facts table from the head; title and outcome are already shown above.
    const factsTable = /\n(\|[^\n]*\n\|[-\s|:]+\n(?:\|[^\n]*\n?)+)/.exec(lanes.head + "\n");
    document.getElementById("facts").innerHTML = factsTable ? window.renderMarkdown(factsTable[1], baseDir) : "";

    const show = (which) => {
      lane.innerHTML = window.renderMarkdown(lanes[which], baseDir);
      lane.setAttribute("aria-labelledby", `tab-${which}`);
      document.querySelectorAll(".tabs [data-lane]").forEach((t) =>
        t.setAttribute("aria-selected", String(t.dataset.lane === which)));
    };
    main.dataset.showLane = "1";
    main._showLane = show;
    show(state.audience);
  }

  function route() {
    const match = /^#\/day\/([a-z0-9-]+)$/.exec(location.hash);
    main._showLane = null;
    if (match) renderDay(match[1]);
    else renderGallery();
  }

  document.addEventListener("click", (event) => {
    const audience = event.target.closest("[data-audience]");
    if (audience) {
      setAudience(audience.dataset.audience);
      if (main._showLane) main._showLane(state.audience);
      else renderGallery();
      return;
    }
    const filter = event.target.closest("[data-filter]");
    if (filter) {
      state.filter = filter.dataset.filter;
      renderGallery();
      document.querySelector(`[data-filter="${state.filter}"]`)?.focus();
      return;
    }
    const lane = event.target.closest("[data-lane]");
    if (lane && main._showLane) {
      setAudience(lane.dataset.lane);
      main._showLane(lane.dataset.lane);
      return;
    }
    const scroll = event.target.closest("[data-scroll]");
    if (scroll) {
      event.preventDefault();
      const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      document.getElementById(scroll.dataset.scroll)?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
      return;
    }
  });

  window.addEventListener("hashchange", route);
  setAudience(state.audience);
  route();
})();
