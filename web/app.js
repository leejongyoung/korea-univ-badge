'use strict';

const $ = selector => document.querySelector(selector);
const catalog = JSON.parse($('#catalog').textContent);
const compact = matchMedia('(max-width: 800px)');
const search = $('#search');
const group = $('#group');
const region = $('#region');
const sort = $('#sort');
const list = $('#results');
const editor = $('#editor');
const dialog = $('#badge-settings');
const compareScreen = $('#compare-screen');
const compareStage = $('#compare-stage');
const style = $('#style');
const version = $('#version');
const searchVersion = $('#search-version');
const selects = [group, region, sort, style, version];
const preview = $('#preview');
const download = $('#download');
const failure = $('#failure');
const loading = $('#loading');
let asset;
const code = $('#code');
const feedback = $('#feedback');
const pageSize = 12;
const params = new URLSearchParams(location.search);
const formats = Array.from(document.querySelectorAll('[data-format]'));
const colorNames = { brand: '학교 기본색', blue: '블루', navy: '네이비', black: '블랙', green: '그린', red: '레드', gray: '그레이' };
let color = Object.hasOwn(catalog.colors, params.get('color')) ? params.get('color') : catalog.defaultColor;
let format = formats.find(b => b.dataset.format === params.get('format'))?.dataset.format || 'markdown';
let items;
let selected;
let matches;
let copyTimer;

function normalize(value) {
  return value.normalize('NFC').toLowerCase();
}

const ranks = new Map(catalog.featured.map((id, i) => [id, i]));
for (const item of catalog.items) {
  item.search = normalize([item.name, item.id, item.short, item.abbr, item.en, item.kind,
    item.region, item.group, item.symbol].join(' '));
  item.rank = ranks.get(item.id) ?? ranks.size;
}

const diffButtons = document.querySelectorAll('[data-diff]');
const diffList = $('#diff-list');
const diffSelected = $('#diff-selected');
const preferredFiles = new Map();
const splitPositions = new Map();
const zoomViews = new Map();
const diffFrom = $('#diff-from');
const diffTo = $('#diff-to');
const diffSwap = $('#diff-swap');
const diffReset = $('#diff-reset');
const refs = ['main', ...catalog.versions];
for (const ref of refs) {
  diffFrom.add(new Option(ref, ref));
  diffTo.add(new Option(ref, ref));
}
let comparison;

function previousRef(ref) {
  return refs[refs.indexOf(ref) + 1] || '';
}

function compareBadges(from, to) {
  const diff = { added: [], changed: [], removed: [] };
  if (from === to) return diff;
  if (!from) return { ...diff, added: catalog.indexes[to] };
  const before = new Map();
  for (const index of catalog.indexes[from]) before.set(catalog.items[index].id, index);
  for (const after of catalog.indexes[to]) {
    const id = catalog.items[after].id;
    const index = before.get(id);
    if (index === undefined) {
      diff.added.push(after);
      continue;
    }
    before.delete(id);
    // Equal search records share an index. Compare SVGs independently of metadata.
    const left = catalog.svgRevisions[from][id];
    const right = catalog.svgRevisions[to][id];
    if (index === after && !left && !right) continue;
    const files = [...new Set([...Object.keys(left || {}), ...Object.keys(right || {})])]
      .filter(file => left?.[file] !== right?.[file]).sort();
    // Skip legacy spellings when the same image is available by its regular name.
    const variants = files.filter(file => !/-(abbr|agency|univ)\.svg$/.test(file)
      || !files.includes(file.replace(/-(abbr|agency|univ)\.svg$/, '.svg')));
    if (index !== after || variants.length) diff.changed.push({ before: index, after, files: variants });
  }
  diff.removed = Array.from(before.values());
  return diff;
}

function badgeLink(item, ref, peer = item) {
  const link = document.createElement('a');
  const query = new URLSearchParams({ q: item.id, id: item.id });
  if (ref !== 'main') query.set('version', ref);
  link.href = `?${query}`;
  if (item.name === peer.name) link.textContent = item.name;
  else markDifference(link, item.name, peer.name);
  link.append(` · ${item.id}`);
  link.setAttribute('aria-label', `${link.textContent} (${ref})`);
  return link;
}

const infoLabels = { short: '약칭', en: '영문명', abbr: '영문 약칭', kind: '유형', group: '분류',
  region: '지역', symbol: '심벌', note: '안내', brand: '기본색' };

function pairImage(item, ref, file, comparePixels) {
  const frame = document.createElement('div');
  frame.className = 'preview';
  if (catalog.svgRevisions[ref][item.id]?.[file] === null) {
    frame.textContent = '이 버전에 없음';
    return frame;
  }
  const link = document.createElement('a');
  const path = `${item.id}/${encodeURIComponent(file)}`;
  // Compatibility filenames are available in Git, not in the Pages preview folder.
  link.href = /-(abbr|agency|univ)\.svg$/.test(file) ? rawURL(path, ref) : assetURL(path, ref);
  link.target = '_blank';
  link.rel = 'noopener';
  const image = document.createElement('img');
  image.loading = 'lazy';
  if (comparePixels && link.origin !== location.origin) image.crossOrigin = 'anonymous';
  image.alt = `${item.name} · ${ref} · ${file} 원본 열기 (새 탭)`;
  image.onerror = () => { frame.textContent = '이미지 로드 실패'; };
  image.src = link.href;
  link.append(image);
  frame.append(link);
  return frame;
}

function markDifference(node, value, other) {
  const text = Array.from(value);
  const peer = Array.from(other);
  const limit = Math.min(text.length, peer.length);
  let start = 0;
  let end = 0;
  while (start < limit && text[start] === peer[start]) start++;
  while (end < limit - start && text.at(-1 - end) === peer.at(-1 - end)) end++;
  const stop = text.length - end;
  node.append(text.slice(0, start).join(''));
  if (start < stop) {
    const mark = document.createElement('mark');
    mark.textContent = text.slice(start, stop).join('');
    node.append(mark);
  }
  node.append(text.slice(stop).join(''));
}

function differenceMap(before, after) {
  // Use a shared origin and scale. Stretching both to the same box hides size changes.
  const width = Math.max(before.naturalWidth, after.naturalWidth);
  const height = Math.max(before.naturalHeight, after.naturalHeight);
  const scale = Math.min(4, 1200 / width, 240 / height);
  const canvas = document.createElement('canvas');
  const w = Math.ceil(width * scale);
  const h = Math.ceil(height * scale);
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  if (!ctx) throw new DOMException('Canvas unavailable', 'NotSupportedError');
  const raster = image => {
    ctx.drawImage(image, 0, 0, image.naturalWidth * scale, image.naturalHeight * scale);
    return ctx.getImageData(0, 0, w, h);
  };
  const left = new Uint32Array(raster(before).data.buffer);
  ctx.clearRect(0, 0, w, h);
  const result = raster(after);
  const pixels = result.data;
  const right = new Uint32Array(pixels.buffer);
  let regions = 0;
  for (let i = 0; i < right.length; i++) {
    const p = i * 4;
    if (left[i] !== right[i]) {
      const x = i % w;
      regions |= 1 << Math.floor(3 * x / w);
      const stripe = (x + Math.floor(i / w)) % 16 < 5;
      pixels[p] = stripe ? 255 : 188;
      pixels[p + 1] = stripe ? 184 : 15;
      pixels[p + 2] = stripe ? 205 : 74;
      pixels[p + 3] = 255;
    } else if (pixels[p + 3]) {
      const gray = 112 + (pixels[p] + 2 * pixels[p + 1] + pixels[p + 2]) / 9;
      pixels[p] = pixels[p + 1] = pixels[p + 2] = gray;
    }
  }
  if (!regions) return null;
  ctx.putImageData(result, 0, 0);
  const parts = ['왼쪽', '가운데', '오른쪽'].filter((_, i) => regions & (1 << i));
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', `배지에서 달라진 영역: ${parts.join(', ')}`);
  return canvas;
}

function enableZoom(grid, item, file) {
  const controls = grid.querySelector('.pair-zoom');
  const levels = controls.querySelectorAll('button');
  const pan = controls.querySelector('input');
  const view = zoomViews.get(item.id) || { scale: 1, position: 50 };
  controls.setAttribute('aria-label', `${item.name} ${file} 확대 비교`);
  controls.hidden = false;

  // Pan across the excess width of each viewport, not the slider's dividing line.
  function move() {
    view.position = pan.valueAsNumber;
    grid.style.setProperty('--offset', `${(1 - view.scale) * view.position}%`);
  }
  function zoom(scale) {
    view.scale = scale;
    if (scale === 1) {
      zoomViews.delete(item.id);
      view.position = 50;
    } else {
      zoomViews.set(item.id, view);
    }
    grid.style.setProperty('--zoom', scale);
    for (const button of levels) button.setAttribute('aria-pressed', Number(button.value) === scale);
    pan.parentElement.hidden = scale === 1;
    pan.value = view.position;
    move();
  }
  for (const button of levels) button.addEventListener('click', () => zoom(Number(button.value)));
  pan.addEventListener('input', move);
  zoom(view.scale);
}

const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
let playingBlink = null;

function pauseBlinkIn(container) {
  if (playingBlink && container.contains(playingBlink.grid)) playingBlink.pause();
}

reducedMotion.addEventListener('change', () => {
  if (reducedMotion.matches) playingBlink?.pause();
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) playingBlink?.pause();
});
$('#changes').addEventListener('toggle', event => {
  if (!event.target.open) pauseBlinkIn(event.target);
});

function enableComparisonModes(grid, item, file) {
  const slider = grid.querySelector('.slide-mode');
  const blink = grid.querySelector('.blink-mode');
  const controls = grid.querySelector('.blink-controls');
  const playback = controls.querySelector('.blink-play');
  const interval = controls.querySelector('select');
  const media = grid.querySelector('.pair-media');
  const wipe = media.querySelector('.wipe');
  const range = wipe.querySelector('input');
  const [left, right] = grid.querySelectorAll('.pair-labels b');
  const frames = media.querySelectorAll('.preview');
  range.setAttribute('aria-label', `${item.name} ${file} 비교 경계`);
  function move() {
    const position = range.valueAsNumber;
    splitPositions.set(item.id, position);
    media.style.setProperty('--split', `${position}%`);
    range.setAttribute('aria-valuetext', `${left.textContent} ${position}%, ${right.textContent} ${100 - position}%`);
  }
  function showFrame(target) {
    frames[0].hidden = target;
    frames[1].hidden = !target;
    left.setAttribute('aria-current', !target);
    right.setAttribute('aria-current', target);
  }
  function flip() {
    showFrame(frames[1].hidden);
  }
  function play() {
    // Only one badge should alternate, even in a long list of changes.
    playingBlink?.pause();
    const timer = setInterval(flip, Number(interval.value));
    playback.textContent = '일시정지';
    playingBlink = { grid, pause() {
      clearInterval(timer);
      playback.textContent = '재생';
      playingBlink = null;
    } };
  }
  function setMode(mode) {
    pauseBlinkIn(grid);
    const sliding = mode === 'slide';
    const blinking = mode === 'blink';
    slider.textContent = sliding ? '나란히 보기' : '슬라이더 비교';
    blink.textContent = blinking ? '나란히 보기' : '깜빡임 비교';
    media.classList.toggle('sliding', sliding);
    media.classList.toggle('blinking', blinking);
    for (const frame of frames) {
      frame.inert = sliding || blinking;
      frame.hidden = false;
    }
    wipe.hidden = !sliding;
    controls.hidden = !blinking;
    if (sliding) move();
    else splitPositions.delete(item.id);
    if (blinking) {
      showFrame(false);
      if (!reducedMotion.matches) play();
    } else {
      left.removeAttribute('aria-current');
      right.removeAttribute('aria-current');
    }
  }
  slider.disabled = blink.disabled = false;
  slider.addEventListener('click', () => setMode(wipe.hidden ? 'slide' : 'side'));
  blink.addEventListener('click', () => setMode(controls.hidden ? 'blink' : 'side'));
  playback.addEventListener('click', () => {
    if (playingBlink?.grid === grid) playingBlink.pause();
    else play();
  });
  controls.querySelector('.blink-step').addEventListener('click', () => {
    pauseBlinkIn(grid);
    flip();
  });
  interval.addEventListener('change', () => {
    if (playingBlink?.grid === grid) play();
  });
  range.addEventListener('input', move);
  if (splitPositions.has(item.id)) {
    range.value = splitPositions.get(item.id);
    setMode('slide');
  }
}

function prepareImages(grid, comparePixels, item, file) {
  const status = document.createElement('div');
  status.className = 'image-diff';
  status.setAttribute('role', 'status');
  const images = grid.querySelectorAll('img');
  grid.append(status);
  const unavailable = () => { status.textContent = '이미지를 비교할 수 없습니다.'; };
  if (images.length !== 2) return unavailable();
  status.textContent = '이미지 비교 중…';
  let loaded = 0;
  function ready() {
    if (++loaded !== 2 || !status.isConnected) return;
    // Use a common origin and scale for both SVGs, even if their sizes differ.
    const width = Math.max(images[0].naturalWidth, images[1].naturalWidth);
    const height = Math.max(images[0].naturalHeight, images[1].naturalHeight);
    grid.style.setProperty('--ratio', width / height);
    for (const image of images) {
      image.style.setProperty('--share', `${100 * image.naturalWidth / width}%`);
    }
    enableZoom(grid, item, file);
    enableComparisonModes(grid, item, file);
    let map;
    try {
      if (comparePixels) map = differenceMap(images[0], images[1]);
    } catch (error) {
      if (!['SecurityError', 'NotSupportedError'].includes(error.name)) throw error;
      return unavailable();
    }
    if (!map) {
      status.textContent = '눈에 보이는 이미지 차이가 없습니다.';
      return;
    }
    const caption = document.createElement('span');
    caption.textContent = '빗금: 달라진 부분';
    const viewport = document.createElement('div');
    viewport.className = 'diff-viewport';
    viewport.append(map);
    status.replaceChildren(caption, viewport);
  }
  for (const image of images) {
    image.addEventListener('load', ready, { once: true });
    image.addEventListener('error', unavailable, { once: true });
  }
}

function openComparison(grid, name) {
  if (playingBlink?.grid !== grid) playingBlink?.pause();
  const host = grid.parentElement;
  const content = $('#screen-content');
  const heading = host.querySelector('.pair-heading');
  // Keep the original list slot while the live controls and canvas are in the dialog.
  host.style.height = `${host.getBoundingClientRect().height}px`;
  if (heading) content.append(heading);
  content.append(grid);
  $('#compare-title').textContent = `${name} · 배지 비교`;
  compareScreen.addEventListener('close', () => {
    pauseBlinkIn(grid);
    host.append(...content.children);
    host.style.height = '';
    grid.querySelector('.open-comparison').focus();
  }, { once: true });
  compareScreen.showModal();
  content.scrollTop = 0;
  if (document.fullscreenEnabled && !document.fullscreenElement) {
    compareStage.requestFullscreen().catch(error => {
      // A denied request leaves the viewport-sized modal in place.
      if (error.name !== 'TypeError' && error.name !== 'NotAllowedError') throw error;
    });
  }
}

function closeComparison() {
  // The original button cannot receive focus until the browser exits fullscreen.
  if (document.fullscreenElement === compareStage) document.exitFullscreen();
  else compareScreen.close();
}

$('#exit-comparison').addEventListener('click', closeComparison);
compareScreen.addEventListener('cancel', event => {
  event.preventDefault();
  closeComparison();
});
compareStage.addEventListener('fullscreenchange', () => {
  if (document.fullscreenElement !== compareStage) compareScreen.close();
  else if (!compareScreen.open) document.exitFullscreen();
});

function renderPair(grid, before, after, file) {
  const from = diffFrom.value;
  const to = diffTo.value;
  const view = $('#pair-view').content.cloneNode(true);
  view.querySelector('.open-comparison').addEventListener('click', () => openComparison(grid, after.name));
  const [left, right] = view.querySelectorAll('b');
  left.textContent = `기준 · ${from}`;
  right.textContent = `대상 · ${to}`;
  const comparePixels = catalog.svgRevisions[from][before.id]?.[file] !== catalog.svgRevisions[to][after.id]?.[file];
  view.querySelector('.pair-media').prepend(pairImage(before, from, file, comparePixels),
    pairImage(after, to, file, comparePixels));
  pauseBlinkIn(grid);
  grid.replaceChildren(view, badgeLink(before, from, after), badgeLink(after, to, before));
  prepareImages(grid, comparePixels, after, file);
  for (const [key, label] of Object.entries(infoLabels)) {
    if (before[key] === after[key]) continue;
    for (const [item, peer] of [[before, after], [after, before]]) {
      const field = document.createElement('small');
      field.append(`${label}: `);
      markDifference(field, item[key] || '없음', peer[key] || '없음');
      grid.append(field);
    }
  }
}

function showSelectedPair() {
  const grid = diffSelected.querySelector('.badge-pair');
  const available = selected && !$('#diff-empty').hidden && diffFrom.value && diffFrom.value !== diffTo.value;
  const index = available ? catalog.indexes[diffTo.value].find(i => catalog.items[i].id === selected.id) : undefined;
  diffSelected.hidden = index === undefined;
  if (diffSelected.hidden || !diffSelected.open) {
    pauseBlinkIn(grid);
    grid.replaceChildren();
    return;
  }
  // With no differences, the common row belongs to both endpoints, not necessarily the search version.
  const item = catalog.items[index];
  renderPair(grid, item, item, 'flat.svg');
}

diffSelected.addEventListener('toggle', showSelectedPair);

function diffRow(kind, entry, ref, previous) {
  const row = document.createElement('li');
  if (kind === 'changed') {
    const before = catalog.items[entry.before];
    const after = catalog.items[entry.after];
    const heading = document.createElement('div');
    heading.className = 'pair-heading';
    const reason = document.createElement('small');
    reason.textContent = before === after ? 'SVG 변경' : entry.files.length ? '정보·SVG 변경' : '정보 변경';
    heading.append(reason);
    const grid = document.createElement('div');
    grid.className = 'badge-pair';
    const preferred = preferredFiles.get(after.id) || 'flat.svg';
    const file = entry.files.includes(preferred) ? preferred : entry.files[0] || 'flat.svg';
    if (entry.files.length > 1) {
      const variants = document.createElement('select');
      variants.setAttribute('aria-label', `${after.name} 변경된 SVG 선택`);
      for (const name of entry.files) variants.add(new Option(name, name));
      variants.value = file;
      variants.addEventListener('change', () => {
        preferredFiles.set(after.id, variants.value);
        renderPair(grid, before, after, variants.value);
      });
      heading.append(variants);
    } else {
      heading.append(file);
    }
    renderPair(grid, before, after, file);
    row.append(heading, grid);
  } else {
    row.append(badgeLink(catalog.items[entry], kind === 'removed' ? previous : ref));
  }
  return row;
}

function showDiffList(kind) {
  for (const button of diffButtons) button.setAttribute('aria-expanded', button.dataset.diff === kind);
  diffList.hidden = !kind;
  pauseBlinkIn(diffList);
  diffList.replaceChildren();
  if (!kind) return;
  const fragment = document.createDocumentFragment();
  for (const entry of comparison[kind]) {
    fragment.append(diffRow(kind, entry, diffTo.value, diffFrom.value));
  }
  diffList.append(fragment);
  diffList.scrollTop = 0;
}

function showBadgeChanges(from, to) {
  diffFrom.value = from;
  diffTo.value = to;
  diffSwap.disabled = !from || from === to;
  diffReset.disabled = to === version.value && from === previousRef(to);
  $('#diff-base').textContent = from ? `${from} → ${to}`
    : to === 'main' ? '정식판 없음 · 전체 목록' : '첫 정식판 · 전체 배지 추가';
  comparison = compareBadges(from, to);
  for (const button of diffButtons) {
    const count = comparison[button.dataset.diff].length;
    button.querySelector('strong').textContent = `${count}개`;
    button.disabled = !count;
  }
  const empty = $('#diff-empty');
  empty.hidden = Boolean(comparison.added.length || comparison.changed.length || comparison.removed.length);
  empty.textContent = from === to ? '같은 버전입니다. 다른 버전을 선택해 비교하세요.'
    : '추가·변경·삭제된 배지가 없습니다.';
  const wasComparing = diffList.querySelector('.badge-pair') && comparison.changed.length;
  showDiffList(wasComparing ? 'changed' : null);
}

function changeComparison(from, to) {
  showBadgeChanges(from, to);
  showSelectedPair();
  saveSelection();
}

diffFrom.addEventListener('change', () => changeComparison(diffFrom.value, diffTo.value));
diffTo.addEventListener('change', () => changeComparison(diffFrom.value || previousRef(diffTo.value), diffTo.value));
diffSwap.addEventListener('click', () => changeComparison(diffTo.value, diffFrom.value));
diffReset.addEventListener('click', () => changeComparison(previousRef(version.value), version.value));
for (const button of diffButtons) button.addEventListener('click', () => {
  const open = button.getAttribute('aria-expanded') === 'true';
  showDiffList(open ? null : button.dataset.diff);
});

function showChanges(ref) {
  const notes = catalog.notes[ref];
  const isMain = ref === 'main';
  $('#changes-title').textContent = `${ref} 변경 사항`;
  $('#changes-date').textContent = isMain ? '미출시' : notes.date;
  $('#changes-list').replaceChildren(...notes.items.map(text => {
    const li = document.createElement('li');
    li.textContent = text;
    return li;
  }));
  const empty = $('#changes-empty');
  empty.hidden = notes.items.length > 0;
  empty.textContent = isMain ? '기록된 미출시 변경 사항이 없습니다.' : '변경 사항은 GitHub 릴리스에서 확인하세요.';
  const release = $('#release-link');
  release.hidden = isMain;
  if (!isMain) release.href = release.dataset.base + ref;
}

function useCatalog(ref, preferredGroup, preferredRegion) {
  version.value = searchVersion.value = ref;
  showChanges(ref);
  showBadgeChanges(previousRef(ref), ref);
  items = catalog.indexes[ref].map(index => catalog.items[index]);
  for (const [select, preferred] of [[group, preferredGroup], [region, preferredRegion]]) {
    const values = new Set(items.map(item => item[select.id]).filter(Boolean));
    select.length = 1;
    for (const value of [...values].sort()) select.add(new Option(value, value));
    select.value = values.has(preferred) ? preferred : '';
  }
}

for (const name of catalog.styles) style.add(new Option(name, name));
for (const tag of catalog.versions) version.add(new Option(`${tag} · 고정`, tag));
for (const option of version.options) searchVersion.add(option.cloneNode(true));
for (const select of [sort, style, version]) {
  const value = params.get(select.id);
  if (Array.from(select.options).some(opt => opt.value === value)) select.value = value;
}
useCatalog(version.value, params.get('group'), params.get('region'));
if (refs.includes(params.get('from')) && refs.includes(params.get('to'))) {
  showBadgeChanges(params.get('from'), params.get('to'));
  $('#changes').open = true;
}
search.value = (params.get('q') || '').slice(0, search.maxLength);

function saveSelection() {
  const next = new URLSearchParams();
  if (search.value) next.set('q', search.value);
  for (const select of selects) {
    if (select.selectedIndex > 0) next.set(select.id, select.value);
  }
  next.set('from', diffFrom.value);
  next.set('to', diffTo.value);
  if (selected && selected !== matches[0]) next.set('id', selected.id);
  if (color !== catalog.defaultColor) next.set('color', color);
  if (format !== 'markdown') next.set('format', format);
  const query = next.toString();
  if (location.protocol !== 'file:' && query !== location.search.slice(1)) {
    history.replaceState(null, '', location.pathname + (query ? '?' + query : ''));
  }
}

const swatchNotes = new Map();

function noteHex(radio, name, value) {
  const note = swatchNotes.get(radio);
  if (!note) return;
  const text = `${colorNames[name]} (${value || '학교별 상이'})`;
  note.textContent = text;
  radio.setAttribute('aria-describedby', note.id);
  radio.title = text;
}

for (const name of Object.keys(catalog.colors)) {
  const label = document.createElement('label');
  label.className = 'swatch';
  const radio = document.createElement('input');
  radio.type = 'radio';
  radio.name = 'color';
  radio.value = name;
  radio.checked = name === color;
  radio.setAttribute('aria-label', colorNames[name]);
  radio.addEventListener('change', () => {
    color = name;
    updatePreview();
  });
  label.style.setProperty('--color', catalog.colors[name]);
  const note = document.createElement('span');
  note.id = `color-hex-${name}`;
  note.className = 'hex-note';
  swatchNotes.set(radio, note);
  noteHex(radio, name, catalog.colors[name]);
  label.append(radio, document.createElement('span'), note);
  $('#colors').append(label);
}

function updateCode(url, label) {
  if (format === 'html') {
    const escaped = label.replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;');
    code.value = `<img src="${url}" alt="${escaped}" loading="lazy">`;
  } else if (format === 'markdown') {
    code.value = `![${label.replace(/[\\[\]]/g, '\\$&')}](${url})`;
  } else {
    code.value = url;
  }
  for (const button of formats) button.setAttribute('aria-pressed', button.dataset.format === format);
  $('#copy span').textContent = format === 'url' ? 'URL 복사' : '코드 복사';
  clearTimeout(copyTimer);
  feedback.textContent = '';
}

function rawURL(path, ref = version.value) {
  return `${catalog.rawRoot}/${ref}/badges/${path}`;
}

function assetURL(path, ref = version.value) {
  return ref === 'main' ? `badges/${path}` : rawURL(path, ref);
}

function clearPreview() {
  asset?.controller.abort();
  asset = null;
  download.removeAttribute('href');
  download.setAttribute('aria-disabled', 'true');
  preview.hidden = true;
  if (preview.src.startsWith('blob:')) URL.revokeObjectURL(preview.src);
  preview.removeAttribute('src');
}

async function loadPreview(path, file) {
  const source = assetURL(path);
  if (asset?.source === source) return;
  clearPreview();
  const controller = new AbortController();
  const { signal } = controller;
  asset = { source, controller };
  loading.hidden = false;
  failure.hidden = true;
  const ref = version.value;
  download.download = ref === 'main' ? `${selected.id}-${file}` : `${selected.id}-${ref}-${file}`;
  try {
    if (ref === 'main') {
      preview.src = source;
    } else {
      // Cross-origin links ignore download. Share the exact tagged bytes with the preview.
      const response = await fetch(source, { signal });
      if (!response.ok) throw new DOMException(`HTTP ${response.status}`, 'NetworkError');
      const svg = await response.blob();
      if (signal.aborted) return;
      preview.src = URL.createObjectURL(svg);
    }
    await preview.decode();
  } catch (error) {
    if (signal.aborted) return;
    if (!(error instanceof TypeError || error instanceof DOMException)) throw error;
    clearPreview();
    loading.hidden = true;
    failure.hidden = false;
    return;
  }
  if (signal.aborted) return;
  preview.width = Math.round(preview.naturalWidth * 1.5);
  loading.hidden = true;
  preview.hidden = false;
  download.href = preview.src;
  download.removeAttribute('aria-disabled');
}

function setThumbnail(img, item) {
  img.style.visibility = 'hidden';
  img.onload = () => { img.style.visibility = ''; };
  img.src = assetURL(`${item.id}/flat.svg`);
}

function updatePreview() {
  saveSelection();
  if (!selected) {
    clearPreview();
    return;
  }
  const suffix = color === catalog.defaultColor ? '' : '-' + color;
  const file = `${style.value}${suffix}.svg`;
  const path = `${selected.id}/${file}`;
  const label = `${selected.name} ${selected.abbr}`;
  $('#selected').textContent = selected.name;
  $('#details').textContent = `${selected.kind} · ${selected.symbol}`;
  $('#color-name').textContent = colorNames[color];
  const brand = $('#colors [value="brand"]');
  brand.parentElement.style.setProperty('--color', selected.brand);
  noteHex(brand, 'brand', selected.brand);
  const badge = $('#preview-version');
  badge.textContent = version.value === 'main' ? '최신' : version.value;
  badge.hidden = false;
  preview.alt = `${label} · ${version.value} · ${style.value} · ${colorNames[color]}`;
  loadPreview(path, file);
  updateCode(rawURL(path), label);
}

function mark(button, active) {
  button.setAttribute('aria-pressed', active);
  button.querySelector('path').setAttribute('d', active ? 'm4 12 5 5L20 6' : 'm9 5 7 7-7 7');
}

function choose(item, button) {
  mark(list.querySelector('[aria-pressed=true]'), false);
  selected = item;
  showSelectedPair();
  mark(button, true);
  updatePreview();
  if (compact.matches) {
    dialog.append(editor);
    dialog.showModal();
    $('#close').focus();
  }
}

function appendRows(count = pageSize) {
  const start = list.childElementCount;
  for (const item of matches.slice(start, start + count)) {
    const row = $('#row').content.cloneNode(true);
    const button = row.querySelector('button');
    mark(button, item === selected);
    button.querySelector('strong').textContent = item.name;
    button.querySelector('small').textContent = `${item.kind} · ${item.id}`;
    setThumbnail(button.querySelector('img'), item);
    button.addEventListener('click', () => choose(item, button));
    list.append(row);
  }
  $('#more').hidden = list.childElementCount >= matches.length;
}

function filter(preferredId) {
  const terms = normalize(search.value).trim().split(/\s+/);
  matches = items.filter(item => (!group.value || item.group === group.value)
    && (!region.value || item.region === region.value) && terms.every(term => item.search.includes(term)));
  if (sort.value === 'featured') matches.sort((a, b) => a.rank - b.rank);
  selected = matches.find(item => item.id === preferredId) || matches[0];
  showSelectedPair();
  $('#count').textContent = `${matches.length}개`;
  $('#empty').hidden = Boolean(selected);
  editor.hidden = !selected;
  list.replaceChildren();
  appendRows(Math.max(pageSize, matches.indexOf(selected) + 1));
  updatePreview();
}

search.addEventListener('input', event => { if (!event.isComposing) filter(); });
search.addEventListener('compositionend', () => filter());
for (const select of [group, region, sort]) select.addEventListener('change', () => filter());
style.addEventListener('change', updatePreview);
function changeVersion(event) {
  const id = selected?.id;
  useCatalog(event.target.value, group.value, region.value);
  filter(id);
  if (dialog.open && selected?.id !== id) {
    dialog.close();
    searchVersion.focus();
  }
}
version.addEventListener('change', changeVersion);
searchVersion.addEventListener('change', changeVersion);
$('#retry').addEventListener('click', updatePreview);
for (const button of formats) button.addEventListener('click', () => {
  format = button.dataset.format;
  updatePreview();
});
$('#reset').addEventListener('click', () => {
  search.value = group.value = region.value = '';
  filter();
  search.focus();
});
$('#more').addEventListener('click', () => {
  const start = list.childElementCount;
  appendRows();
  list.children[start].querySelector('button').focus();
});
$('#close').addEventListener('click', () => dialog.close());
dialog.addEventListener('close', () => $('#aside').append(editor));
compact.addEventListener('change', () => { if (dialog.open) dialog.close(); });
document.addEventListener('keydown', event => {
  if (event.key === '/' && !dialog.open && !compareScreen.open && !event.ctrlKey && !event.metaKey && !event.altKey
      && !event.target.matches('input, textarea, select')) {
    event.preventDefault();
    search.focus();
  }
});
$('#copy').addEventListener('click', async () => {
  const value = code.value;
  try {
    await navigator.clipboard.writeText(value);
    if (code.value !== value) return;
    feedback.textContent = '클립보드에 복사했습니다.';
    clearTimeout(copyTimer);
    copyTimer = setTimeout(() => { feedback.textContent = ''; }, 2500);
  } catch {
    code.focus();
    code.select();
    feedback.textContent = '자동 복사가 차단되었습니다. 선택된 내용을 직접 복사하세요.';
  }
});

$('#download').addEventListener('click', async () => {
  const image = $('#preview');
  if (!image.complete || image.naturalWidth === 0) {
    feedback.textContent = '미리보기 이미지를 먼저 불러오는 중입니다.';
    return;
  }
  const match = /badges\/(.+\.svg)$/.exec(new URL(image.src).pathname);
  if (!match) {
    feedback.textContent = '다운로드할 배지를 찾을 수 없습니다.';
    return;
  }
  try {
    const response = await fetch(image.src);
    const blob = await response.blob();
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = match[1];
    link.click();
    URL.revokeObjectURL(link.href);
    feedback.textContent = '배지 파일을 다운로드했습니다.';
    clearTimeout(copyTimer);
    copyTimer = setTimeout(() => { feedback.textContent = ''; }, 2500);
  } catch {
    feedback.textContent = '다운로드에 실패했습니다.';
  }
});
filter(params.get('id'));
