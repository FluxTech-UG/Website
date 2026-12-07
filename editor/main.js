// The website editor's page. The site sits in a srcdoc frame, rendered by the engine through
// build.py (site.frame); in edit mode each text field is an <ed-field data-key> in it. The
// controls (Edit, Save, Cancel, the changes drawer) live in this outer page, over the frame,
// so feedback mode sees them; the typing happens in a textarea put in the field's own place.
(() => {
  const $ = (id) => document.getElementById(id);
  const frame = $("site");
  // The frame's own look for a field being edited: the textarea takes the box's typography.
  // It runs inside the site's document, whose :root holds fluxstyle's brand tokens.
  const FRAME_CSS = `
    ed-field.ed-editing { display: block; }
    .ed-input { display: block; width: 100%; box-sizing: border-box; margin: 0; padding: 2px 4px; border: 0;
      font: inherit; letter-spacing: inherit; line-height: inherit; text-transform: inherit; text-align: inherit;
      color: inherit; -webkit-text-fill-color: currentColor; background: rgba(255, 255, 255, 0.55);
      outline: 2px solid var(--c-teal); outline-offset: 3px; border-radius: 4px; resize: none; overflow: hidden;
      white-space: pre-wrap; caret-color: var(--c-ink); }
    .ed-input.ed-plain { color: var(--c-ink); background: rgba(255, 255, 255, 0.94); }
    .ed-host::before { visibility: hidden; }
    .ed-host .side { visibility: hidden; }`;

  let app = null;
  let brand = null;                // {css} from the engine (brand.tokens)
  let editMode = true;
  let fields = new Map();          // key -> {key, kind, where, value}
  let shownSha = null;
  let rendering = null;            // the showSite a refresh started, while it runs
  let hovered = null;              // the <ed-field> under the pointer
  let editing = null;              // {key, field, input, html, host}
  let saving = false;

  const say = (text) => { $("frame-state").textContent = text; };
  const doc = () => frame.contentDocument;
  const win = () => frame.contentWindow;

  // ---- showing the site

  async function checkFrame(engineFaults) {
    const d = doc();
    const faults = [...engineFaults];
    if (!d.documentElement.classList.contains("js")) faults.push("the site's scripts did not run");
    await d.fonts.ready;
    for (const face of ["600 16px Poppins", "400 16px 'Source Code Pro'"]) {
      if (!d.fonts.check(face)) faults.push("the font " + face.split(" ").slice(2).join(" ") + " is not loaded");
    }
    const broken = [...d.images].filter((i) => i.complete && i.naturalWidth === 0).length;
    if (broken) faults.push(broken + " images did not load");
    if (faults.length) app.status("The site does not show as on the web: " + faults.join("; ") + ".", true);
    return faults.length === 0;
  }

  async function showSite(keepScroll) {
    const y = keepScroll && win() ? win().scrollY : 0;
    endHover();
    say("loading the site");
    const r = await app.call("site.frame", { edit: editMode });
    const html = new TextDecoder().decode(await app.bytes(r.frame));
    await new Promise((done) => { frame.onload = done; frame.srcdoc = html; });
    shownSha = r.sha;
    wireFrame();
    const ok = await checkFrame(r.faults);
    if (y) win().scrollTo({ top: y, behavior: "instant" });
    const list = await app.call("fields.list", {});
    fields = new Map(list.fields.map((f) => [f.key, f]));
    say((editMode ? "Editing: hover a box of text and press Edit" : "Viewing the site") + (ok ? "" : " (shown with faults)"));
  }

  // A change made anywhere (this page, an agent, Revert) arrives as content.changed.
  // The save's reply and its event both land here; one render serves both.
  async function refresh(sha) {
    await showChanges();
    if (rendering) await rendering;
    if (editing || sha === shownSha) return;
    rendering = showSite(true).finally(() => { rendering = null; });
    await rendering;
  }

  function wireFrame() {
    const d = doc(), w = win();
    const style = d.createElement("style");
    style.textContent = FRAME_CSS;
    d.head.appendChild(style);
    // f (and Escape while on) reach feedback mode while the frame has focus. Its own key
    // hook (attachKeys) stands down in a document holding an open-looking aria-modal, and the
    // site's video lightbox carries aria-modal="true" while hidden, so the key is passed here.
    d.addEventListener("keydown", (e) => {
      const fb = app.feedback;
      if (!fb || editing || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return;
      if (e.key === "f" || (e.key === "Escape" && fb.on)) { e.preventDefault(); fb.toggle(e.key === "f" ? !fb.on : false); }
    }, true);
    // The site's anchor handler records the section with history.pushState, which a srcdoc
    // document refuses (SecurityError: its URL is about:srcdoc), after the scroll it asked
    // for. The frame keeps no address, so that one refusal is let go; any other error is thrown.
    const push = w.history.pushState;
    w.history.pushState = function (...a) {
      try { return push.apply(this, a); } catch (e) { if (e.name !== "SecurityError") throw e; }
    };
    // Edit mode wins over the site's own clicks (anchor scroll, the video lightbox): taken at
    // the frame window's capture phase, before any listener of the site's.
    for (const type of ["click", "auxclick", "submit"]) {
      w.addEventListener(type, (e) => {
        if (!editMode || (editing && editing.input.contains(e.target))) return;
        e.preventDefault();
        e.stopImmediatePropagation();
      }, true);
    }
    d.addEventListener("mousemove", (e) => {
      if (!editMode || editing) return;
      aim(e.target.closest ? e.target.closest("ed-field") : null);
    }, { passive: true });
    d.addEventListener("mouseleave", () => aim(null));
    w.addEventListener("scroll", place, { passive: true });
    w.addEventListener("resize", place);
    d.addEventListener("keydown", (e) => {
      if (!editing) return;
      if (e.key === "Escape") { e.preventDefault(); cancelEdit(); }
      else if ((e.metaKey || e.ctrlKey) && (e.key === "s" || e.key === "Enter")) { e.preventDefault(); saveEdit(); }
    }, true);
  }

  // ---- the hover box, the Edit button and the edit bar, in this page's coordinates

  function boxOf(el) {
    const r = doc().createRange();
    r.selectNodeContents(el);
    const b = r.getBoundingClientRect();
    return b.width || b.height ? b : el.parentElement.getBoundingClientRect();
  }

  function place() {
    const box = $("hover-box"), chip = $("field-edit"), bar = $("edit-bar");
    const W = frame.clientWidth, H = frame.clientHeight;
    if (editing) {
      box.hidden = true; chip.hidden = true;
      const b = editing.input.getBoundingClientRect();
      bar.hidden = false;
      const top = Math.min(Math.max(b.bottom + 10, 8), H - bar.offsetHeight - 8);
      bar.style.top = top + "px";
      bar.style.left = Math.min(Math.max(b.left, 8), W - bar.offsetWidth - 8) + "px";
      return;
    }
    bar.hidden = true;
    if (!hovered || !hovered.isConnected) { box.hidden = true; chip.hidden = true; return; }
    const b = boxOf(hovered);
    Object.assign(box.style, { left: b.left - 6 + "px", top: b.top - 6 + "px", width: b.width + 12 + "px", height: b.height + 12 + "px" });
    box.hidden = false;
    chip.hidden = false;
    chip.dataset.key = hovered.dataset.key;
    chip.style.left = Math.min(Math.max(b.right - chip.offsetWidth + 6, 4), W - chip.offsetWidth - 4) + "px";
    // its lower edge on the box's top border: no gap to cross from the text to the button
    chip.style.top = Math.min(Math.max(b.top - 4 - chip.offsetHeight, 4), H - chip.offsetHeight - 4) + "px";
  }

  // The hover holds steady: a box stays HOLD_MS after the pointer leaves it (time to reach its
  // Edit button across any gap), another box takes over only after the pointer rests on it
  // SWITCH_MS, and the button keeps its box while the pointer is on it. While a box shows, it
  // follows its text every frame (reveals and the hero's motion move the text under it).
  const HOLD_MS = 700, SWITCH_MS = 150;
  let aimTimer = 0, aimed = null, onChip = false, follow = 0;

  function aim(f) {
    if (f === aimed) return;
    aimed = f;
    clearTimeout(aimTimer);
    if (f === hovered) return;
    if (!f) { if (!onChip) aimTimer = setTimeout(() => setHovered(null), HOLD_MS); return; }
    aimTimer = setTimeout(() => setHovered(f), hovered ? SWITCH_MS : 0);
  }

  function setHovered(f) {
    hovered = f;
    place();
    cancelAnimationFrame(follow);
    if (f) {
      const tick = () => { if (hovered !== f || editing) return; place(); follow = requestAnimationFrame(tick); };
      follow = requestAnimationFrame(tick);
    }
  }

  function chipHover(on) {
    onChip = on;
    clearTimeout(aimTimer);
    if (on) aimed = hovered;
    else { aimed = null; aimTimer = setTimeout(() => setHovered(null), HOLD_MS); }
  }

  function endHover() { clearTimeout(aimTimer); aimed = null; onChip = false; setHovered(null); }

  // ---- editing a field in place

  function startEdit(key) {
    if (editing) return;
    const f = fields.get(key);
    const field = doc().querySelector(`ed-field[data-key="${CSS.escape(key)}"]`);
    if (!f || !field) { app.status(`The box ${key} is not on the page any more; show the site again (Cmd-R).`, true); return; }
    const d = doc();
    const input = d.createElement("textarea");
    input.className = "ed-input";
    input.value = f.value;
    input.spellcheck = true;
    input.setAttribute("aria-label", "Text of " + key);
    const host = field.closest("[data-text]");
    editing = { key, field, input, html: field.innerHTML, host };
    clearTimeout(aimTimer); aimed = null; onChip = false;   // the button hides now: no mouseleave will come
    field.replaceChildren(input);
    field.classList.add("ed-editing");
    if (host) host.classList.add("ed-host");
    const cs = getComputedStyle(input);
    if (/rgba\(.*,\s*0\)$|transparent/.test(cs.color) || /,\s*0\)$/.test(cs.webkitTextFillColor || "")) input.classList.add("ed-plain");
    const grow = () => { input.style.height = "auto"; input.style.height = input.scrollHeight + "px"; place(); };
    input.addEventListener("input", () => { $("edit-note").textContent = ""; grow(); });
    grow();
    input.focus();
    $("edit-note").textContent = "";
    say("Editing " + key + ": Save keeps it, Cancel or Escape puts it back");
  }

  function cancelEdit() {
    if (!editing) return;
    const { field, html, host } = editing;
    field.innerHTML = html;
    field.classList.remove("ed-editing");
    if (host) host.classList.remove("ed-host");
    editing = null;
    $("edit-note").textContent = "";
    endHover();
    say("Editing: hover a box of text and press Edit");
  }

  async function saveEdit() {
    if (!editing || saving) return;
    saving = true;
    const { key, input } = editing;
    try {
      const r = await app.call("field.save", { key, value: input.value });
      if (!r.changed) { cancelEdit(); app.status("No change to " + key + ": nothing was saved."); return; }
      editing = null;
      app.status("Saved " + key + " to content.yaml and rebuilt index.html.");
      await refresh(r.sha);
    } catch (e) {
      if (KitEngine.isQuiet(e)) return;
      $("edit-note").textContent = e.message;
      app.status(e.message, true);
      place();
    } finally {
      saving = false;
    }
  }

  // ---- the changes drawer: every key that differs from the published content.yaml

  async function showChanges() {
    const r = await app.call("changes.list", {});
    const n = r.items.length;
    $("changes-count").textContent = String(n);
    $("changes-count").classList.toggle("has", n > 0);
    $("changes-empty").hidden = n > 0;
    $("changes-list").replaceChildren(...r.items.map((it) => {
      const li = document.createElement("li");
      li.className = "change";
      li.dataset.key = it.key;
      const head = document.createElement("div");
      head.className = "change__head";
      const where = document.createElement("span");
      where.className = "change__where";
      where.textContent = it.where + " (" + it.key + ")";
      const show = button("Show", "change-show", () => showField(it.key));
      const revert = button("Revert", "change-revert", () => revertField(it.key));
      revert.disabled = it.published === null;
      if (revert.disabled) revert.title = "This text is new since the published site; Claude can remove it.";
      head.append(where, show, revert);
      li.append(head, textBlock("On the web", it.published, "change__text change__text--old"), textBlock("Now", it.current, "change__text"));
      return li;
    }));
  }

  function button(text, ctl, run) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "btn"; b.dataset.ctl = ctl; b.textContent = text;
    b.addEventListener("click", run);
    return b;
  }

  function textBlock(label, text, cls) {
    const p = document.createElement("p");
    p.className = cls;
    const l = document.createElement("span");
    l.className = "change__label";
    l.textContent = label;
    const t = document.createElement("span");
    t.className = "change__body";
    t.textContent = text === null ? "(none)" : text;
    p.append(l, t);
    return p;
  }

  function showField(key) {
    const el = doc().querySelector(`ed-field[data-key="${CSS.escape(key)}"]`) || doc().getElementById(key);
    if (!el) { app.status(key + " is not on the page.", true); return; }
    const top = boxOf(el).top + win().scrollY - frame.clientHeight / 3;
    win().scrollTo({ top: Math.max(0, top), behavior: "instant" });
  }

  async function revertField(key) {
    if (editing) { app.status("Finish or cancel the text you are editing first.", true); return; }
    try {
      const r = await app.call("field.revert", { key });
      app.status(r.changed ? "Put " + key + " back to the text on the web." : "No change to " + key + ".");
      await refresh(r.sha);
    } catch (e) {
      if (!KitEngine.isQuiet(e)) app.status(e.message, true);
    }
  }

  function toggleChanges(open) {
    const d = $("changes");
    d.hidden = open === undefined ? !d.hidden : !open;
    $("changes-open").setAttribute("aria-expanded", String(!d.hidden));
    if (!d.hidden) showChanges().catch((e) => app.status(e.message, true));
  }

  async function toggleMode() {
    if (editing) { app.status("Finish or cancel the text you are editing first.", true); return; }
    editMode = !editMode;
    $("mode").textContent = editMode ? "Editing text" : "Viewing";
    $("mode").setAttribute("aria-pressed", String(editMode));
    app.refreshMenu();
    await showSite(true);
  }

  // A loop drawn over the site in feedback mode names the fields (or ids) under it.
  function underLoop(pts) {
    const fr = frame.getBoundingClientRect(), found = new Set();
    for (const [x, y] of pts) {
      const el = doc().elementFromPoint(x - fr.left, y - fr.top);
      const named = el && (el.closest("ed-field") || el.closest("[id]"));
      if (named) found.add(named.dataset.key || named.id);
      if (found.size >= 8) break;
    }
    return { fields: [...found], scroll: Math.round(win().scrollY), mode: editMode ? "edit" : "view" };
  }

  // The Dock icon: a website editor in general, no site's brand (the app edits any site built
  // this way): a browser window on a deep blue tile, lines of text with one outlined as being
  // edited, and a pencil. Drawn whole at boot, so the icon John clicks is never a blank tile.
  function drawIcon(ctx, s) {
    const u = (v) => v * s / 100;
    const rr = (x, y, w, h, r) => { ctx.beginPath(); ctx.roundRect(u(x), u(y), u(w), u(h), u(r)); };
    const tile = ctx.createLinearGradient(0, 0, 0, s);
    tile.addColorStop(0, "#2b5fd9"); tile.addColorStop(1, "#173a8c");
    ctx.fillStyle = tile; rr(6, 6, 88, 88, 20); ctx.fill();
    ctx.fillStyle = "#ffffff"; rr(16, 20, 68, 58, 7); ctx.fill();              // the window
    ctx.fillStyle = "#e3e8f0"; rr(16, 20, 68, 12, 7); ctx.fill();
    ctx.fillRect(u(16), u(27), u(68), u(5));                                    // its title bar
    [["#ff5f57", 23], ["#febc2e", 29], ["#28c840", 35]].forEach(([c, x]) => {
      ctx.fillStyle = c; ctx.beginPath(); ctx.arc(u(x), u(26), u(2.2), 0, 2 * Math.PI); ctx.fill();
    });
    ctx.fillStyle = "#c3cbd8";                                                   // lines of text
    rr(23, 38, 46, 4.5, 2.25); ctx.fill();
    rr(23, 61, 38, 4.5, 2.25); ctx.fill();
    rr(23, 69, 28, 4.5, 2.25); ctx.fill();
    ctx.fillStyle = "#2b5fd9"; rr(23, 49.5, 42, 4.5, 2.25); ctx.fill();          // the line being edited
    ctx.strokeStyle = "#2b5fd9"; ctx.lineWidth = u(1.6); rr(19.5, 45.5, 52, 12.5, 3); ctx.stroke();
    ctx.save();                                                                  // the pencil
    ctx.translate(u(73), u(62)); ctx.rotate(Math.PI / 4);
    ctx.fillStyle = "#173a8c"; rr(-6.5, -25.5, 13, 37, 3); ctx.fill();          // its outline against the window
    ctx.fillStyle = "#ffb020"; ctx.fillRect(u(-4.5), u(-17), u(9), u(24));
    ctx.fillStyle = "#ff7a9a"; rr(-4.5, -23.5, 9, 6.5, 2); ctx.fill();          // eraser
    ctx.fillStyle = "#f3d9b1"; ctx.beginPath();                                  // sharpened wood
    ctx.moveTo(u(-4.5), u(7)); ctx.lineTo(u(4.5), u(7)); ctx.lineTo(0, u(15)); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#26303d"; ctx.beginPath();                                  // lead
    ctx.moveTo(u(-1.7), u(12)); ctx.lineTo(u(1.7), u(12)); ctx.lineTo(0, u(15)); ctx.closePath(); ctx.fill();
    ctx.restore();
  }

  // fluxstyle's brand tokens for this page's chrome (the site's frame carries its own).
  async function useBrand() {
    brand = await app.call("brand.tokens", {});
    const style = document.createElement("style");
    style.id = "brand-tokens";
    style.textContent = brand.css;
    document.head.prepend(style);
  }

  KitApp.boot({
    title: KIT_BUILD.name,
    window: { width: 1280, height: 860, minWidth: 720, minHeight: 520, backgroundColor: "var(--bg)", titleBarStyle: "hiddenInset" },
    drawIcon,
    commands: [
      { id: "site.reload", title: "Show the Site Again", key: "CmdOrCtrl+R", menu: "View", run: () => showSite(true) },
      { id: "edit.toggle", title: () => (editMode ? "Stop Editing Text" : "Edit Text"), key: "CmdOrCtrl+E", menu: "Site", run: () => toggleMode() },
      { id: "field.save", title: "Save Text", key: "CmdOrCtrl+S", menu: "Site", run: () => saveEdit() },
      { id: "field.cancel", title: "Cancel Editing", menu: "Site", run: () => cancelEdit() },
      { id: "changes.toggle", title: "Changes Not Yet on the Web", key: "CmdOrCtrl+Shift+L", menu: "Site", run: () => toggleChanges() },
    ],
    feedback: {
      dataAttrs: ["data-key"],
      surfaces: [{ el: frame, label: "site", toWhere: (pts) => underLoop(pts) }],
    },
    needsDesktop: true,
    start: async (desktop, a) => {
      app = a;
      a.useEngine(await KitEngine.connect({ desktop, engine: KIT_BUILD.engines.main }));
      await useBrand();
      a.on("content.changed", (d) => refresh(d.sha).catch((e) => app.status(e.message, true)));
      await showSite(false);
      await showChanges();
    },
  }).then((a) => {
    if (!a) return;
    app = a;
    $("mode").addEventListener("click", () => app.run("edit.toggle"));
    $("changes-open").addEventListener("click", () => app.run("changes.toggle"));
    $("changes-close").addEventListener("click", () => toggleChanges(false));
    $("field-edit").addEventListener("click", (e) => startEdit(e.currentTarget.dataset.key));
    $("field-edit").addEventListener("mouseenter", () => chipHover(true));
    $("field-edit").addEventListener("mouseleave", () => chipHover(false));
    $("field-save").addEventListener("click", () => app.run("field.save"));
    $("field-cancel").addEventListener("click", () => app.run("field.cancel"));
  }, (e) => { document.body.textContent = "The app could not boot: " + e.message; });
})();
