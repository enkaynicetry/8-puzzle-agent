const DEFAULT_INITIAL = [2, 3, 6, 1, 5, 8, 4, 7, 0];
const DEFAULT_GOAL = [1, 2, 3, 4, 5, 6, 7, 8, 0];
const DEFAULT_COSTS = { UP: 1, DOWN: 1, LEFT: 2, RIGHT: 2 };

let algorithms = [];
let currentVersion = 'optimized';
let benchmarkScope = 'current';
let initialState = [...DEFAULT_INITIAL];
let goalState = [...DEFAULT_GOAL];
let currentState = [...DEFAULT_INITIAL];
let configMode = 'setup';
let swapSelection = null;

let solutionStates = [];
let solutionMoves = [];
let totalSolutionSteps = 0;
let isPathTruncated = false;
let currentStep = 0;
let playTimer = null;

// Giữ tham chiếu 8 thẻ DOM .tile để tái sử dụng xuyên suốt vòng đời trang (tránh hủy/tạo lại DOM gây giật animation)
const tileEls = {};

const algoSelect = document.getElementById('algoSelect');
const costField = document.getElementById('costField');
const costUpInput = document.getElementById('costUp');
const costDownInput = document.getElementById('costDown');
const costLeftInput = document.getElementById('costLeft');
const costRightInput = document.getElementById('costRight');
const depthField = document.getElementById('depthField');
const depthLimitInput = document.getElementById('depthLimit');
const beamField = document.getElementById('beamField');
const beamWidthInput = document.getElementById('beamWidth');
const planTreeBox = document.getElementById('planTreeBox');
const solvablePill = document.getElementById('solvablePill');
const solvableText = document.getElementById('solvableText');

const boardGrid = document.getElementById('boardGrid');
const miniInitialEl = document.getElementById('miniInitial');
const miniGoalEl = document.getElementById('miniGoal');
const inputInitial = document.getElementById('inputInitial');
const inputGoal = document.getElementById('inputGoal');
const setupControls = document.getElementById('setupControls');
const randomControls = document.getElementById('randomControls');

const btnRun = document.getElementById('btnRun');
const btnReload = document.getElementById('btnReload');
const btnPrev = document.getElementById('btnPrev');
const btnPlayPause = document.getElementById('btnPlayPause');
const btnNext = document.getElementById('btnNext');
const stepSlider = document.getElementById('stepSlider');
const stepCounter = document.getElementById('stepCounter');
const speedSelect = document.getElementById('speedSelect');

const metricCostSub = document.getElementById('metricCostSub');
const statusToast = document.getElementById('statusToast');
const traceList = document.getElementById('traceList');
const traceCount = document.getElementById('traceCount');
const compareModal = document.getElementById('compareModal');
const benchmarkBody = document.getElementById('benchmarkBody');

function countInversions(state) {
  let inv = 0;
  for (let i = 0; i < 9; i++) {
    if (state[i] === 0) continue;
    for (let j = i + 1; j < 9; j++) {
      if (state[j] !== 0 && state[i] > state[j]) inv++;
    }
  }
  return inv;
}

function isSolvable(init, goal) {
  return (countInversions(init) % 2) === (countInversions(goal) % 2);
}

function parseStateString(text) {
  const nums = text.trim().split(/[\s,]+/).map(Number);
  if (nums.length !== 9 || new Set(nums).size !== 9) return null;
  for (const n of nums) {
    if (!Number.isInteger(n) || n < 0 || n > 8) return null;
  }
  return nums;
}

function getSafeDepthLimit() {
  const raw = Number(depthLimitInput.value);
  const clamped = Math.max(0, Math.min(60, Number.isFinite(raw) ? Math.round(raw) : 25));
  depthLimitInput.value = clamped;
  return clamped;
}

function getSafeBeamWidth() {
  const raw = Number(beamWidthInput.value);
  const clamped = Math.max(1, Math.min(50, Number.isFinite(raw) ? Math.round(raw) : 5));
  beamWidthInput.value = clamped;
  return clamped;
}

function getActionCosts() {
  const costs = {
    UP: Number(costUpInput.value),
    DOWN: Number(costDownInput.value),
    LEFT: Number(costLeftInput.value),
    RIGHT: Number(costRightInput.value),
  };
  for (const [dir, val] of Object.entries(costs)) {
    if (!Number.isFinite(val) || val <= 0) {
      throw new Error(`Chi phí hành động ${dir} phải là số dương (> 0).`);
    }
  }
  return costs;
}

function formatNum(val) {
  if (val == null) return '—';
  return Number.isInteger(val) ? val.toLocaleString() : Number(val.toFixed(2)).toLocaleString();
}

// FastAPI trả detail là chuỗi với HTTPException(400), nhưng là mảng object với lỗi Pydantic(422)
function extractApiError(data, fallback) {
  if (!data || !data.detail) return fallback;
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail.map(e => e.msg || JSON.stringify(e)).join('; ');
  }
  return fallback;
}

async function loadAlgorithms() {
  try {
    const res = await fetch('/api/algorithms');
    if (!res.ok) throw new Error('Backend chưa sẵn sàng');
    const data = await res.json();
    algorithms = data.algorithms || [];
    renderAlgorithmOptions();
  } catch (_) {
    setToast('Không kết nối được FastAPI. Hãy chạy <code>uvicorn backend.main:app --reload</code> rồi tải lại trang.', 'err');
  }
}

function renderAlgorithmOptions(preferredBaseId = null) {
  const currentSpec = algorithms.find(a => a.id === algoSelect.value);
  const targetBase = preferredBaseId || (currentSpec ? currentSpec.base_id : null);
  const filtered = algorithms.filter(a => a.version === currentVersion);

  const grouped = {};
  for (const a of filtered) {
    if (!grouped[a.group]) grouped[a.group] = [];
    grouped[a.group].push(a);
  }

  algoSelect.innerHTML = Object.entries(grouped)
    .map(([group, items]) => `
      <optgroup label="${group}">
        ${items.map(a => `<option value="${a.id}">${a.name}</option>`).join('')}
      </optgroup>
    `)
    .join('');

  if (targetBase) {
    const match = filtered.find(a => a.base_id === targetBase);
    if (match) algoSelect.value = match.id;
  }
  updateAlgoOptions();
}

function updateAlgoOptions() {
  const current = algorithms.find(a => a.id === algoSelect.value);
  depthField.classList.toggle('hidden', !(current && current.needs_depth_limit));
  costField.classList.toggle('hidden', !(current && current.needs_action_costs));
  beamField.classList.toggle('hidden', !(current && current.needs_beam_width));
}

function initBoardDOM() {
  boardGrid.innerHTML = '';

  for (let i = 0; i < 9; i++) {
    const r = Math.floor(i / 3), c = i % 3;
    const slot = document.createElement('div');
    slot.className = 'slot';
    slot.style.left = `calc(${c} * ((100% - 24px) / 3 + 12px))`;
    slot.style.top = `calc(${r} * ((100% - 24px) / 3 + 12px))`;
    boardGrid.appendChild(slot);
  }

  for (let v = 1; v <= 8; v++) {
    const el = document.createElement('div');
    el.className = 'tile';
    el.textContent = v;
    el.addEventListener('click', () => handleMainTileClick(v));
    boardGrid.appendChild(el);
    tileEls[v] = el;
  }
}

function renderBoard(state) {
  currentState = state.slice();
  const z = state.indexOf(0);
  const zr = Math.floor(z / 3), zc = z % 3;

  for (let idx = 0; idx < 9; idx++) {
    const v = state[idx];
    if (v === 0) continue;
    const r = Math.floor(idx / 3), c = idx % 3;
    const el = tileEls[v];
    // Trong CSS transform: translate3d, 100% tính theo kích thước chính viên gạch; cộng thêm 12px khe hở sẽ khớp tuyệt đối với .slot
    el.style.transform = `translate3d(calc(${c} * (100% + 12px)), calc(${r} * (100% + 12px)), 0)`;
    el.classList.toggle('correct', goalState[idx] === v);
    el.classList.toggle('movable', Math.abs(r - zr) + Math.abs(c - zc) === 1);
  }
}

function renderMiniGrid(container, state, target) {
  container.innerHTML = '';
  state.forEach((v, idx) => {
    const cell = document.createElement('div');
    cell.className = `mini-cell ${v === 0 ? 'empty' : ''}`;
    if (swapSelection && swapSelection.target === target && swapSelection.idx === idx) {
      cell.classList.add('selected');
    }
    cell.textContent = v === 0 ? '·' : v;
    cell.addEventListener('click', () => handleMiniCellClick(target, idx));
    container.appendChild(cell);
  });
}

function syncStateViews() {
  renderMiniGrid(miniInitialEl, initialState, 'initial');
  renderMiniGrid(miniGoalEl, goalState, 'goal');
  inputInitial.value = initialState.join(' ');
  inputGoal.value = goalState.join(' ');

  const ok = isSolvable(initialState, goalState);
  solvablePill.className = `pill ${ok ? 'pill-ok' : 'pill-bad'}`;
  solvableText.textContent = ok ? 'Có thể giải' : 'Vô nghiệm (lệch chẵn/lẻ)';
}

function handleMiniCellClick(target, idx) {
  if (configMode !== 'setup') return;
  if (!swapSelection || swapSelection.target !== target) {
    swapSelection = { target, idx };
    syncStateViews();
    return;
  }
  if (swapSelection.idx === idx) {
    swapSelection = null;
    syncStateViews();
    return;
  }

  const arr = target === 'initial' ? initialState.slice() : goalState.slice();
  [arr[swapSelection.idx], arr[idx]] = [arr[idx], arr[swapSelection.idx]];
  swapSelection = null;
  if (target === 'initial') initialState = arr;
  else goalState = arr;

  resetSolution('Đã cập nhật trạng thái.');
}

function handleMainTileClick(val) {
  stopPlayback();
  const idx = currentState.indexOf(val);
  const z = currentState.indexOf(0);
  const r1 = Math.floor(idx / 3), c1 = idx % 3;
  const r2 = Math.floor(z / 3), c2 = z % 3;
  if (Math.abs(r1 - r2) + Math.abs(c1 - c2) !== 1) return;

  const next = currentState.slice();
  next[z] = val;
  next[idx] = 0;
  initialState = next;
  resetSolution('Đã di chuyển thủ công.');
}

function setMetrics(steps, expanded, frontier, time, costText = null) {
  document.getElementById('metricSteps').textContent = steps;
  document.getElementById('metricExpanded').textContent = expanded;
  document.getElementById('metricFrontier').textContent = frontier;
  document.getElementById('metricTime').textContent = time;
  if (costText) {
    metricCostSub.textContent = costText;
    metricCostSub.classList.remove('hidden');
  } else {
    metricCostSub.textContent = '';
    metricCostSub.classList.add('hidden');
  }
}

function setToast(html, type = '') {
  statusToast.className = `status-toast ${type}`;
  statusToast.innerHTML = html;
}

function resetSolution(msg = null) {
  stopPlayback();
  solutionStates = [];
  solutionMoves = [];
  totalSolutionSteps = 0;
  isPathTruncated = false;
  currentStep = 0;
  renderBoard(initialState);
  syncStateViews();
  updatePlaybackUI();
  renderTrace();
  if (planTreeBox) {
    planTreeBox.textContent = '';
    planTreeBox.classList.add('hidden');
  }
  setMetrics('—', '—', '—', '—');
  if (msg) setToast(msg);
}

function updatePlaybackUI() {
  const maxStep = Math.max(0, solutionStates.length - 1);
  const hasSol = maxStep > 0;
  stepSlider.max = maxStep;
  stepSlider.value = currentStep;
  stepSlider.disabled = !hasSol;
  stepCounter.textContent = `${currentStep} / ${maxStep}`;
  btnPrev.disabled = !hasSol || currentStep === 0;
  btnNext.disabled = !hasSol || currentStep === maxStep;
  btnPlayPause.disabled = !hasSol;
  btnPlayPause.textContent = playTimer ? '⏸' : '▶';
}

function goToStep(step) {
  if (!solutionStates.length) return;
  currentStep = Math.max(0, Math.min(step, solutionStates.length - 1));
  renderBoard(solutionStates[currentStep]);
  updatePlaybackUI();
  highlightTrace();
}

function startPlayback() {
  if (solutionStates.length <= 1) return;
  if (currentStep >= solutionStates.length - 1) goToStep(0);
  // Luôn dọn timer cũ trước khi tạo timer mới để tránh hiện tượng chạy chồng 2 vòng setInterval song song
  stopPlayback();
  playTimer = setInterval(() => {
    if (currentStep < solutionStates.length - 1) goToStep(currentStep + 1);
    else stopPlayback();
  }, Number(speedSelect.value));
  updatePlaybackUI();
}

function stopPlayback() {
  if (playTimer) {
    clearInterval(playTimer);
    playTimer = null;
  }
  updatePlaybackUI();
}

function renderTrace() {
  traceCount.textContent = isPathTruncated
    ? `${solutionMoves.length} / ${totalSolutionSteps.toLocaleString()} bước`
    : `${solutionMoves.length.toLocaleString()} bước`;
  if (!solutionMoves.length) {
    traceList.innerHTML = `<span class="empty-trace">Chưa có lộ trình giải.</span>`;
    return;
  }
  const arrow = { UP: '↑', DOWN: '↓', LEFT: '←', RIGHT: '→' };
  traceList.innerHTML = solutionMoves
    .map((m, i) => {
      const costTag = m.cost != null ? ` +${m.cost}` : '';
      return `<button class="move-chip" data-step="${i + 1}">#${i + 1} ${arrow[m.move]} (${m.tile})${costTag}</button>`;
    })
    .join('');

  traceList.querySelectorAll('.move-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      stopPlayback();
      goToStep(Number(btn.dataset.step));
    });
  });
  highlightTrace();
}

function highlightTrace() {
  traceList.querySelectorAll('.move-chip').forEach(btn => {
    const s = Number(btn.dataset.step);
    btn.classList.toggle('active', s === currentStep);
    btn.classList.toggle('passed', s < currentStep);
  });
}

async function runAgent() {
  stopPlayback();
  renderBoard(initialState);

  let actionCosts;
  try {
    actionCosts = getActionCosts();
  } catch (err) {
    setToast(`⚠ ${err.message}`, 'err');
    return;
  }

  btnRun.disabled = true;
  setToast('Đang giải...');

  try {
    const res = await fetch('/api/solve', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        initial_state: initialState,
        goal_state: goalState,
        algorithm: algoSelect.value,
        depth_limit: getSafeDepthLimit(),
        beam_width: getSafeBeamWidth(),
        action_costs: actionCosts
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(extractApiError(data, 'Lỗi từ Backend'));

    const spec = algorithms.find(a => a.id === data.algorithm);
    const costLabel = data.solved && spec && spec.needs_action_costs
      ? `Cost: ${formatNum(data.total_cost)}`
      : null;

    setMetrics(
      data.solved ? data.steps.toLocaleString() : 'N/A',
      data.expanded_nodes.toLocaleString(),
      data.max_frontier.toLocaleString(),
      `${Number(data.time_ms).toFixed(2)} ms`,
      costLabel
    );

    solutionStates = data.states || [];
    solutionMoves = data.moves || [];
    totalSolutionSteps = data.steps || 0;
    isPathTruncated = Boolean(data.path_truncated);
    currentStep = 0;
    renderTrace();
    if (planTreeBox) {
      if (data.conditional_plan) {
        planTreeBox.textContent = `Kế hoạch điều kiện (AND-OR):\n${data.conditional_plan}`;
        planTreeBox.classList.remove('hidden');
      } else {
        planTreeBox.textContent = '';
        planTreeBox.classList.add('hidden');
      }
    }
    updatePlaybackUI();

    if (data.solved) {
      const note = isPathTruncated
        ? ` • hiển thị ${solutionMoves.length}/${data.steps.toLocaleString()} bước`
        : '';
      setToast(`✦ Hoàn tất — <strong>${data.algorithm_name}</strong>${note}`, 'ok');
      if (solutionStates.length > 1) startPlayback();
    } else {
      setToast(`⚠ ${data.message}`, 'err');
      // Với Local Search (Hill Climbing / SA) dù bị kẹt chưa tới đích vẫn diễn hoạt quãng đường đã đi
      if (solutionStates.length > 1) startPlayback();
    }
  } catch (err) {
    setToast(`Lỗi: ${err.message}`, 'err');
  } finally {
    btnRun.disabled = false;
  }
}

async function requestRandom(mode) {
  try {
    const res = await fetch('/api/random', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode, goal_state: goalState })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(extractApiError(data, 'Không thể sinh ngẫu nhiên'));

    initialState = data.initial_state;
    goalState = data.goal_state;
    swapSelection = null;
    resetSolution(mode === 'both' ? 'Đã Random cả Initial & Goal.' : 'Đã Random Initial State.');
  } catch (err) {
    setToast(`Lỗi: ${err.message}`, 'err');
  }
}

async function openBenchmark() {
  compareModal.classList.remove('hidden');
  let actionCosts;
  try {
    actionCosts = getActionCosts();
  } catch (err) {
    benchmarkBody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:#fda4af;">${err.message}</td></tr>`;
    return;
  }

  const depthLim = getSafeDepthLimit();
  const beamK = getSafeBeamWidth();
  const subEl = document.getElementById('benchmarkSubtitle');
  if (subEl) {
    subEl.textContent = `Initial: [${initialState.join(' ')}] • Depth: ${depthLim} • k: ${beamK} • Cost: ${actionCosts.UP}/${actionCosts.DOWN}/${actionCosts.LEFT}/${actionCosts.RIGHT}`;
  }

  benchmarkBody.innerHTML = `<tr><td colspan="7" style="text-align:center;">Đang chạy so sánh...</td></tr>`;

  try {
    const reqVersion = benchmarkScope === 'all' ? 'all' : currentVersion;
    const res = await fetch('/api/benchmark', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        initial_state: initialState,
        goal_state: goalState,
        version: reqVersion,
        depth_limit: depthLim,
        beam_width: beamK,
        action_costs: actionCosts
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(extractApiError(data, 'Không thể chạy so sánh'));

    if (!data.solvable) {
      benchmarkBody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:#fda4af;">${data.message}</td></tr>`;
      return;
    }

    benchmarkBody.innerHTML = data.results.map(r => `
      <tr>
        <td><strong>${r.name}</strong></td>
        <td>${r.solved ? '<span class="tag-ok">Thành công</span>' : `<span class="tag-err">${r.message}</span>`}</td>
        <td class="mono">${formatNum(r.steps)}</td>
        <td class="mono">${formatNum(r.total_cost)}</td>
        <td class="mono">${r.expanded_nodes.toLocaleString()}</td>
        <td class="mono">${r.max_frontier.toLocaleString()}</td>
        <td class="mono">${Number(r.time_ms).toFixed(2)}</td>
      </tr>
    `).join('');
  } catch (err) {
    benchmarkBody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:#fda4af;">Lỗi: ${err.message}</td></tr>`;
  }
}

document.querySelectorAll('.ver-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.ver-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentVersion = btn.dataset.version;
    renderAlgorithmOptions();
    setToast(
      currentVersion === 'classic'
        ? 'Phiên bản: <strong>Nguyên mẫu</strong>'
        : 'Phiên bản: <strong>Nâng cấp</strong>'
    );
  });
});

document.getElementById('btnResetCosts').addEventListener('click', () => {
  costUpInput.value = DEFAULT_COSTS.UP;
  costDownInput.value = DEFAULT_COSTS.DOWN;
  costLeftInput.value = DEFAULT_COSTS.LEFT;
  costRightInput.value = DEFAULT_COSTS.RIGHT;
  setToast('Chi phí mặc định: UP/DOWN = 1, LEFT/RIGHT = 2.');
});

algoSelect.addEventListener('change', updateAlgoOptions);
btnRun.addEventListener('click', runAgent);
btnReload.addEventListener('click', () => {
  stopPlayback();
  currentStep = 0;
  renderBoard(initialState);
  updatePlaybackUI();
  highlightTrace();
  setToast('Đã Reload về Initial State.');
});

document.querySelectorAll('.seg-btn[data-mode]').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.seg-btn[data-mode]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    configMode = btn.dataset.mode;
    swapSelection = null;
    setupControls.classList.toggle('hidden', configMode !== 'setup');
    randomControls.classList.toggle('hidden', configMode !== 'random');
    syncStateViews();
  });
});

document.getElementById('btnApplySetup').addEventListener('click', () => {
  const initParsed = parseStateString(inputInitial.value);
  const goalParsed = parseStateString(inputGoal.value);
  if (!initParsed || !goalParsed) {
    setToast('Vui lòng nhập đúng 9 số từ 0 đến 8 không trùng nhau.', 'err');
    return;
  }
  initialState = initParsed;
  goalState = goalParsed;
  swapSelection = null;
  resetSolution('Đã áp dụng trạng thái mới.');
});

document.getElementById('btnRandomInitial').addEventListener('click', () => requestRandom('initial_only'));
document.getElementById('btnRandomBoth').addEventListener('click', () => requestRandom('both'));
document.getElementById('btnResetGoalStd').addEventListener('click', () => {
  goalState = [...DEFAULT_GOAL];
  resetSolution('Đã đưa Goal về chuẩn (1 → 8).');
});

btnPrev.addEventListener('click', () => { stopPlayback(); goToStep(currentStep - 1); });
btnNext.addEventListener('click', () => { stopPlayback(); goToStep(currentStep + 1); });
btnPlayPause.addEventListener('click', () => { playTimer ? stopPlayback() : startPlayback(); });
stepSlider.addEventListener('input', e => { stopPlayback(); goToStep(Number(e.target.value)); });
speedSelect.addEventListener('change', () => { if (playTimer) startPlayback(); });

document.getElementById('btnOpenCompare').addEventListener('click', openBenchmark);
document.getElementById('btnCloseCompare').addEventListener('click', () => compareModal.classList.add('hidden'));
compareModal.addEventListener('click', e => { if (e.target === compareModal) compareModal.classList.add('hidden'); });

document.querySelectorAll('.bm-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.bm-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    benchmarkScope = btn.dataset.scope;
    openBenchmark();
  });
});

// Dùng requestAnimationFrame thay vì setInterval để đồng bộ với tần số quét màn hình và tự tạm dừng khi đổi tab
function initStarfield() {
  const canvas = document.getElementById('starfield');
  const ctx = canvas.getContext('2d');
  let w = 0, h = 0;

  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  }
  resize();
  window.addEventListener('resize', resize);

  const colors = ['255,255,255', '196,181,253', '244,114,182', '103,232,249'];
  const motes = Array.from({ length: 50 }, (_, i) => ({
    x: Math.random() * w,
    y: Math.random() * h,
    r: 0.7 + Math.random() * 1.9,
    vy: 0.12 + Math.random() * 0.28,
    vx: (Math.random() - 0.5) * 0.14,
    phase: Math.random() * Math.PI * 2,
    color: colors[i % colors.length]
  }));

  function tick(t) {
    ctx.clearRect(0, 0, w, h);
    for (const m of motes) {
      m.y -= m.vy;
      m.x += m.vx;
      if (m.y < -10) { m.y = h + 10; m.x = Math.random() * w; }
      if (m.x < -10) m.x = w + 10;
      if (m.x > w + 10) m.x = -10;
      const alpha = 0.22 + 0.55 * (0.5 + 0.5 * Math.sin(t * 0.0016 + m.phase));
      ctx.beginPath();
      ctx.arc(m.x, m.y, m.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${m.color}, ${alpha.toFixed(3)})`;
      ctx.shadowBlur = 10;
      ctx.shadowColor = `rgba(${m.color}, 0.7)`;
      ctx.fill();
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

function init3DTilt() {
  const stage = document.querySelector('.center-stage');
  const pedestal = document.getElementById('boardPedestal');

  stage.addEventListener('mousemove', (e) => {
    const rect = pedestal.getBoundingClientRect();
    const dx = Math.max(-1, Math.min(1, (e.clientX - (rect.left + rect.width / 2)) / (rect.width * 0.9)));
    const dy = Math.max(-1, Math.min(1, (e.clientY - (rect.top + rect.height / 2)) / (rect.height * 0.9)));
    pedestal.style.transform = `rotateX(${(9 - dy * 7).toFixed(2)}deg) rotateY(${(dx * 7).toFixed(2)}deg)`;
  });

  stage.addEventListener('mouseleave', () => {
    pedestal.style.transform = 'rotateX(9deg) rotateY(0deg)';
  });
}

async function boot() {
  initStarfield();
  init3DTilt();
  initBoardDOM();
  renderBoard(initialState);
  syncStateViews();
  updatePlaybackUI();
  await loadAlgorithms();
}

boot();
