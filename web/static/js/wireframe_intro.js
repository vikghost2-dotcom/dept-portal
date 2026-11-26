(function () {
  "use strict";

  var STYLE_ID = "wfc-cinematic-style";
  var running = false;

  function injectStyles() {
    if (document.getElementById(STYLE_ID)) return;
    var style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = [
      "#wf-intro{position:fixed;inset:0;z-index:9999;background:#07070a;color:#e2e8f0;overflow:hidden;direction:ltr;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;user-select:none;}",
      "#wf-intro.wf-out{opacity:0;filter:blur(6px);transform:scale(1.03);pointer-events:none;transition:opacity .65s cubic-bezier(.16,1,.3,1),filter .65s ease,transform .65s cubic-bezier(.16,1,.3,1);}",
      ".wfc-bg{position:absolute;inset:0;background:radial-gradient(circle at 12% 10%,rgba(239,68,68,.24),transparent 42%),radial-gradient(circle at 88% 88%,rgba(59,130,246,.28),transparent 46%);}",
      ".wfc-grid{position:absolute;inset:0;background-image:radial-gradient(rgba(148,163,184,.25) 1px,transparent 1px);background-size:22px 22px;opacity:.65;animation:wfcGrid 4s linear infinite;}",
      "@keyframes wfcGrid{to{background-position:22px 22px;}}",
      ".wfc-ruler-x{position:absolute;top:0;left:22px;right:0;height:22px;background:rgba(15,23,42,.85);border-bottom:1px solid rgba(148,163,184,.18);display:flex;align-items:flex-end;overflow:hidden;z-index:5;font-size:9px;color:rgba(148,163,184,.6);}",
      ".wfc-ruler-y{position:absolute;top:22px;left:0;bottom:0;width:22px;background:rgba(15,23,42,.85);border-right:1px solid rgba(148,163,184,.18);display:flex;flex-direction:column;overflow:hidden;z-index:5;font-size:8px;color:rgba(148,163,184,.6);}",
      ".wfc-tick-x{flex:0 0 100px;height:100%;border-left:1px solid rgba(148,163,184,.25);padding:2px 0 0 4px;box-sizing:border-box;background:repeating-linear-gradient(to right,transparent 0 19px,rgba(148,163,184,.18) 19px 20px);background-size:100% 6px;background-position:bottom;background-repeat:no-repeat;}",
      ".wfc-tick-y{flex:0 0 100px;width:100%;border-top:1px solid rgba(148,163,184,.25);padding:3px 0 0 2px;box-sizing:border-box;writing-mode:vertical-rl;transform:rotate(180deg);}",
      ".wfc-wm{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:none;z-index:1;text-align:center;}",
      ".wfc-wm-big{font-family:'Cairo',system-ui,sans-serif;font-weight:900;font-size:clamp(42px,8vw,112px);color:rgba(239,68,68,.07);text-shadow:0 0 60px rgba(239,68,68,.16);line-height:1.1;transform:scale(.96);animation:wfcWm 2.8s cubic-bezier(.16,1,.3,1) forwards;}",
      ".wfc-wm-sub{font-size:11px;letter-spacing:.35em;color:rgba(148,163,184,.32);margin-top:8px;text-transform:uppercase;}",
      "@keyframes wfcWm{to{transform:scale(1.03);}}",
      ".wfc-stage{position:absolute;top:50%;left:50%;transform:translate(-50%,-48%);width:min(1080px,88vw);height:min(600px,78vh);z-index:10;}",
      ".wfc-box{position:absolute;border:1.5px solid #3b82f6;background:rgba(59,130,246,.07);box-shadow:inset 0 0 24px rgba(59,130,246,.08);box-sizing:border-box;opacity:0;transition:box-shadow .25s ease,border-color .25s ease,background .25s ease;}",
      ".wfc-box.flash{border-color:#e0f2fe;background:rgba(96,165,250,.22);box-shadow:0 0 32px rgba(59,130,246,.75),inset 0 0 20px rgba(255,255,255,.25);}",
      ".wfc-tag{position:absolute;top:-20px;left:-1px;font-size:10px;color:#93c5fd;white-space:nowrap;display:flex;align-items:center;gap:6px;opacity:0;transition:opacity .2s ease;}",
      ".wfc-box.active .wfc-tag{opacity:1;}",
      ".wfc-dim{position:absolute;bottom:-22px;left:50%;transform:translateX(-50%);background:#2563eb;color:#fff;font-size:10px;font-weight:700;padding:1px 7px;border-radius:4px;white-space:nowrap;box-shadow:0 2px 10px rgba(37,99,235,.5);opacity:0;transition:opacity .2s ease;}",
      ".wfc-box.active .wfc-dim{opacity:1;}",
      ".wfc-h{position:absolute;width:7px;height:7px;background:#fff;border:1.5px solid #3b82f6;box-sizing:border-box;}",
      ".wfc-h.tl{top:-4px;left:-4px;}.wfc-h.tr{top:-4px;right:-4px;}.wfc-h.bl{bottom:-4px;left:-4px;}.wfc-h.br{bottom:-4px;right:-4px;}",
      ".wfc-inner{width:100%;height:100%;padding:12px 16px;box-sizing:border-box;overflow:hidden;opacity:0;transition:opacity .35s ease;display:flex;flex-direction:column;justify-content:center;}",
      ".wfc-box.ready .wfc-inner{opacity:1;}",
      ".wfc-nav-row{display:flex;align-items:center;justify-content:space-between;width:100%;}",
      ".wfc-dept-title{font-family:'Cairo',system-ui,sans-serif;font-weight:700;color:#fff;font-size:14px;}",
      ".wfc-pill{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;border:1px solid rgba(96,165,250,.4);background:rgba(59,130,246,.12);font-size:11px;color:#bfdbfe;}",
      ".wfc-dot{width:7px;height:7px;border-radius:50%;background:#4ade80;box-shadow:0 0 8px #4ade80;}",
      ".wfc-stat-k{font-size:10px;color:#93c5fd;text-transform:uppercase;letter-spacing:.08em;}",
      ".wfc-stat-v{font-size:clamp(14px,1.7vw,20px);font-weight:700;color:#fff;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}",
      ".wfc-stat-s{font-size:10px;color:#64748b;margin-top:4px;}",
      ".wfc-main-split{display:flex;gap:18px;width:100%;height:100%;align-items:stretch;}",
      ".wfc-svg-wrap{flex:1.15;min-width:0;display:flex;align-items:center;justify-content:center;border:1px dashed rgba(96,165,250,.28);border-radius:8px;padding:10px;background:rgba(15,23,42,.35);}",
      ".wfc-svg{width:100%;height:100%;max-height:240px;}",
      ".wfc-svg .draw{fill:none;stroke:#60a5fa;stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:420;stroke-dashoffset:420;transition:stroke-dashoffset 1s cubic-bezier(.16,1,.3,1);filter:drop-shadow(0 0 4px rgba(96,165,250,.6));}",
      ".wfc-svg.go .draw{stroke-dashoffset:0;}",
      ".wfc-term{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:8px;padding:10px 14px;border-radius:8px;background:rgba(2,6,23,.65);border:1px solid rgba(59,130,246,.28);font-size:11.5px;line-height:1.5;}",
      ".wfc-line{opacity:0;transform:translateX(-8px);transition:opacity .25s ease,transform .25s ease;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}",
      ".wfc-line.show{opacity:1;transform:none;}",
      ".wfc-ok{color:#4ade80;font-weight:700;}.wfc-rdy{color:#38bdf8;font-weight:700;}.wfc-cmd{color:#94a3b8;}",
      ".wfc-prog{height:4px;background:rgba(255,255,255,.1);border-radius:999px;overflow:hidden;margin-top:6px;}",
      ".wfc-prog-b{height:100%;width:0;background:linear-gradient(90deg,#ef4444,#3b82f6,#93c5fd);transition:width 1.15s cubic-bezier(.16,1,.3,1);}",
      ".wfc-cursor{position:absolute;top:0;left:0;z-index:30;pointer-events:none;will-change:transform;filter:drop-shadow(0 4px 10px rgba(0,0,0,.6));}",
      ".wfc-cbadge{position:absolute;top:16px;left:12px;padding:2px 8px;border-radius:4px;font-size:10px;font-weight:700;color:#fff;white-space:nowrap;box-shadow:0 2px 8px rgba(0,0,0,.45);}",
      ".wfc-ripple{position:absolute;width:28px;height:28px;margin:-14px 0 0 -14px;border-radius:50%;border:2px solid #60a5fa;pointer-events:none;z-index:28;animation:wfcRip .45s ease-out forwards;}",
      "@keyframes wfcRip{from{transform:scale(.2);opacity:1;}to{transform:scale(1.9);opacity:0;}}",
      ".wfc-guide{position:absolute;background:#f43f5e;z-index:22;opacity:0;pointer-events:none;box-shadow:0 0 8px rgba(244,63,94,.7);transition:opacity .18s ease;}",
      ".wfc-guide.show{opacity:.9;}",
      ".wfc-gbadge{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);background:#f43f5e;color:#fff;font-size:9px;font-weight:700;padding:1px 5px;border-radius:3px;white-space:nowrap;}",
      ".wfc-scan{position:absolute;left:0;right:0;top:-160px;height:150px;z-index:40;pointer-events:none;background:linear-gradient(to bottom,transparent,rgba(59,130,246,.22) 60%,rgba(191,219,254,.65) 96%,#fff 100%);box-shadow:0 8px 32px 4px rgba(147,197,253,.75);}",
      ".wfc-scan.go{animation:wfcScan .6s cubic-bezier(.4,0,.2,1) forwards;}",
      "@keyframes wfcScan{from{top:-160px;}to{top:105vh;}}",
      ".wfc-skip{position:fixed;top:32px;right:24px;z-index:50;background:rgba(15,23,42,.75);border:1px solid rgba(148,163,184,.3);color:#cbd5e1;font-family:'Cairo',system-ui,sans-serif;font-size:12px;padding:6px 14px;border-radius:8px;cursor:pointer;backdrop-filter:blur(8px);transition:all .2s ease;}",
      ".wfc-skip:hover{background:rgba(59,130,246,.25);border-color:#60a5fa;color:#fff;}",
      "@media (max-width:720px){.wfc-main-split{flex-direction:column;}.wfc-svg-wrap{display:none;}}"
    ].join("");
    document.head.appendChild(style);
  }

  function easeOutCubic(t) {
    return 1 - Math.pow(1 - t, 3);
  }

  function makeCursor(label, color) {
    var el = document.createElement("div");
    el.className = "wfc-cursor";
    el.innerHTML =
      '<svg width="20" height="22" viewBox="0 0 20 22" fill="none">' +
      '<path d="M2 2L17 9.5L10.5 11.8L8.2 18.5L2 2Z" fill="' + color + '" stroke="#ffffff" stroke-width="1.4" stroke-linejoin="round"/>' +
      "</svg>" +
      '<span class="wfc-cbadge" style="background:' + color + ';">' + label + "</span>";
    return el;
  }

  function makeBox(tagText, innerHtml) {
    var box = document.createElement("div");
    box.className = "wfc-box";
    box.innerHTML =
      '<div class="wfc-tag"><span>&#9635;</span><span>' + tagText + "</span></div>" +
      '<div class="wfc-h tl"></div><div class="wfc-h tr"></div><div class="wfc-h bl"></div><div class="wfc-h br"></div>' +
      '<div class="wfc-inner">' + innerHtml + "</div>" +
      '<div class="wfc-dim">0 &times; 0 px</div>';
    return box;
  }

  function spawnRipple(stage, x, y, color) {
    var r = document.createElement("div");
    r.className = "wfc-ripple";
    r.style.left = x + "px";
    r.style.top = y + "px";
    r.style.borderColor = color || "#60a5fa";
    stage.appendChild(r);
    setTimeout(function () { if (r.parentNode) r.remove(); }, 500);
  }

  function getConfig() {
    var cfg = document.getElementById("wf-config");
    if (!cfg) return null;
    return {
      auto: cfg.getAttribute("data-auto") === "1",
      cls: cfg.getAttribute("data-class") || "HostAdmin(BaseUser)",
      code: cfg.getAttribute("data-code") || "HST-1000",
      mod: cfg.getAttribute("data-module") || "AccountManager",
      table: cfg.getAttribute("data-table") || "AuditLog",
      dept: cfg.getAttribute("data-dept") || "نظام إدارة القسم"
    };
  }

  function playWireframeIntro() {
    if (running) return;
    var cfg = getConfig();
    if (!cfg) return;

    injectStyles();
    running = true;

    var timers = [];
    var rafs = [];
    function later(fn, ms) {
      var id = setTimeout(fn, ms);
      timers.push(id);
      return id;
    }

    var overlay = document.getElementById("wf-intro");
    if (!overlay) {
      overlay = document.createElement("div");
      overlay.id = "wf-intro";
      overlay.setAttribute("aria-hidden", "true");
      document.body.appendChild(overlay);
    }
    overlay.className = "";
    overlay.innerHTML = "";
    document.documentElement.classList.add("wf-playing");

    var bg = document.createElement("div");
    bg.className = "wfc-bg";
    var grid = document.createElement("div");
    grid.className = "wfc-grid";

    var rx = document.createElement("div");
    rx.className = "wfc-ruler-x";
    for (var i = 0; i < 20; i++) {
      var tx = document.createElement("div");
      tx.className = "wfc-tick-x";
      tx.textContent = String(i * 100);
      rx.appendChild(tx);
    }

    var ry = document.createElement("div");
    ry.className = "wfc-ruler-y";
    for (var j = 0; j < 12; j++) {
      var ty = document.createElement("div");
      ty.className = "wfc-tick-y";
      ty.textContent = String(j * 100);
      ry.appendChild(ty);
    }

    var wm = document.createElement("div");
    wm.className = "wfc-wm";
    wm.innerHTML =
      '<div class="wfc-wm-big">' + cfg.dept + "</div>" +
      '<div class="wfc-wm-sub">PYTHON OOP ARCHITECTURE &bull; LIVE BUILD</div>';

    var stage = document.createElement("div");
    stage.className = "wfc-stage";

    var scan = document.createElement("div");
    scan.className = "wfc-scan";

    var skipBtn = document.createElement("button");
    skipBtn.type = "button";
    skipBtn.className = "wfc-skip";
    skipBtn.textContent = "تخطي (Esc)";

    overlay.appendChild(bg);
    overlay.appendChild(grid);
    overlay.appendChild(rx);
    overlay.appendChild(ry);
    overlay.appendChild(wm);
    overlay.appendChild(stage);
    overlay.appendChild(scan);
    overlay.appendChild(skipBtn);

    var W = stage.clientWidth || 960;
    var H = stage.clientHeight || 520;
    var gap = 18;
    var navH = Math.max(54, Math.round(H * 0.11));
    var statY = navH + 22;
    var statH = Math.max(96, Math.round(H * 0.21));
    var cardW = Math.floor((W - gap * 2) / 3);
    var mainY = statY + statH + 22;
    var mainH = Math.max(180, H - mainY);

    var rects = {
      nav: { x: 0, y: 0, w: W, h: navH },
      s1: { x: 0, y: statY, w: cardW, h: statH },
      s2: { x: cardW + gap, y: statY, w: cardW, h: statH },
      s3: { x: (cardW + gap) * 2, y: statY, w: W - (cardW + gap) * 2, h: statH },
      main: { x: 0, y: mainY, w: W, h: mainH }
    };

    var navBox = makeBox(
      "Frame: TopNavbar &bull; RTL",
      '<div class="wfc-nav-row">' +
        '<div style="display:flex;align-items:center;gap:10px;"><span class="wfc-dot"></span><span class="wfc-dept-title">' + cfg.dept + "</span></div>" +
        '<div style="display:flex;gap:8px;"><span class="wfc-pill">' + cfg.code + '</span><span class="wfc-pill" style="border-color:rgba(244,63,94,.45);color:#fda4af;">RBAC ACTIVE</span></div>' +
      "</div>"
    );

    var s1Box = makeBox(
      "Class: " + cfg.cls,
      '<div class="wfc-stat-k">OOP Instance</div><div class="wfc-stat-v">' + cfg.cls + '</div><div class="wfc-stat-s">Polymorphic Permissions</div>'
    );

    var s2Box = makeBox(
      "Identity: " + cfg.code,
      '<div class="wfc-stat-k">Verified Account ID</div><div class="wfc-stat-v" style="color:#4ade80;">' + cfg.code + '</div><div class="wfc-stat-s">Immutable Prefix &bull; Protected</div>'
    );

    var s3Box = makeBox(
      "Module: " + cfg.mod,
      '<div class="wfc-stat-k">Active Service</div><div class="wfc-stat-v" style="color:#60a5fa;">' + cfg.mod + '</div><div class="wfc-stat-s">CSRF &amp; Audit Connected</div>'
    );

    var mainBox = makeBox(
      "Table: " + cfg.table + " &bull; Live View",
      '<div class="wfc-main-split">' +
        '<div class="wfc-svg-wrap">' +
          '<svg class="wfc-svg" viewBox="0 0 360 170">' +
            '<rect class="draw" x="8" y="8" width="344" height="28" rx="5"/>' +
            '<line class="draw" x1="22" y1="22" x2="120" y2="22"/>' +
            '<line class="draw" x1="290" y1="22" x2="338" y2="22"/>' +
            '<rect class="draw" x="8" y="48" width="344" height="114" rx="6"/>' +
            '<line class="draw" x1="22" y1="74" x2="338" y2="74"/>' +
            '<line class="draw" x1="22" y1="102" x2="338" y2="102"/>' +
            '<line class="draw" x1="22" y1="130" x2="338" y2="130"/>' +
            '<path class="draw" d="M24 150 L95 118 L155 134 L235 88 L334 62" style="stroke:#f43f5e;stroke-width:2;"/>' +
          "</svg>" +
        "</div>" +
        '<div class="wfc-term">' +
          '<div class="wfc-line" id="wfc-l1"><span class="wfc-cmd">&gt;</span> Instantiating <strong>' + cfg.cls + "</strong> [" + cfg.code + '] ... <span class="wfc-ok">OK</span></div>' +
          '<div class="wfc-line" id="wfc-l2"><span class="wfc-cmd">&gt;</span> Mounting <strong>' + cfg.mod + '</strong> &amp; CSRF Shield ... <span class="wfc-ok">OK</span></div>' +
          '<div class="wfc-line" id="wfc-l3"><span class="wfc-cmd">&gt;</span> Syncing <strong>' + cfg.table + '</strong> &amp; RTL Views ... <span class="wfc-rdy">READY</span></div>' +
          '<div class="wfc-prog"><div class="wfc-prog-b" id="wfc-pb"></div></div>' +
        "</div>" +
      "</div>"
    );

    var boxes = [navBox, s1Box, s2Box, s3Box, mainBox];
    boxes.forEach(function (b) { stage.appendChild(b); });

    var g1 = document.createElement("div");
    g1.className = "wfc-guide";
    g1.style.cssText = "left:0;right:0;top:" + (navH + 11) + "px;height:1px;";
    g1.innerHTML = '<span class="wfc-gbadge">22px</span>';

    var g2 = document.createElement("div");
    g2.className = "wfc-guide";
    g2.style.cssText = "top:" + statY + "px;bottom:" + (H - statY - statH) + "px;left:" + (cardW + gap / 2) + "px;width:1px;";
    g2.innerHTML = '<span class="wfc-gbadge">18px</span>';

    var g3 = document.createElement("div");
    g3.className = "wfc-guide";
    g3.style.cssText = "left:0;right:0;top:" + (statY + statH + 11) + "px;height:1px;";
    g3.innerHTML = '<span class="wfc-gbadge">22px</span>';

    stage.appendChild(g1);
    stage.appendChild(g2);
    stage.appendChild(g3);

    var cUI = makeCursor("UI Engine", "#f43f5e");
    var cUser = makeCursor(cfg.code, "#10b981");
    var cOOP = makeCursor("OOP Core", "#3b82f6");
    cUI.style.transform = "translate3d(" + (W * 0.65) + "px,-30px,0)";
    cUser.style.transform = "translate3d(-30px," + (H * 0.5) + "px,0)";
    cOOP.style.transform = "translate3d(" + (W * 0.85) + "px," + (H + 20) + "px,0)";
    stage.appendChild(cUI);
    stage.appendChild(cUser);
    stage.appendChild(cOOP);

    function moveCursor(cur, x, y, dur) {
      cur.style.transition = "transform " + dur + "ms cubic-bezier(.16,1,.3,1)";
      cur.style.transform = "translate3d(" + x + "px," + y + "px,0)";
    }

    function dragDraw(cur, color, box, rect, startDelay, drawDur, onDone) {
      var approachStart = Math.max(0, startDelay - 220);
      later(function () {
        moveCursor(cur, rect.x, rect.y, 210);
      }, approachStart);

      later(function () {
        cur.style.transition = "none";
        spawnRipple(stage, rect.x, rect.y, color);
        box.style.left = rect.x + "px";
        box.style.top = rect.y + "px";
        box.style.width = "0px";
        box.style.height = "0px";
        box.style.opacity = "1";
        box.classList.add("active");

        var dimEl = box.querySelector(".wfc-dim");
        var t0 = performance.now();

        function step(now) {
          if (!running) return;
          var p = Math.min(1, (now - t0) / drawDur);
          var e = easeOutCubic(p);
          var cw = Math.max(12, Math.round(rect.w * e));
          var ch = Math.max(12, Math.round(rect.h * e));
          box.style.width = cw + "px";
          box.style.height = ch + "px";
          cur.style.transform = "translate3d(" + (rect.x + cw) + "px," + (rect.y + ch) + "px,0)";
          if (dimEl) dimEl.textContent = cw + " × " + ch + " px";

          if (p < 1) {
            rafs.push(requestAnimationFrame(step));
          } else {
            box.classList.add("ready");
            if (onDone) onDone();
          }
        }
        rafs.push(requestAnimationFrame(step));
      }, startDelay);
    }

    dragDraw(cUI, "#f43f5e", navBox, rects.nav, 180, 560);
    dragDraw(cUser, "#10b981", s1Box, rects.s1, 340, 480);
    dragDraw(cOOP, "#3b82f6", mainBox, rects.main, 560, 740, function () {
      var svg = mainBox.querySelector(".wfc-svg");
      if (svg) svg.classList.add("go");
      later(function () {
        var l1 = document.getElementById("wfc-l1");
        var pb = document.getElementById("wfc-pb");
        if (l1) l1.classList.add("show");
        if (pb) pb.style.width = "100%";
      }, 60);
      later(function () {
        var l2 = document.getElementById("wfc-l2");
        if (l2) l2.classList.add("show");
      }, 320);
      later(function () {
        var l3 = document.getElementById("wfc-l3");
        if (l3) l3.classList.add("show");
      }, 620);
    });

    dragDraw(cUI, "#f43f5e", s3Box, rects.s3, 860, 440);
    dragDraw(cUser, "#10b981", s2Box, rects.s2, 920, 440);

    later(function () {
      g1.classList.add("show");
      g2.classList.add("show");
      g3.classList.add("show");
    }, 1360);
    later(function () {
      g1.classList.remove("show");
      g2.classList.remove("show");
      g3.classList.remove("show");
    }, 2050);

    later(function () {
      boxes.forEach(function (b) { b.classList.add("flash"); });
      scan.classList.add("go");
    }, 2350);

    later(function () {
      overlay.classList.add("wf-out");
      document.documentElement.classList.add("wf-settle");
      var targets = document.querySelectorAll("main > div, main section, main form, main table");
      var limit = Math.min(targets.length, 10);
      for (var k = 0; k < limit; k++) {
        (function (el, idx) {
          later(function () {
            el.classList.add("wireframe-morph");
            later(function () { el.classList.remove("wireframe-morph"); }, 500);
          }, idx * 35);
        })(targets[k], k);
      }
    }, 2620);

    function finish() {
      timers.forEach(clearTimeout);
      rafs.forEach(cancelAnimationFrame);
      document.removeEventListener("keydown", onKey);
      running = false;
      document.documentElement.classList.remove("wf-playing");
      document.documentElement.classList.remove("wf-settle");
      var morphed = document.querySelectorAll(".wireframe-morph");
      for (var m = 0; m < morphed.length; m++) {
        morphed[m].classList.remove("wireframe-morph");
      }
      if (overlay && overlay.parentNode) overlay.remove();
    }

    function onKey(e) {
      if (e.key === "Escape") finish();
    }
    document.addEventListener("keydown", onKey);
    skipBtn.addEventListener("click", finish);

    later(finish, 3550);
  }

  window.playWireframeIntro = playWireframeIntro;

  document.addEventListener("keydown", function (e) {
    if (e.altKey && (e.key === "w" || e.key === "W")) {
      e.preventDefault();
      playWireframeIntro();
    }
  });

  function boot() {
    var cfg = getConfig();
    if (cfg && cfg.auto) {
      playWireframeIntro();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();