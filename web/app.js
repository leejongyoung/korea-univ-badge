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
const dialog = $('dialog');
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

function badgeLink(item, ref) {
  const link = document.createElement('a');
  const query = new URLSearchParams({ q: item.id, id: item.id });
  if (ref !== 'main') query.set('version', ref);
  link.href = `?${query}`;
  link.textContent = `${item.name} · ${item.id}`;
  link.setAttribute('aria-label', `${link.textContent} (${ref})`);
  return link;
}

function diffRow(kind, entry, ref, previous) {
  const row = document.createElement('li');
  if (kind === 'changed') {
    const reason = document.createElement('small');
    reason.textContent = entry.before === entry.after ? 'SVG 변경' : entry.svg ? '정보·SVG 변경' : '정보 변경';
    row.append(reason, badgeLink(catalog.items[entry.before], previous), ' → ',
      badgeLink(catalog.items[entry.after], ref));
  } else {
    row.append(badgeLink(catalog.items[entry], kind === 'removed' ? previous : ref));
  }
  return row;
}

function showBadgeChanges(ref, kind) {
  const diff = catalog.comparisons[ref];
  $('#diff-base').textContent = diff.previous ? `${diff.previous} → ${ref}`
    : ref === 'main' ? '정식판 없음 · 전체 목록' : '첫 정식판 · 전체 배지 추가';
  for (const button of diffButtons) {
    const key = button.dataset.diff;
    const count = diff[key].length;
    button.querySelector('strong').textContent = `${count}개`;
    button.disabled = !count;
    button.setAttribute('aria-expanded', key === kind);
  }
  $('#diff-empty').hidden = Boolean(diff.added.length || diff.changed.length || diff.removed.length);
  diffList.hidden = !kind;
  diffList.replaceChildren();
  if (!kind) return;
  const fragment = document.createDocumentFragment();
  for (const entry of diff[kind]) fragment.append(diffRow(kind, entry, ref, diff.previous));
  diffList.append(fragment);
  diffList.scrollTop = 0;
}

for (const button of diffButtons) button.addEventListener('click', () => {
  const open = button.getAttribute('aria-expanded') === 'true';
  showBadgeChanges(version.value, open ? null : button.dataset.diff);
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
  showBadgeChanges(ref);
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
search.value = (params.get('q') || '').slice(0, search.maxLength);

function saveSelection() {
  const next = new URLSearchParams();
  if (search.value) next.set('q', search.value);
  for (const select of selects) {
    if (select.selectedIndex > 0) next.set(select.id, select.value);
  }
  if (selected && selected !== matches[0]) next.set('id', selected.id);
  if (color !== catalog.defaultColor) next.set('color', color);
  if (format !== 'markdown') next.set('format', format);
  const query = next.toString();
  if (location.protocol !== 'file:' && query !== location.search.slice(1)) {
    history.replaceState(null, '', location.pathname + (query ? '?' + query : ''));
  }
}

for (const name of Object.keys(catalog.colors)) {
  const label = document.createElement('label');
  label.className = 'swatch';
  label.title = colorNames[name];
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
  label.append(radio, document.createElement('span'));
  $('#colors').append(label);
}

function updateCode(url, label) {
  if (format === 'html') {
    const escaped = label.replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;');
    code.value = `<img src="${url}" alt="${escaped}">`;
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

function rawURL(path) {
  return `${catalog.rawRoot}/${version.value}/badges/${path}`;
}

function assetURL(path) {
  return version.value === 'main' ? `badges/${path}` : rawURL(path);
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
  $('#colors [value="brand"]').parentElement.style.setProperty('--color', selected.brand);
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
  if (event.key === '/' && !dialog.open && !event.ctrlKey && !event.metaKey && !event.altKey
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
filter(params.get('id'));
