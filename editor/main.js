// The website editor's page: the built site in a srcdoc frame, given by the engine's site.frame.
(() => {
  const $ = (id) => document.getElementById(id);
  const frame = $("site");
  let app = null;

  function say(text) { $("frame-state").textContent = text; }

  // What must hold once the frame has loaded, said plainly when it does not: the site's own
  // first script ran (it sets .js on <html>), both brand faces are loaded, every image drew.
  async function checkFrame(engineFaults) {
    const doc = frame.contentDocument;
    const faults = [...engineFaults];
    if (!doc.documentElement.classList.contains("js")) faults.push("the site's scripts did not run");
    await doc.fonts.ready;
    for (const face of ["600 16px Poppins", "400 16px 'Source Code Pro'"]) {
      if (!doc.fonts.check(face)) faults.push("the font " + face.split(" ").slice(2).join(" ") + " is not loaded");
    }
    const broken = [...doc.images].filter((i) => i.complete && i.naturalWidth === 0).length;
    if (broken) faults.push(broken + " images did not load");
    if (faults.length) { app.status("The site does not show as on the web: " + faults.join("; ") + ".", true); say("shown with faults"); }
    else say("showing the built site");
  }

  async function showSite() {
    say("loading the site");
    const r = await app.call("site.frame", {});
    const html = new TextDecoder().decode(await app.bytes(r.frame));
    await new Promise((done) => { frame.onload = done; frame.srcdoc = html; });
    await checkFrame(r.faults);
  }

  function drawIcon(ctx, s) {
    const g = ctx.createLinearGradient(0, 0, s, s);
    g.addColorStop(0, "#1f6fd1"); g.addColorStop(1, "#9ad13b");
    ctx.fillStyle = "#ffffff";
    ctx.beginPath(); ctx.roundRect(s * 0.06, s * 0.06, s * 0.88, s * 0.88, s * 0.2); ctx.fill();
    ctx.fillStyle = g;
    for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.roundRect(s * 0.2, s * (0.24 + i * 0.18), s * (i === 2 ? 0.4 : 0.6), s * 0.09, s * 0.045); ctx.fill(); }
    ctx.fillStyle = "#1a1d21";
    ctx.beginPath(); ctx.moveTo(s * 0.62, s * 0.78); ctx.lineTo(s * 0.8, s * 0.6); ctx.lineTo(s * 0.86, s * 0.66); ctx.lineTo(s * 0.68, s * 0.84); ctx.lineTo(s * 0.6, s * 0.86); ctx.closePath(); ctx.fill();
  }

  KitApp.boot({
    title: KIT_BUILD.name,
    window: { width: 1280, height: 860, minWidth: 720, minHeight: 520, backgroundColor: "var(--bg)", titleBarStyle: "hiddenInset" },
    drawIcon,
    commands: [
      { id: "site.reload", title: "Show the Site Again", key: "CmdOrCtrl+R", menu: "View", run: () => showSite() },
    ],
    needsDesktop: true,
    start: async (desktop, a) => {
      app = a;
      a.useEngine(await KitEngine.connect({ desktop, engine: KIT_BUILD.engines.main }));
      await showSite();
    },
  }).then((a) => { if (a) app = a; }, (e) => { document.body.textContent = "The app could not boot: " + e.message; });
})();
