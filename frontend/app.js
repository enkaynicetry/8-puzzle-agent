const DEFAULT_INITIAL = [2, 3, 6, 1, 5, 8, 4, 7, 0];
const DEFAULT_GOAL = [1, 2, 3, 4, 5, 6, 7, 8, 0];
const DEFAULT_COSTS = { UP: 1, DOWN: 1, LEFT: 2, RIGHT: 2 };
const DEFAULT_PARTIAL_PERCEPT = [1, 2, 3, 4, 5, 6, '?', '?', '?'];
const MAX_BELIEF_CARDS = 6;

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
let solutionBeliefStates = [];
let previewBeliefBoards = [];
let totalSolutionSteps = 0;
let isPathTruncated = false;
let currentStep = 0;
let playTimer = null;
let isPlaying = false;
let beliefAnimToken = 0;
let beliefTimers = [];
let beliefCardEls = [];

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
const beliefField = document.getElementById('beliefField');
const beliefInput = document.getElementById('beliefInput');
const boardScene = document.getElementById('boardScene');
const beliefStage = document.getElementById('beliefStage');
const beliefBanner = document.getElementById('beliefBanner');
const beliefBoardsGrid = document.getElementById('beliefBoardsGrid');
const beliefOverflow = document.getElementById('beliefOverflow');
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

function isBeliefMode() {
  const current = algorithms.find(a => a.id === algoSelect.value);
  return Boolean(current && current.needs_belief_percept);
}

function parsePartialPerceptInput() {
  const tokens = beliefInput.value.trim().split(/[\s,]+/).filter(Boolean);
  if (tokens.length !== 9) {
    throw new Error('Quan sát ban đầu phải có đúng 9 ô (số 0-8 hoặc dấu ?).');
  }
  const parsed = [];
  const seen = new Set();
  let hiddenCount = 0;
  for (const tok of tokens) {
    if (tok === '?') {
      hiddenCount++;
      parsed.push('?');
    } else {
      const n = Number(tok);
      if (!Number.isInteger(n) || n < 0 || n > 8) {
        throw new Error(`Giá trị không hợp lệ: "${tok}". Chỉ chấp nhận 0-8 hoặc "?".`);
      }
      if (seen.has(n)) throw new Error(`Số ${n} bị lặp lại trong quan sát ban đầu.`);
      seen.add(n);
      parsed.push(n);
    }
  }
  if (hiddenCount > 4) {
    throw new Error('Tối đa 4 ô bị che (?) để tránh bùng nổ tổ hợp trên trình duyệt.');
  }
  return parsed;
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
  const belief = Boolean(current && current.needs_belief_percept);
  depthField.classList.toggle('hidden', !(current && current.needs_depth_limit));
  costField.classList.toggle('hidden', !(current && current.needs_action_costs));
  beamField.classList.toggle('hidden', !(current && current.needs_beam_width));
  beliefField.classList.toggle('hidden', !belief);
  boardScene.classList.toggle('hidden', belief);
  beliefStage.classList.toggle('hidden', !belief);

  stopPlayback();
  if (belief) {
    solutionStates = [];
    solutionMoves = [];
    solutionBeliefStates = [];
    currentStep = 0;
    updatePlaybackUI();
    renderTrace();
    fetchBeliefPreview();
  } else {
    solutionBeliefStates = [];
    syncStateViews();
    renderBoard(initialState);
  }
}

function scheduleBeliefTimer(fn, delay, token) {
  const id = setTimeout(() => {
    beliefTimers = beliefTimers.filter(t => t !== id);
    if (token !== beliefAnimToken) return;
    fn();
  }, delay);
  beliefTimers.push(id);
}

function cancelBeliefAnimation() {
  beliefAnimToken++;
  for (const id of beliefTimers) clearTimeout(id);
  beliefTimers = [];
  beliefBoardsGrid.dataset.animating = '0';
}

function applyPhysicalMove(board, action) {
  const z = board.indexOf(0);
  const r = Math.floor(z / 3), c = z % 3;
  let nr = r, nc = c;
  if (action === 'UP') nr--;
  else if (action === 'DOWN') nr++;
  else if (action === 'LEFT') nc--;
  else if (action === 'RIGHT') nc++;
  if (nr < 0 || nr > 2 || nc < 0 || nc > 2) {
    return { board: board.slice(), moved: false, movedTile: null };
  }
  const next = board.slice();
  const targetIdx = nr * 3 + nc;
  const movedTile = next[targetIdx];
  next[z] = movedTile;
  next[targetIdx] = 0;
  return { board: next, moved: true, movedTile };
}

function setBeliefBanner(text, mode = '') {
  beliefBanner.textContent = text;
  beliefBanner.className = `belief-banner${mode ? ` ${mode}` : ''}`;
}

function updateBeliefCardTiles(card, board, movedTile = null) {
  const isGoal = board.every((v, i) => v === goalState[i]);
  card.classList.toggle('is-goal', isGoal);
  for (let idx = 0; idx < 9; idx++) {
    const v = board[idx];
    if (v === 0) continue;
    const r = Math.floor(idx / 3), c = idx % 3;
    const tile = card._tileMap[v];
    tile.style.transform = `translate3d(calc(${c} * (100% + 5px)), calc(${r} * (100% + 5px)), 0)`;
    tile.classList.toggle('correct', goalState[idx] === v);
    tile.classList.toggle('just-moved', movedTile === v);
  }
  return isGoal;
}

function createBeliefCardElement(board, idx) {
  const card = document.createElement('div');
  card.className = 'belief-card';

  const head = document.createElement('div');
  head.className = 'belief-card-head';
  const labelEl = document.createElement('span');
  const statusEl = document.createElement('span');
  statusEl.className = 'belief-status';
  head.append(labelEl, statusEl);
  card.appendChild(head);

  const grid = document.createElement('div');
  grid.className = 'belief-3d-grid';

  for (let i = 0; i < 9; i++) {
    const r = Math.floor(i / 3), c = i % 3;
    const slot = document.createElement('div');
    slot.className = 'belief-slot';
    slot.style.left = `calc(${c} * ((100% - 10px) / 3 + 5px))`;
    slot.style.top = `calc(${r} * ((100% - 10px) / 3 + 5px))`;
    grid.appendChild(slot);
  }

  const tileMap = {};
  for (let v = 1; v <= 8; v++) {
    const tile = document.createElement('div');
    tile.className = 'belief-tile';
    tile.textContent = v;
    grid.appendChild(tile);
    tileMap[v] = tile;
  }
  card.appendChild(grid);

  card._tileMap = tileMap;
  card._labelEl = labelEl;
  card._statusEl = statusEl;

  const isGoal = updateBeliefCardTiles(card, board);
  labelEl.textContent = isGoal ? '★ Đích' : `Bản đồ #${idx + 1}`;
  statusEl.textContent = isGoal
    ? '100%'
    : `${board.filter((v, i) => v !== 0 && goalState[i] === v).length}/8`;
  return card;
}

function renderBeliefStage(boards, stepIdx = 0, options = {}) {
  const { mergedKeys = null } = options;
  const list = Array.isArray(boards) ? boards : [];
  const visible = list.slice(0, MAX_BELIEF_CARDS);
  const converged = list.length === 1 && list[0].every((v, i) => v === goalState[i]);
  const arrow = { UP: '↑', DOWN: '↓', LEFT: '←', RIGHT: '→' };

  let bannerText;
  if (converged) {
    bannerText = stepIdx > 0
      ? `✦ Bước ${stepIdx} • Hội tụ tại Đích (1 bản đồ)`
      : '✦ Đã ở Đích (1 bản đồ)';
  } else if (stepIdx > 0 && solutionMoves[stepIdx - 1]) {
    const mv = solutionMoves[stepIdx - 1].move;
    bannerText = `Bước ${stepIdx} (${arrow[mv]} ${mv}) • Còn ${list.length} bản đồ khả dĩ`;
  } else {
    bannerText = `✦ Belief State • ${list.length} bản đồ khả dĩ`;
  }
  setBeliefBanner(bannerText, converged ? 'converged' : '');

  beliefBoardsGrid.dataset.count = String(Math.min(visible.length, MAX_BELIEF_CARDS));
  beliefBoardsGrid.dataset.renderedStep = String(stepIdx);
  beliefBoardsGrid.dataset.animating = '0';
  beliefBoardsGrid.innerHTML = '';
  beliefCardEls = [];

  if (!visible.length) {
    beliefBoardsGrid.innerHTML = `<div class="tiny-note">Không có trạng thái khả dĩ hợp lệ.</div>`;
    beliefOverflow.classList.add('hidden');
    return;
  }

  visible.forEach((board, idx) => {
    const card = createBeliefCardElement(board, idx);
    if (mergedKeys && mergedKeys.has(board.join(','))) {
      card.classList.add('card-merged');
      card._statusEl.textContent = '✦ đã gộp';
      card._statusEl.className = 'belief-status tag-keep';
    }
    beliefBoardsGrid.appendChild(card);
    beliefCardEls.push(card);
  });

  const extra = list.length - visible.length;
  if (extra > 0) {
    beliefOverflow.textContent = `+${extra} bản đồ khả dĩ khác trong Belief State`;
    beliefOverflow.classList.remove('hidden');
  } else {
    beliefOverflow.classList.add('hidden');
  }
}

function animateBeliefStep(prevBoards, nextBoards, action, stepIdx, onComplete = null) {
  cancelBeliefAnimation();
  const token = beliefAnimToken;
  const arrow = { UP: '↑', DOWN: '↓', LEFT: '←', RIGHT: '→' };
  const scale = Number(speedSelect.value) / 320;
  const dupRevealMs = Math.max(120, Math.round(280 * Math.min(1.2, scale)));
  const phase1HoldMs = Math.max(260, Math.round(920 * scale));
  const mergeGlideMs = Math.max(170, Math.round(480 * scale));
  const settlePauseMs = Math.max(100, Math.round(300 * scale));

  // Đảm bảo sân khấu đang hiển thị đúng tập bản đồ của bước trước (prevStep) để trượt trực tiếp trên từng thẻ
  const expectedVisible = Math.min(prevBoards.length, MAX_BELIEF_CARDS);
  if (
    beliefCardEls.length !== expectedVisible ||
    beliefBoardsGrid.dataset.renderedStep !== String(stepIdx - 1)
  ) {
    renderBeliefStage(prevBoards, stepIdx - 1);
    void beliefBoardsGrid.offsetWidth;
  }
  beliefBoardsGrid.dataset.animating = '1';

  const visiblePrev = prevBoards.slice(0, MAX_BELIEF_CARDS);
  const movedVisible = visiblePrev.map(b => applyPhysicalMove(b, action));

  // Gom nhóm các bản đồ giống nhau sau khi thực hiện hành động (pha 1) để biết thẻ nào gộp vào thẻ nào (pha 2)
  const firstByKey = new Map();
  const groupSizes = new Map();
  const dupTargets = new Map();
  const mergedKeys = new Set();

  movedVisible.forEach((item, idx) => {
    const key = item.board.join(',');
    groupSizes.set(key, (groupSizes.get(key) || 0) + 1);
    if (!firstByKey.has(key)) {
      firstByKey.set(key, idx);
    } else {
      dupTargets.set(idx, firstByKey.get(key));
      mergedKeys.add(key);
    }
  });

  const totalReduced = Math.max(0, prevBoards.length - nextBoards.length);
  const hasVisibleMerges = dupTargets.size > 0;

  // PHA 1: Thực hiện hành động trên từng bản đồ nhỏ trước
  setBeliefBanner(
    totalReduced > 0
      ? `Bước ${stepIdx} (${arrow[action]} ${action}) • Pha 1: Trượt từng bản đồ → phát hiện ${totalReduced} trùng`
      : `Bước ${stepIdx} (${arrow[action]} ${action}) • Trượt đồng loạt trên ${prevBoards.length} bản đồ`,
    'phase-action'
  );

  requestAnimationFrame(() => {
    if (token !== beliefAnimToken) return;
    movedVisible.forEach((item, idx) => {
      const card = beliefCardEls[idx];
      if (!card) return;
      card.classList.remove('card-merged', 'card-dup', 'card-bump');
      updateBeliefCardTiles(card, item.board, item.movedTile);
      if (item.moved) {
        card._statusEl.textContent = `${arrow[action]} trượt`;
        card._statusEl.className = 'belief-status tag-slide';
      } else {
        card.classList.add('card-bump');
        card._statusEl.textContent = '⛔ tường';
        card._statusEl.className = 'belief-status tag-bump';
      }
    });
  });

  // Sau khi các ô trượt xong, đánh dấu rõ những bản đồ nào vừa trở nên giống hệt nhau
  if (hasVisibleMerges) {
    scheduleBeliefTimer(() => {
      movedVisible.forEach((item, idx) => {
        const card = beliefCardEls[idx];
        if (!card) return;
        const key = item.board.join(',');
        if (!mergedKeys.has(key)) return;
        card.classList.remove('card-bump');
        card.classList.add('card-dup');
        if (dupTargets.has(idx)) {
          const targetIdx = dupTargets.get(idx);
          card._statusEl.textContent = `≡ trùng #${targetIdx + 1}`;
          card._statusEl.className = 'belief-status tag-dup';
        } else {
          card._statusEl.textContent = `✦ giữ (×${groupSizes.get(key)})`;
          card._statusEl.className = 'belief-status tag-keep';
        }
      });
    }, dupRevealMs, token);
  }

  // PHA 2: Nếu có bản đồ trùng thì trượt gộp vào bản đồ đại diện rồi thu gọn lưới
  scheduleBeliefTimer(() => {
    if (!hasVisibleMerges && totalReduced === 0) {
      renderBeliefStage(nextBoards, stepIdx);
      if (onComplete) scheduleBeliefTimer(onComplete, settlePauseMs, token);
      return;
    }

    setBeliefBanner(
      `Bước ${stepIdx} (${arrow[action]} ${action}) • Pha 2: Gộp bản đồ trùng (${prevBoards.length} → ${nextBoards.length})`,
      'phase-merge'
    );

    if (hasVisibleMerges) {
      const rects = beliefCardEls.map(c => c.getBoundingClientRect());
      dupTargets.forEach((targetIdx, dupIdx) => {
        const dupCard = beliefCardEls[dupIdx];
        const targetCard = beliefCardEls[targetIdx];
        if (!dupCard || !targetCard) return;
        const rDup = rects[dupIdx];
        const rTarget = rects[targetIdx];
        const dx = (rTarget.left + rTarget.width / 2) - (rDup.left + rDup.width / 2);
        const dy = (rTarget.top + rTarget.height / 2) - (rDup.top + rDup.height / 2);
        dupCard.classList.add('card-merging-out');
        dupCard.style.transform = `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0) scale(0.72)`;
        dupCard.style.opacity = '0';
        targetCard.classList.remove('card-dup');
        targetCard.classList.add('card-merged');
      });
    }

    scheduleBeliefTimer(() => {
      renderBeliefStage(nextBoards, stepIdx, { mergedKeys });
      if (onComplete) scheduleBeliefTimer(onComplete, settlePauseMs, token);
    }, hasVisibleMerges ? mergeGlideMs : Math.round(mergeGlideMs * 0.5), token);
  }, hasVisibleMerges || totalReduced > 0 ? phase1HoldMs : Math.round(phase1HoldMs * 0.6), token);
}

async function fetchBeliefPreview() {
  let percept;
  try {
    percept = parsePartialPerceptInput();
  } catch (err) {
    previewBeliefBoards = [];
    renderBeliefStage([], 0);
    setToast(`⚠ ${err.message}`, 'err');
    return;
  }

  try {
    const res = await fetch('/api/belief-preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ partial_percept: percept, goal_state: goalState })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(extractApiError(data, 'Không thể tạo Belief State'));

    previewBeliefBoards = data.boards || [];
    renderBeliefStage(previewBeliefBoards, 0);
    if (isBeliefMode()) {
      const ok = previewBeliefBoards.length > 0;
      solvablePill.className = `pill ${ok ? 'pill-ok' : 'pill-bad'}`;
      solvableText.textContent = ok
        ? `Belief: ${previewBeliefBoards.length} khả năng`
        : 'Belief rỗng (vô nghiệm)';
    }
  } catch (err) {
    setToast(`⚠ ${err.message}`, 'err');
  }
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
  solutionBeliefStates = [];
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
  if (isBeliefMode()) fetchBeliefPreview();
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
  btnPlayPause.textContent = isPlaying ? '⏸' : '▶';
}

function goToStep(step, options = {}) {
  const { animate = false, onComplete = null } = options;
  if (!solutionStates.length) return;
  const prevStep = currentStep;
  currentStep = Math.max(0, Math.min(step, solutionStates.length - 1));
  updatePlaybackUI();
  highlightTrace();

  if (solutionBeliefStates.length > 0) {
    if (animate && currentStep === prevStep + 1 && solutionMoves[currentStep - 1]) {
      animateBeliefStep(
        solutionBeliefStates[prevStep],
        solutionBeliefStates[currentStep],
        solutionMoves[currentStep - 1].move,
        currentStep,
        onComplete
      );
    } else {
      cancelBeliefAnimation();
      renderBeliefStage(solutionBeliefStates[currentStep], currentStep);
      if (onComplete) onComplete();
    }
  } else {
    renderBoard(solutionStates[currentStep]);
    if (onComplete) onComplete();
  }
}

function startPlayback() {
  if (solutionStates.length <= 1) return;
  if (currentStep >= solutionStates.length - 1) goToStep(0, { animate: false });
  // Luôn dọn timer/animation cũ trước khi phát mới để tránh chạy chồng 2 chuỗi diễn hoạt song song
  stopPlayback();
  isPlaying = true;
  updatePlaybackUI();

  if (solutionBeliefStates.length > 0) {
    const advanceBeliefPlayback = () => {
      if (!isPlaying) return;
      if (currentStep >= solutionStates.length - 1) {
        stopPlayback();
        return;
      }
      goToStep(currentStep + 1, {
        animate: true,
        onComplete: () => {
          if (isPlaying) advanceBeliefPlayback();
        }
      });
    };
    const scale = Number(speedSelect.value) / 320;
    const initDelay = currentStep === 0 ? Math.max(180, Math.round(450 * scale)) : 0;
    scheduleBeliefTimer(advanceBeliefPlayback, initDelay, beliefAnimToken);
    return;
  }

  playTimer = setInterval(() => {
    if (currentStep < solutionStates.length - 1) goToStep(currentStep + 1);
    else stopPlayback();
  }, Number(speedSelect.value));
}

function stopPlayback() {
  isPlaying = false;
  cancelBeliefAnimation();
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
      const tileTag = m.tile != null ? ` (${m.tile})` : '';
      const costTag = m.cost != null ? ` +${m.cost}` : '';
      return `<button class="move-chip" data-step="${i + 1}">#${i + 1} ${arrow[m.move]}${tileTag}${costTag}</button>`;
    })
    .join('');

  traceList.querySelectorAll('.move-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      stopPlayback();
      const target = Number(btn.dataset.step);
      goToStep(target, { animate: target === currentStep + 1 });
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
  const belief = isBeliefMode();
  if (!belief) renderBoard(initialState);

  let actionCosts;
  let partialPercept = DEFAULT_PARTIAL_PERCEPT;
  try {
    actionCosts = getActionCosts();
    if (belief) partialPercept = parsePartialPerceptInput();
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
        action_costs: actionCosts,
        partial_percept: partialPercept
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
    solutionBeliefStates = data.belief_states || [];
    totalSolutionSteps = data.steps || 0;
    isPathTruncated = Boolean(data.path_truncated);
    currentStep = 0;
    if (solutionBeliefStates.length > 0) {
      previewBeliefBoards = solutionBeliefStates[0];
      renderBeliefStage(solutionBeliefStates[0], 0);
    }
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
  let partialPercept = DEFAULT_PARTIAL_PERCEPT;
  try {
    partialPercept = parsePartialPerceptInput();
  } catch (_) {}

  const subEl = document.getElementById('benchmarkSubtitle');
  if (subEl) {
    subEl.textContent = `Initial: [${initialState.join(' ')}] • Depth: ${depthLim} • k: ${beamK} • Belief: [${partialPercept.join(' ')}]`;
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
        action_costs: actionCosts,
        partial_percept: partialPercept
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
  if (isBeliefMode()) {
    renderBeliefStage(solutionBeliefStates[0] || previewBeliefBoards, 0);
    setToast('Đã Reload về Belief State ban đầu.');
  } else {
    renderBoard(initialState);
    setToast('Đã Reload về Initial State.');
  }
  updatePlaybackUI();
  highlightTrace();
});

document.getElementById('btnApplyBelief').addEventListener('click', () => {
  stopPlayback();
  solutionStates = [];
  solutionMoves = [];
  solutionBeliefStates = [];
  currentStep = 0;
  updatePlaybackUI();
  renderTrace();
  fetchBeliefPreview();
});

beliefInput.addEventListener('keydown', e => {
  if (e.key === 'Enter') document.getElementById('btnApplyBelief').click();
});

document.querySelectorAll('.belief-preset').forEach(btn => {
  btn.addEventListener('click', () => {
    beliefInput.value = btn.dataset.percept;
    document.getElementById('btnApplyBelief').click();
  });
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

btnPrev.addEventListener('click', () => { stopPlayback(); goToStep(currentStep - 1, { animate: false }); });
btnNext.addEventListener('click', () => { stopPlayback(); goToStep(currentStep + 1, { animate: true }); });
btnPlayPause.addEventListener('click', () => { isPlaying ? stopPlayback() : startPlayback(); });
stepSlider.addEventListener('input', e => { stopPlayback(); goToStep(Number(e.target.value), { animate: false }); });
speedSelect.addEventListener('change', () => { if (isPlaying) startPlayback(); });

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
    if (rect.width === 0 || rect.height === 0) return;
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
