(() => {
  const state = {
    csrf: '',
    snapshot: null,
    tasks: [],
    sse: null,
  };

  const $ = (id) => document.getElementById(id);
  const esc = (s) =>
    String(s ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

  const cleanText = (s) => String(s ?? '').replace(/\u00b7/g, ' / ');

  function showToast(msg, ok = true) {
    const el = $('toast');
    if (!el) return;
    el.textContent = cleanText(msg);
    el.className = `toast ${ok ? 'ok' : 'err'}`;
    el.hidden = false;
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => { el.hidden = true; }, 4500);
  }

  async function apiGet(path) {
    const resp = await fetch(path, { headers: { Accept: 'application/json' } });
    return resp.json();
  }

  async function apiPost(path, payload = {}) {
    const resp = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ ...payload, csrf: state.csrf }),
    });
    const data = await resp.json();
    if (!resp.ok && data && !data.ok) return data;
    return data;
  }

  function renderPools(pools) {
    const primary = [];
    const cloud = [];
    for (const p of pools || []) {
      if (p.pool === 'agy_gemini_weekly' || p.pool === 'agy_claude_5h') primary.push(p);
      else cloud.push(p);
    }

    const renderCard = (p) => {
      const pct = typeof p.pct === 'number' ? Math.max(0, Math.min(100, p.pct)) : null;
      const barHtml = pct !== null
        ? `<div class="bar-track"><div class="bar-fill" style="width:${pct.toFixed(1)}%"></div></div>`
        : '';
      const tone = p.badge_tone === 'live' ? 'live' : '';
      return `
        <article class="card pool-card">
          <div class="card-head">
            <span class="pool-name">${esc(cleanText(p.title || p.pool))}</span>
            <span class="pool-status ${tone}">${esc(cleanText(p.badge || ''))}</span>
          </div>
          <div class="pool-primary">${esc(cleanText(p.primary || '--'))}</div>
          ${barHtml}
          <div class="pool-detail">${esc(cleanText(p.detail || ''))}</div>
        </article>`;
    };

    $('primaryPools').innerHTML = primary.length
      ? primary.map(renderCard).join('')
      : '<article class="card"><div class="pool-detail">等待本地 Antigravity 探针回报...</div></article>';
    $('cloudPools').innerHTML = cloud.map(renderCard).join('');
  }

  function renderOverview(snap) {
    if (!snap) return;
    $('tierBadge').textContent = String(snap.plan_tier || 'pro').toUpperCase();
    $('updatedAt').textContent = snap.updated_at ? `更新于 ${snap.updated_at.slice(11, 19)}` : '已同步';

    const r = snap.routing || {};
    $('verdictHeadline').textContent = cleanText(r.headline_zh || '等待算力状态');
    $('verdictReason').textContent = cleanText(r.reason_zh || '');

    const chips = [r.recommended_coding_model, r.recommended_triage_model].filter(Boolean);
    $('modelChips').innerHTML = chips
      .map((m) => `<button type="button" class="chip" data-copy="${esc(m)}" title="点击复制模型名">${esc(m)}</button>`)
      .join('');

    const d7Usd = Number(r.lens_d7_usd || 0);
    const planCost = Number(snap.plan_monthly_usd || 19.99);
    const roiX = Number(r.lens_roi_x || 0);
    $('roiUsd').textContent = `$${d7Usd.toFixed(2)}`;
    $('planCost').textContent = `/ $${planCost.toFixed(2)} 月费`;
    $('roiMult').textContent = `${roiX.toFixed(2)}x`;
    $('roiBar').style.width = `${Math.min(100, (d7Usd / Math.max(1, planCost)) * 100).toFixed(1)}%`;

    const vx = snap.vertex || {};
    const vxEl = $('vertexPill');
    if (vx.ready) {
      vxEl.className = 'vertex-pill ok';
      vxEl.textContent = `Vertex AI ADC 已就绪 (${vx.project_id} / ${vx.model})`;
    } else {
      vxEl.className = 'vertex-pill';
      vxEl.textContent = 'Vertex AI ADC 未就绪（需 gcloud auth application-default login）';
    }

    renderPools(snap.pools || []);
  }

  const WORKER_LABELS = {
    antigravity: 'Antigravity 隔离改代码',
    gemini_desktop: 'Gemini 桌面 0-Token',
    vertex_audit: 'Vertex AI 长文审计',
    colab_gpu: 'Colab L4 GPU',
  };

  function renderTasks(tasks) {
    const active = (tasks || []).filter((t) => ['READY', 'RUNNING', 'NEEDS_INPUT', 'AWAITING_APPROVAL'].includes(t.status));
    $('activeCount').textContent = String(active.length);

    const visible = (tasks || []).filter((t) => t.status !== 'ARCHIVED');
    if (!visible.length) {
      $('taskList').innerHTML = '<article class="card"><div class="pool-detail">队列为空。在上方输入一句话即可直接派给 4 路工人并发执行。</div></article>';
      return;
    }

    $('taskList').innerHTML = visible.map((t) => {
      const wt = WORKER_LABELS[t.worker_type] || t.worker_type || 'antigravity';
      const canMerge = t.status === 'AWAITING_APPROVAL' && t.branch_name;
      const canStart = ['READY', 'FAILED', 'REVISE_REQUESTED'].includes(t.status);
      const canPreview = Boolean(t.delivery_filename || t.output_summary || t.diff_stat);
      return `
        <article class="task-card">
          <div class="task-top">
            <span class="task-title">${esc(t.title)}</span>
            <span class="status-tag ${esc(t.status)}">${esc(t.status)}</span>
          </div>
          <div class="task-meta">${esc(wt)} | 项目 ${esc(t.project)} | ${esc(cleanText(t.cost_summary || ''))}</div>
          ${t.output_summary ? `<div class="task-summary">${esc(cleanText(t.output_summary))}</div>` : ''}
          <div class="task-actions">
            ${canStart ? `<button class="btn sm primary" data-act="dispatch" data-id="${esc(t.task_id)}">启动</button>` : ''}
            ${canPreview ? `<button class="btn sm" data-act="preview" data-id="${esc(t.task_id)}">预览结果</button>` : ''}
            ${canMerge ? `<button class="btn sm primary" data-act="merge" data-id="${esc(t.task_id)}">合并到主分支</button>` : ''}
            <button class="btn sm danger" data-act="discard" data-id="${esc(t.task_id)}">丢弃清理</button>
          </div>
        </article>`;
    }).join('');
  }

  async function loadAll() {
    try {
      const data = await apiGet('/v1/state');
      state.csrf = data.csrf || state.csrf;
      state.snapshot = data;
      state.tasks = data.tasks || [];
      renderOverview(data);
      renderTasks(state.tasks);
      if (data.settings) {
        $('cfgPlanTier').value = data.settings.plan_tier || 'pro';
        $('cfgVertexProj').value = data.settings.vertex_project_id || '';
        $('cfgVertexModel').value = data.settings.vertex_model || 'gemini-3-flash-preview';
        $('cfgProxy').value = data.settings.fleet_proxy || '';
        $('cfgNotify').value = data.settings.fleet_notify_urls || '';
        $('cfgDriveInbox').checked = Boolean(data.settings.enable_drive_inbox);
      }
    } catch (err) {
      showToast(`读取状态失败: ${err}`, false);
    }
  }

  function connectSSE() {
    if (state.sse) state.sse.close();
    const es = new EventSource('/v1/stream');
    state.sse = es;
    es.onopen = () => { $('sseDot').classList.add('live'); };
    es.onerror = () => { $('sseDot').classList.remove('live'); };
    const onUpdate = () => { loadAll(); };
    es.addEventListener('state_updated', onUpdate);
    es.addEventListener('pool_updated', onUpdate);
    es.addEventListener('tasks_updated', onUpdate);
  }

  // Tab switch
  document.querySelectorAll('.seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.seg-btn').forEach((b) => {
        b.classList.remove('active');
        b.setAttribute('aria-selected', 'false');
      });
      document.querySelectorAll('.view').forEach((v) => v.classList.remove('active'));
      btn.classList.add('active');
      btn.setAttribute('aria-selected', 'true');
      const target = $(`tab-${btn.dataset.tab}`);
      if (target) target.classList.add('active');
    });
  });

  // Theme toggle
  const savedTheme = localStorage.getItem('pro_v4_theme');
  if (savedTheme === 'light' || savedTheme === 'dark') {
    document.documentElement.setAttribute('data-theme', savedTheme);
  }
  $('btnTheme').addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', cur);
    localStorage.setItem('pro_v4_theme', cur);
  });

  // Model chip copy
  $('modelChips').addEventListener('click', async (e) => {
    const chip = e.target.closest('[data-copy]');
    if (!chip) return;
    try {
      await navigator.clipboard.writeText(chip.dataset.copy);
      showToast(`已复制模型名: ${chip.dataset.copy}`);
    } catch {
      showToast(chip.dataset.copy);
    }
  });

  // Overview actions
  $('btnRefresh').addEventListener('click', async () => {
    const res = await apiPost('/v1/actions/refresh');
    showToast(res.message || '已触发后台刷新', Boolean(res.ok));
    await loadAll();
  });

  $('btnWakeup').addEventListener('click', async () => {
    const res = await apiPost('/v1/actions/wakeup');
    showToast(res.message || '唤醒完成', Boolean(res.ok));
    await loadAll();
  });

  $('btnSyncGcp').addEventListener('click', async () => {
    showToast('正在同步 GCP 账单赠金...');
    const res = await apiPost('/v1/actions/sync-gcp');
    showToast(res.message || '同步完成', Boolean(res.ok));
    await loadAll();
  });

  $('btnVertexTest').addEventListener('click', async () => {
    const btn = $('btnVertexTest');
    btn.disabled = true;
    showToast('正在实测 Vertex AI 连通性...');
    try {
      const res = await apiPost('/v1/actions/vertex-test');
      showToast(res.message || (res.ok ? 'Vertex AI 连通正常' : 'Vertex AI 测试失败'), Boolean(res.ok));
    } finally {
      btn.disabled = false;
    }
  });

  // Workshop enqueue
  $('enqueueForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = $('taskTitle').value.trim();
    const prompt = $('taskPrompt').value.trim();
    const repo_path = $('taskRepo').value.trim();
    const worker_type = $('taskWorker').value;
    if (!title) return;
    const res = await apiPost('/v1/tasks/enqueue', {
      title,
      prompt: prompt || title,
      repo_path,
      worker_type,
      auto_start: true,
    });
    showToast(res.message || (res.ok ? '已入队开工' : '派发失败'), Boolean(res.ok));
    if (res.ok) {
      $('taskTitle').value = '';
      $('taskPrompt').value = '';
    }
    await loadAll();
  });

  // Task actions
  $('taskList').addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-act]');
    if (!btn) return;
    const act = btn.dataset.act;
    const task_id = btn.dataset.id;
    if (act === 'preview') {
      const res = await apiGet(`/v1/delivery/${encodeURIComponent(task_id)}`);
      $('previewTitle').textContent = res.filename ? `预览: ${res.filename}` : '结果预览';
      $('previewBody').textContent = res.content || res.error || '暂无内容';
      $('btnClosePreview').hidden = false;
      return;
    }
    if (act === 'dispatch') {
      const res = await apiPost('/v1/tasks/dispatch', { task_id });
      showToast(res.message || '已派发', Boolean(res.ok));
    } else if (act === 'merge') {
      const res = await apiPost('/v1/tasks/merge', { task_id });
      showToast(res.message || '合并完成', Boolean(res.ok));
    } else if (act === 'discard') {
      const res = await apiPost('/v1/tasks/discard', { task_id });
      showToast(res.message || '已丢弃清理', Boolean(res.ok));
    }
    await loadAll();
  });

  $('btnClosePreview').addEventListener('click', () => {
    $('previewTitle').textContent = '成品与 Diff 预览';
    $('previewBody').textContent = '点击左侧任意任务的「预览」按钮查看完整报告或改动摘要。';
    $('btnClosePreview').hidden = true;
  });

  // Settings modal
  $('btnSettings').addEventListener('click', () => $('settingsDialog').showModal());
  $('btnCloseSettings').addEventListener('click', () => $('settingsDialog').close());
  $('settingsForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const res = await apiPost('/v1/settings', {
      PLAN_TIER: $('cfgPlanTier').value,
      VERTEX_PROJECT_ID: $('cfgVertexProj').value.trim(),
      VERTEX_MODEL: $('cfgVertexModel').value.trim(),
      FLEET_PROXY: $('cfgProxy').value.trim(),
      FLEET_NOTIFY_URLS: $('cfgNotify').value.trim(),
      FLEET_ENABLE_DRIVE_INBOX: $('cfgDriveInbox').checked ? '1' : '0',
    });
    $('settingsDialog').close();
    showToast(res.message || '配置已保存', Boolean(res.ok));
    await loadAll();
  });

  loadAll();
  connectSSE();
})();
