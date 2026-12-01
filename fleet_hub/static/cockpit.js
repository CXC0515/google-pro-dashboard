const LOCAL_PAID_USD = __LOCAL_PAID_USD__;
const COPIED_LABEL = __COPIED_LABEL__;
const COPY_LABEL = __COPY_LABEL__;
const COPY_ERR_LABEL = __COPY_ERR_LABEL__;
const CSRF_TOKEN = __CSRF_TOKEN__;
const GITHUB_REPO_URL = __GITHUB_REPO_URL__;
const APP_VERSION = __APP_VERSION__;
const STAR_I18N = __STAR_I18N__;
const UPDATE_I18N = __UPDATE_I18N__;
const PAGE_LANG = __PAGE_LANG__;

const VALID_VIEWS = ['overview', 'roi', 'approval', 'system'];
function getActiveViewFromHash() {
  const h = (window.location.hash || '').replace('#', '');
  return VALID_VIEWS.includes(h) ? h : 'overview';
}
window.switchView = function (view) {
  const target = VALID_VIEWS.includes(view) ? view : 'overview';
  VALID_VIEWS.forEach((v) => {
    const panel = document.getElementById('view-' + v);
    const tab = document.getElementById('tab-' + v);
    const active = v === target;
    if (panel) panel.classList.toggle('is-active', active);
    if (tab) {
      tab.setAttribute('aria-selected', String(active));
      tab.setAttribute('aria-pressed', String(active));
    }
  });
  const targetHash = '#' + target;
  if (window.location.hash !== targetHash) {
    history.replaceState(null, '', window.location.pathname + window.location.search + targetHash);
  }
};
window.switchView(getActiveViewFromHash());
window.addEventListener('hashchange', () => window.switchView(getActiveViewFromHash()));

document.getElementById('navSeg')?.addEventListener('click', (ev) => {
  if (window.__lgOn) return;
  const btn = ev.target.closest('[data-value]');
  if (btn) window.switchView(btn.dataset.value);
});
document.getElementById('lgLangSeg')?.addEventListener('click', (ev) => {
  if (window.__lgOn) return;
  const btn = ev.target.closest('[data-value]');
  const root = document.getElementById('lgLangSeg');
  if (btn && root) {
    const priv = root.dataset.privacy || '0';
    window.location.href = '/?privacy=' + encodeURIComponent(priv) + '&lang=' + encodeURIComponent(btn.dataset.value) + window.location.hash;
  }
});

function _sysScheme() {
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}
function _applyScheme(override) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (override === 'light' || override === 'dark') {
    if (meta) meta.content = override;
    document.documentElement.setAttribute('data-theme', override);
  } else {
    if (meta) meta.content = 'light dark';
    document.documentElement.removeAttribute('data-theme');
  }
}
function toggleTheme() {
  let stored = null;
  try { stored = localStorage.getItem('color-scheme') || localStorage.getItem('fleet_theme'); } catch (e) {}
  const current = (stored === 'light' || stored === 'dark') ? stored : _sysScheme();
  const target = current === 'dark' ? 'light' : 'dark';
  try {
    localStorage.setItem('color-scheme', target);
    localStorage.removeItem('fleet_theme');
  } catch (e) {}
  _applyScheme(target);
  window.dispatchEvent(new CustomEvent('fleet-theme-change', { detail: { theme: target } }));
}
window.addEventListener('storage', (ev) => {
  if (ev.key === 'color-scheme') _applyScheme(ev.newValue);
});

function openSettingsModal() {
  const d = document.getElementById('settingsModal');
  if (d && !d.open && typeof d.showModal === 'function') d.showModal();
}
(function wireDialogLightDismiss() {
  const dlg = document.getElementById('settingsModal');
  if (!dlg) return;
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    dlg.addEventListener('click', (event) => {
      if (event.target !== dlg) return;
      const rect = dlg.getBoundingClientRect();
      const inside = (
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width
      );
      if (!inside) dlg.close();
    });
  }
})();

function setBudgetPreset(val) {
  document.getElementById('inp_budget').value = String(val);
  syncExternalFromRemaining();
}
function syncExternalFromRemaining() {
  const b = parseFloat(document.getElementById('inp_budget').value || '0');
  const remRaw = document.getElementById('inp_rem_quick').value;
  if (remRaw === '' || isNaN(b) || b <= 0) return;
  const rem = parseFloat(remRaw);
  if (isNaN(rem)) return;
  const ext = Math.max(0, b - rem - LOCAL_PAID_USD);
  document.getElementById('inp_ext').value = ext.toFixed(2);
}

let _toastTimer = null;
function showToast(text, ok) {
  const el = document.getElementById('toast');
  if (!el) return;
  el.textContent = text;
  el.className = 'toast show ' + (ok ? 'ok' : 'err');
  if (_toastTimer) clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => { el.classList.remove('show'); }, 4500);
}
(function restoreFlashToast() {
  try {
    const raw = sessionStorage.getItem('fleet_flash');
    if (raw) {
      sessionStorage.removeItem('fleet_flash');
      const f = JSON.parse(raw);
      if (f && f.text) showToast(f.text, !!f.ok);
    }
  } catch (e) {}
})();

function _writeClipboard(text, onOk) {
  const onFallback = () => {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      document.body.removeChild(ta);
      if (ok) onOk(); else showToast(COPY_ERR_LABEL, false);
    } catch (e) {
      showToast(COPY_ERR_LABEL, false);
    }
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(onOk).catch(onFallback);
  } else {
    onFallback();
  }
}
function copyText(btn, text) {
  recordStarEngagement();
  _writeClipboard(text, () => {
    const orig = btn.innerHTML;
    btn.textContent = COPIED_LABEL;
    setTimeout(() => { btn.innerHTML = orig; }, 1500);
  });
}
function copyModelId(text) {
  if (!text) return;
  recordStarEngagement();
  _writeClipboard(text, () => showToast(COPIED_LABEL + ': ' + text, true));
}

async function sendTestAlert(btn, endpoint) {
  recordStarEngagement();
  const orig = btn.innerHTML;
  btn.disabled = true;
  try {
    const resp = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csrf: CSRF_TOKEN }),
    });
    const data = await resp.json().catch(() => ({ ok: resp.ok, message: resp.statusText }));
    showToast(data.message || (data.ok ? 'OK' : 'Error'), !!data.ok);
  } catch (err) {
    showToast(String(err), false);
  } finally {
    btn.disabled = false;
    btn.innerHTML = orig;
  }
}

document.querySelectorAll('form[data-async="1"]').forEach((form) => {
  form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    recordStarEngagement();
    const btn = form.querySelector('button[type="submit"]');
    const origHtml = btn ? btn.innerHTML : '';
    if (btn) {
      btn.disabled = true;
      const ico = btn.querySelector('svg');
      if (ico) ico.classList.add('spinning');
    }
    try {
      const payload = {};
      new FormData(form).forEach((v, k) => { payload[k] = v; });
      const resp = await fetch(form.action, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await resp.json().catch(() => ({ ok: resp.ok, message: resp.statusText }));
      const msgText = data.message || (data.ok ? 'Done' : 'Error');
      showToast(msgText, !!data.ok);
      if (data.ok) {
        try { sessionStorage.setItem('fleet_flash', JSON.stringify({ text: msgText, ok: true })); } catch (e) {}
        setTimeout(() => { window.location.reload(); }, 350);
      } else if (btn) {
        btn.disabled = false;
        btn.innerHTML = origHtml;
      }
    } catch (err) {
      showToast(String(err), false);
      if (btn) { btn.disabled = false; btn.innerHTML = origHtml; }
    }
  });
});

document.addEventListener('keydown', (ev) => {
  if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
  const tgt = ev.target;
  if (tgt && (['INPUT', 'TEXTAREA', 'SELECT'].includes(tgt.tagName) || tgt.isContentEditable)) return;
  const dlg = document.getElementById('settingsModal');
  if (dlg && dlg.open) return;
  if (ev.key === 'r' || ev.key === 'R') {
    const btn = document.getElementById('btnRefresh');
    if (btn) btn.click();
  } else if (ev.key === 's' || ev.key === 'S') {
    openSettingsModal();
  }
});

const STAR_DISMISSED_KEY = 'pro:star-v2:dismissed';
const STAR_DONE_KEY = 'pro:star-v2:starred';
const STAR_ACTIONS_KEY = 'pro:star-v2:actions';
const STAR_SESSIONS_KEY = 'pro:star-v2:sessions';
const STAR_LAST_SESSION_KEY = 'pro:star-v2:last_session_ts';
let _starAutoHideTimer = null;
let _confettiState = null;

function _starStorageGet(key) {
  try { return localStorage.getItem(key) === '1'; } catch (e) { return false; }
}
function _starStorageSet(key, val) {
  try {
    if (val) localStorage.setItem(key, '1');
    else localStorage.removeItem(key);
    return true;
  } catch (e) {
    return false;
  }
}
function _starGetInt(key) {
  try {
    const n = parseInt(localStorage.getItem(key) || '0', 10);
    return Number.isFinite(n) ? n : 0;
  } catch (e) {
    return 0;
  }
}
function _starSetInt(key, val) {
  try { localStorage.setItem(key, String(val)); return true; } catch (e) { return false; }
}
function recordStarEngagement() {
  _starSetInt(STAR_ACTIONS_KEY, _starGetInt(STAR_ACTIONS_KEY) + 1);
}
function _canPersistStar() {
  try {
    const probe = '__pro_star_probe__';
    localStorage.setItem(probe, '1');
    localStorage.removeItem(probe);
    return true;
  } catch (e) {
    return false;
  }
}
const _settingsForm = document.querySelector('#settingsModal form');
if (_settingsForm) {
  _settingsForm.addEventListener('submit', () => recordStarEngagement());
}

function _ensureConfettiCanvas() {
  const w = window.innerWidth || 1280;
  const h = window.innerHeight || 720;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  if (_confettiState && document.body.contains(_confettiState.canvas)) {
    return _confettiState;
  }
  const canvas = document.createElement('canvas');
  canvas.setAttribute('aria-hidden', 'true');
  canvas.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:9999;';
  canvas.width = Math.floor(w * dpr);
  canvas.height = Math.floor(h * dpr);
  document.body.appendChild(canvas);
  const ctx = canvas.getContext('2d');
  if (!ctx) { canvas.remove(); return null; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const state = { canvas, ctx, w, h, particles: [], rafId: 0, lastTs: 0, onResize: null };
  state.onResize = () => {
    const nw = window.innerWidth || 1280;
    const nh = window.innerHeight || 720;
    const ndpr = Math.min(window.devicePixelRatio || 1, 2);
    state.w = nw;
    state.h = nh;
    canvas.width = Math.floor(nw * ndpr);
    canvas.height = Math.floor(nh * ndpr);
    ctx.setTransform(ndpr, 0, 0, ndpr, 0, 0);
  };
  window.addEventListener('resize', state.onResize, { passive: true });
  _confettiState = state;
  return state;
}

function _spawnConfettiBurst(opts) {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const state = _ensureConfettiCanvas();
  if (!state) return;

  const count = opts.particleCount || 80;
  const angleDeg = opts.angle !== undefined ? opts.angle : 90;
  const spreadDeg = opts.spread !== undefined ? opts.spread : 360;
  const startVel = opts.startVelocity || 45;
  const decay = opts.decay || 0.91;
  const gravity = (opts.gravity !== undefined ? opts.gravity : 1.0) * 3.0;
  const drift = opts.drift || 0;
  const ticks = opts.ticks || 200;
  const baseScalar = opts.scalar || 1.15;
  const shapes = opts.shapes || ['square', 'circle', 'star', 'streamer'];
  const palette = opts.colors || ['#f59e0b', '#fbbf24', '#10b981', '#34d399', '#3b82f6', '#60a5fa', '#ec4899', '#a855f7', '#f97316', '#ffffff'];

  const ox = opts.ox !== undefined ? opts.ox : state.w * (opts.x !== undefined ? opts.x : 0.5);
  const oy = opts.oy !== undefined ? opts.oy : state.h * (opts.y !== undefined ? opts.y : 0.5);
  const radAngle = angleDeg * (Math.PI / 180);
  const radSpread = spreadDeg * (Math.PI / 180);

  for (let i = 0; i < count; i++) {
    const scalar = baseScalar * (0.85 + Math.random() * 0.65);
    state.particles.push({
      x: ox,
      y: oy,
      wobble: Math.random() * 10,
      wobbleSpeed: Math.min(0.12, Math.random() * 0.1 + 0.05),
      velocity: startVel * 0.5 + Math.random() * startVel,
      angle2D: -radAngle + (0.5 * radSpread - Math.random() * radSpread),
      tiltAngle: (Math.random() * 0.5 + 0.25) * Math.PI,
      tiltSpeed: 0.08 + Math.random() * 0.06,
      color: palette[i % palette.length],
      shape: shapes[Math.floor(Math.random() * shapes.length)],
      tick: 0,
      totalTicks: ticks,
      decay,
      drift,
      gravity,
      scalar,
      ovalScalar: 0.65,
      random: Math.random() + 2,
      tiltSin: 0,
      tiltCos: 0,
      wobbleX: ox,
      wobbleY: oy,
    });
  }

  if (state.rafId) return;
  state.lastTs = performance.now();

  const drawStar = (c, rInner, rOuter) => {
    c.beginPath();
    let rot = (Math.PI / 2) * 3;
    const step = Math.PI / 5;
    for (let i = 0; i < 5; i++) {
      c.lineTo(Math.cos(rot) * rOuter, Math.sin(rot) * rOuter);
      rot += step;
      c.lineTo(Math.cos(rot) * rInner, Math.sin(rot) * rInner);
      rot += step;
    }
    c.closePath();
    c.fill();
  };

  const stepFrame = (now) => {
    const dt = Math.min(2.2, Math.max(0.25, (now - state.lastTs) / 16.6667));
    state.lastTs = now;
    const ctx = state.ctx;
    ctx.clearRect(0, 0, state.w, state.h);

    const alive = [];
    for (const p of state.particles) {
      p.tick += dt;
      if (p.tick >= p.totalTicks) continue;

      p.x += (Math.cos(p.angle2D) * p.velocity + p.drift) * dt;
      p.y += (Math.sin(p.angle2D) * p.velocity + p.gravity) * dt;
      p.velocity *= Math.pow(p.decay, dt);
      p.wobble += p.wobbleSpeed * dt;
      p.wobbleX = p.x + 11 * p.scalar * Math.cos(p.wobble);
      p.wobbleY = p.y + 11 * p.scalar * Math.sin(p.wobble);
      p.tiltAngle += p.tiltSpeed * dt;
      p.tiltSin = Math.sin(p.tiltAngle);
      p.tiltCos = Math.cos(p.tiltAngle);
      p.random = Math.random() + 2;

      const progress = p.tick / p.totalTicks;
      const alpha = progress > 0.58 ? Math.max(0, 1 - Math.pow((progress - 0.58) / 0.42, 1.4)) : 1;

      const x1 = p.x + p.random * p.tiltCos;
      const y1 = p.y + p.random * p.tiltSin;
      const x2 = p.wobbleX + p.random * p.tiltCos;
      const y2 = p.wobbleY + p.random * p.tiltSin;

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = p.color;
      ctx.strokeStyle = p.color;

      if (p.shape === 'circle') {
        ctx.beginPath();
        const rx = Math.max(1.5, Math.abs(x2 - x1) * p.ovalScalar);
        const ry = Math.max(1.5, Math.abs(y2 - y1) * p.ovalScalar);
        ctx.ellipse(p.x, p.y, rx, ry, (Math.PI / 10) * p.wobble, 0, Math.PI * 2);
        ctx.fill();
      } else if (p.shape === 'star') {
        ctx.translate(p.x, p.y);
        ctx.rotate(p.tiltAngle);
        ctx.scale(1, Math.max(0.35, Math.abs(p.tiltCos)));
        drawStar(ctx, 4.5 * p.scalar, 9.5 * p.scalar);
      } else if (p.shape === 'streamer') {
        ctx.beginPath();
        ctx.lineWidth = Math.max(2, 2.8 * p.scalar);
        ctx.lineCap = 'round';
        ctx.moveTo(p.x, p.y);
        const mx = (p.x + p.wobbleX) * 0.5 + p.tiltSin * 7 * p.scalar;
        const my = (p.y + p.wobbleY) * 0.5 + p.tiltCos * 7 * p.scalar;
        ctx.quadraticCurveTo(mx, my, p.wobbleX + (p.wobbleX - p.x), p.wobbleY + (p.wobbleY - p.y));
        ctx.stroke();
      } else {
        ctx.beginPath();
        ctx.moveTo(Math.floor(p.x), Math.floor(p.y));
        ctx.lineTo(Math.floor(p.wobbleX), Math.floor(y1));
        ctx.lineTo(Math.floor(x2), Math.floor(y2));
        ctx.lineTo(Math.floor(x1), Math.floor(p.wobbleY));
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
      alive.push(p);
    }
    state.particles = alive;
    if (alive.length > 0) {
      state.rafId = requestAnimationFrame(stepFrame);
    } else {
      window.removeEventListener('resize', state.onResize);
      state.canvas.remove();
      _confettiState = null;
    }
  };
  state.rafId = requestAnimationFrame(stepFrame);
}

function celebrateConfetti(anchorEl) {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const w = window.innerWidth || 1280;
  const h = window.innerHeight || 720;
  let ox = w * 0.84;
  let oy = h * 0.16;
  if (anchorEl && typeof anchorEl.getBoundingClientRect === 'function') {
    const rect = anchorEl.getBoundingClientRect();
    if (rect.width > 0 || rect.height > 0) {
      ox = rect.left + rect.width * 0.5;
      oy = rect.top + rect.height * 0.45;
    }
  }
  _spawnConfettiBurst({
    ox, oy, particleCount: 180, angle: 90, spread: 360,
    startVelocity: 54, decay: 0.912, gravity: 1.05, ticks: 230, scalar: 1.28,
  });
  setTimeout(() => {
    _spawnConfettiBurst({
      x: 0.08, y: 0.68, particleCount: 70, angle: 58, spread: 64,
      startVelocity: 64, decay: 0.91, gravity: 1.0, drift: 0.2, ticks: 220, scalar: 1.22,
    });
    _spawnConfettiBurst({
      x: 0.92, y: 0.68, particleCount: 70, angle: 122, spread: 64,
      startVelocity: 64, decay: 0.91, gravity: 1.0, drift: -0.2, ticks: 220, scalar: 1.22,
    });
  }, 150);
  setTimeout(() => {
    _spawnConfettiBurst({
      ox, oy, particleCount: 45, angle: 90, spread: 360,
      startVelocity: 36, decay: 0.915, gravity: 0.85, ticks: 210, scalar: 1.38,
      shapes: ['star', 'circle'], colors: ['#fbbf24', '#fde047', '#f59e0b', '#fffbeb'],
    });
  }, 320);
}

function dismissStarPrompt(persist = true) {
  if (_starAutoHideTimer) { clearTimeout(_starAutoHideTimer); _starAutoHideTimer = null; }
  const box = document.getElementById('starPrompt');
  if (box) box.classList.remove('show');
  if (persist) {
    _starStorageSet(STAR_DISMISSED_KEY, true);
    fetch('/api/github-star-dismiss', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csrf: CSRF_TOKEN }),
    }).catch(() => undefined);
  }
}

function resetStarPrompt() {
  if (_starAutoHideTimer) { clearTimeout(_starAutoHideTimer); _starAutoHideTimer = null; }
  const box = document.getElementById('starPrompt');
  const icon = document.getElementById('starPromptIcon');
  const title = document.getElementById('starPromptTitle');
  const desc = document.getElementById('starPromptDesc');
  const actions = document.getElementById('starPromptActions');
  if (box) box.classList.remove('is-thanks');
  if (icon) icon.innerHTML = STAR_I18N.starIcon;
  if (title) title.textContent = STAR_I18N.promptTitle;
  if (desc) desc.textContent = STAR_I18N.promptDesc;
  if (actions) {
    actions.innerHTML = '';
    const dismissBtn = document.createElement('button');
    dismissBtn.type = 'button';
    dismissBtn.className = 'btn ghost';
    dismissBtn.textContent = STAR_I18N.dismiss;
    dismissBtn.onclick = () => dismissStarPrompt(true);
    const ctaBtn = document.createElement('button');
    ctaBtn.type = 'button';
    ctaBtn.className = 'btn star-cta';
    ctaBtn.id = 'starActionBtn';
    ctaBtn.textContent = STAR_I18N.cta;
    ctaBtn.onclick = () => starInPlace();
    actions.append(dismissBtn, ctaBtn);
  }
}

function showThanksInPlace() {
  if (_starAutoHideTimer) clearTimeout(_starAutoHideTimer);
  const box = document.getElementById('starPrompt');
  const icon = document.getElementById('starPromptIcon');
  const title = document.getElementById('starPromptTitle');
  const desc = document.getElementById('starPromptDesc');
  const actions = document.getElementById('starPromptActions');
  if (box) { box.classList.add('show'); box.classList.add('is-thanks'); }
  if (icon) icon.innerHTML = STAR_I18N.sparkleIcon;
  if (title) title.textContent = STAR_I18N.thanksTitle;
  if (desc) desc.textContent = STAR_I18N.thanksDesc;
  if (actions) {
    actions.innerHTML = '';
    const link = document.createElement('a');
    link.className = 'btn ghost';
    link.href = GITHUB_REPO_URL;
    link.target = '_blank';
    link.rel = 'noreferrer';
    link.textContent = 'GitHub';
    actions.appendChild(link);
  }
  _starAutoHideTimer = setTimeout(() => dismissStarPrompt(false), 5000);
}

async function starInPlace() {
  const box = document.getElementById('starPrompt');
  const btn = document.getElementById('starActionBtn');
  if (btn) { btn.disabled = true; btn.textContent = STAR_I18N.starring; }
  try {
    const resp = await fetch('/api/github-star', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csrf: CSRF_TOKEN }),
    });
    const data = await resp.json().catch(() => ({ ok: false, fallback_url: GITHUB_REPO_URL }));
    if (data.ok && data.starred) {
      _starStorageSet(STAR_DONE_KEY, true);
      _starStorageSet(STAR_DISMISSED_KEY, true);
      showThanksInPlace();
      celebrateConfetti(box);
      return;
    }
    const targetUrl = data.fallback_url || GITHUB_REPO_URL;
    const canPopup = !navigator.userActivation || navigator.userActivation.isActive !== false;
    const opened = canPopup ? window.open(targetUrl, '_blank', 'noopener,noreferrer') : null;
    if (opened) {
      _starStorageSet(STAR_DISMISSED_KEY, true);
      showThanksInPlace();
      celebrateConfetti(box);
      return;
    }
    if (btn) {
      btn.disabled = false;
      btn.textContent = STAR_I18N.openGh;
      btn.onclick = () => {
        window.open(targetUrl, '_blank', 'noopener,noreferrer');
        _starStorageSet(STAR_DISMISSED_KEY, true);
        showThanksInPlace();
        celebrateConfetti(box);
      };
    }
  } catch (err) {
    if (btn) {
      btn.disabled = false;
      btn.textContent = STAR_I18N.openGh;
      btn.onclick = () => {
        window.open(GITHUB_REPO_URL, '_blank', 'noopener,noreferrer');
        _starStorageSet(STAR_DISMISSED_KEY, true);
        showThanksInPlace();
        celebrateConfetti(box);
      };
    }
  }
}

function isMatureEnough(info) {
  const m = (info && info.maturity) || {};
  const ageHours = Number(m.age_hours || 0);
  const taskCount = Number(m.task_count || 0);
  const totalOps = Math.max(Number(m.server_ops || 0), _starGetInt(STAR_ACTIONS_KEY));
  const sessions = _starGetInt(STAR_SESSIONS_KEY);
  return (ageHours >= 0.25 && totalOps >= 5)
    || (ageHours >= 24 && (sessions >= 3 || taskCount >= 2 || totalOps >= 2))
    || (taskCount >= 3 && sessions >= 2);
}

function waitForVisibleAttention() {
  return new Promise((resolve) => {
    let calmTimer = null;
    let seenSignal = false;
    let done = false;
    const signals = ['pointermove', 'pointerdown', 'wheel', 'keydown', 'touchstart'];
    const isViewClear = () => {
      if (document.visibilityState !== 'visible' || !document.hasFocus()) return false;
      const dlg = document.getElementById('settingsModal');
      if (dlg && dlg.open) return false;
      const upd = document.getElementById('updatePrompt');
      if (upd && upd.classList.contains('show')) return false;
      const toast = document.getElementById('toast');
      if (toast && toast.classList.contains('show')) return false;
      return true;
    };
    const cleanup = () => {
      if (calmTimer) clearTimeout(calmTimer);
      signals.forEach((ev) => window.removeEventListener(ev, onSignal, true));
      document.removeEventListener('visibilitychange', scheduleCheck);
      window.removeEventListener('focus', scheduleCheck);
    };
    const scheduleCheck = () => {
      if (done) return;
      if (calmTimer) clearTimeout(calmTimer);
      if (!seenSignal || !isViewClear()) {
        if (seenSignal && document.visibilityState === 'visible' && document.hasFocus()) {
          calmTimer = setTimeout(scheduleCheck, 600);
        }
        return;
      }
      calmTimer = setTimeout(() => {
        if (done) return;
        if (!isViewClear()) {
          scheduleCheck();
          return;
        }
        done = true;
        cleanup();
        resolve();
      }, 1200);
    };
    const onSignal = () => {
      seenSignal = true;
      scheduleCheck();
    };
    signals.forEach((ev) => window.addEventListener(ev, onSignal, { capture: true, passive: true }));
    document.addEventListener('visibilitychange', scheduleCheck);
    window.addEventListener('focus', scheduleCheck);
  });
}

(function initStarPrompt() {
  const canPersist = _canPersistStar();
  if (canPersist) {
    const nowMs = Date.now();
    const lastMs = _starGetInt(STAR_LAST_SESSION_KEY);
    if (!lastMs || (nowMs - lastMs) > 30 * 60 * 1000) {
      _starSetInt(STAR_SESSIONS_KEY, _starGetInt(STAR_SESSIONS_KEY) + 1);
      _starSetInt(STAR_LAST_SESSION_KEY, nowMs);
    }
  }

  const params = new URLSearchParams(window.location.search || '');
  if (params.get('star_preview') === '1') {
    setTimeout(() => {
      resetStarPrompt();
      const box = document.getElementById('starPrompt');
      if (box) box.classList.add('show');
    }, 600);
    return;
  }

  fetch('/api/github-star')
    .then((r) => (r.ok ? r.json() : null))
    .then(async (info) => {
      if (!info) return;
      if (info.starred === true) {
        _starStorageSet(STAR_DONE_KEY, true);
        _starStorageSet(STAR_DISMISSED_KEY, true);
        return;
      }
      if (info.maturity && info.maturity.dismissed) {
        _starStorageSet(STAR_DISMISSED_KEY, true);
        return;
      }
      if (!canPersist || _starStorageGet(STAR_DISMISSED_KEY)) return;
      if (!isMatureEnough(info)) return;
      await waitForVisibleAttention();
      if (_starStorageGet(STAR_DISMISSED_KEY) || _starStorageGet(STAR_DONE_KEY)) return;
      resetStarPrompt();
      const box = document.getElementById('starPrompt');
      if (box) box.classList.add('show');
    })
    .catch(() => undefined);
})();

let _activeUpdateRef = '';
function _updDismissKey(ref) {
  return 'pro:update-dismissed:' + String(ref || 'latest');
}
function dismissUpdatePrompt(persist = true) {
  const box = document.getElementById('updatePrompt');
  if (box) box.classList.remove('show');
  if (persist && _activeUpdateRef) {
    try { localStorage.setItem(_updDismissKey(_activeUpdateRef), '1'); } catch (e) {}
  }
}
function showUpdatePrompt(info) {
  const box = document.getElementById('updatePrompt');
  const pill = document.getElementById('updateVerPill');
  const desc = document.getElementById('updatePromptDesc');
  const diffLink = document.getElementById('updateDiffLink');
  const btn = document.getElementById('updateActionBtn');
  if (!box || !info) return;

  _activeUpdateRef = String(info.target_ref || info.remote_short_sha || '');
  const localLabel = 'v' + String(info.local_version || APP_VERSION);
  if (pill) {
    if (info.channel === 'release' && info.release_tag) {
      pill.textContent = localLabel + ' -> ' + info.release_tag;
    } else if (info.behind_count) {
      pill.textContent = UPDATE_I18N.behind.replace('{n}', String(info.behind_count));
    } else {
      pill.textContent = _activeUpdateRef || 'main';
    }
  }
  const summary = info.release_summary || info.commit_message || '';
  const blockMsg = PAGE_LANG === 'en' ? (info.block_reason_en || info.block_reason || '') : (info.block_reason || '');
  if (desc) {
    if (!info.can_auto_update && blockMsg) {
      desc.textContent = (summary ? summary + ' — ' : '') + blockMsg;
    } else {
      desc.textContent = summary || GITHUB_REPO_URL;
    }
  }
  if (diffLink) {
    diffLink.href = info.compare_url || GITHUB_REPO_URL;
  }
  if (btn) {
    btn.style.display = info.can_auto_update ? 'inline-flex' : 'none';
    btn.disabled = false;
    btn.textContent = UPDATE_I18N.now;
  }
  const starBox = document.getElementById('starPrompt');
  if (starBox) starBox.classList.remove('show');
  box.classList.add('show');
}

async function checkForUpdates(force = true) {
  const btn = document.getElementById('btnCheckUpdate');
  const origHtml = btn ? btn.innerHTML : '';
  if (btn) {
    btn.disabled = true;
    const lbl = btn.querySelector('span');
    if (lbl) lbl.textContent = UPDATE_I18N.checking;
  }
  try {
    const resp = await fetch('/api/update-status' + (force ? '?force=1' : ''));
    const info = await resp.json().catch(() => null);
    if (!info || !info.ok) {
      showToast(UPDATE_I18N.offline, false);
      return;
    }
    if (info.update_available) {
      try { localStorage.removeItem(_updDismissKey(info.target_ref || info.remote_short_sha)); } catch (e) {}
      showUpdatePrompt(info);
    } else {
      showToast(UPDATE_I18N.latest + ' (v' + String(info.local_version || APP_VERSION) + ')', true);
    }
  } catch (err) {
    showToast(UPDATE_I18N.offline, false);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = origHtml;
    }
  }
}

async function _pollHealthAndReload(msgText) {
  for (let i = 0; i < 20; i++) {
    await new Promise((r) => setTimeout(r, 800));
    try {
      const r = await fetch('/api/health', { cache: 'no-store' });
      if (r.ok) {
        try { sessionStorage.setItem('fleet_flash', JSON.stringify({ text: msgText, ok: true })); } catch (e) {}
        window.location.reload();
        return;
      }
    } catch (e) {}
  }
  window.location.reload();
}

async function runSelfUpdate() {
  const btn = document.getElementById('updateActionBtn');
  if (btn) { btn.disabled = true; btn.textContent = UPDATE_I18N.updating; }
  try {
    const resp = await fetch('/api/self-update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csrf: CSRF_TOKEN }),
    });
    const data = await resp.json().catch(() => ({ ok: resp.ok, message: resp.statusText }));
    const msgText = data.message || (data.ok ? 'Updated' : 'Update failed');
    if (data.ok && data.restarting) {
      if (btn) btn.textContent = UPDATE_I18N.restarting;
      showToast(msgText, true);
      setTimeout(() => { _pollHealthAndReload(msgText); }, 900);
      return;
    }
    showToast(msgText, !!data.ok);
    if (data.ok) {
      dismissUpdatePrompt(false);
    } else if (btn) {
      btn.disabled = false;
      btn.textContent = UPDATE_I18N.now;
    }
  } catch (err) {
    showToast(String(err), false);
    if (btn) { btn.disabled = false; btn.textContent = UPDATE_I18N.now; }
  }
}

(function initUpdateCheck() {
  const params = new URLSearchParams(window.location.search || '');
  if (params.get('update_preview') === '1') {
    setTimeout(() => {
      showUpdatePrompt({
        ok: true,
        update_available: true,
        channel: 'release',
        target_ref: 'v3.1.0',
        release_tag: 'v3.1.0',
        release_summary: PAGE_LANG === 'en' ? 'iOS 27 Liquid Glass cockpit & one-click GitHub self-update.' : 'iOS 27 Liquid Glass 驾驶舱与一键自动更新上线。',
        compare_url: GITHUB_REPO_URL + '/releases',
        local_version: APP_VERSION,
        can_auto_update: true,
      });
    }, 450);
    return;
  }
  fetch('/api/update-status')
    .then((r) => (r.ok ? r.json() : null))
    .then((info) => {
      if (!info || !info.ok || !info.update_available) return;
      const ref = String(info.target_ref || info.remote_short_sha || '');
      try {
        if (ref && localStorage.getItem(_updDismissKey(ref)) === '1') return;
      } catch (e) {}
      showUpdatePrompt(info);
    })
    .catch(() => undefined);
})();
