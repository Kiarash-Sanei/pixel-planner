'use strict';

(() => {
  const el = id => document.getElementById(id);
  const APP_ID = 'mood-pixels';
  const LANG_KEY = APP_ID + '.language';
  const DATA_KEY = APP_ID + '.entries.v1';
  const META_KEY = APP_ID + '.meta.v1';
  const MAX_TAGS = 5;
  const MAX_TAG_LEN = 20;
  const MAX_NOTE_LEN = 140;
  const MAX_IMPORT_BYTES = 2 * 1024 * 1024;
  const MAX_IMPORT_ENTRIES = 10000;
  const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

  const MOOD_COLORS = {
    1: '#4e5d7a',
    2: '#7b93a6',
    3: '#cdc6b6',
    4: '#79a385',
    5: '#d99a3e'
  };

  const PRESET_TAGS = [
    { key: 'work', labelKey: 'tagWork' },
    { key: 'rest', labelKey: 'tagRest' },
    { key: 'move', labelKey: 'tagMove' },
    { key: 'focus', labelKey: 'tagFocus' },
    { key: 'friends', labelKey: 'tagFriends' },
    { key: 'family', labelKey: 'tagFamily' },
    { key: 'sleep', labelKey: 'tagSleep' },
    { key: 'outside', labelKey: 'tagOutside' }
  ];

  const SVG_NS = 'http://www.w3.org/2000/svg';
  // Clean geometric stroke-based marks (zero emojis)
  function createMoodIcon(mood) {
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('width', '20');
    svg.setAttribute('height', '20');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('fill', 'none');
    svg.setAttribute('stroke', 'currentColor');
    svg.setAttribute('stroke-width', '2');
    svg.setAttribute('stroke-linecap', 'round');
    svg.setAttribute('stroke-linejoin', 'round');
    svg.setAttribute('aria-hidden', 'true');

    const add = (tag, attrs) => {
      const node = document.createElementNS(SVG_NS, tag);
      for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
      svg.appendChild(node);
    };

    if (mood === 1) {
      add('circle', { cx: 12, cy: 12, r: 9 });
      add('line', { x1: 9, y1: 10, x2: 9.01, y2: 10, 'stroke-width': 2.6 });
      add('line', { x1: 15, y1: 10, x2: 15.01, y2: 10, 'stroke-width': 2.6 });
      add('path', { d: 'M8.5 16.2c1-1.3 2.2-1.8 3.5-1.8s2.5.5 3.5 1.8' });
    } else if (mood === 2) {
      add('circle', { cx: 12, cy: 12, r: 9 });
      add('line', { x1: 9, y1: 10, x2: 9.01, y2: 10, 'stroke-width': 2.6 });
      add('line', { x1: 15, y1: 10, x2: 15.01, y2: 10, 'stroke-width': 2.6 });
      add('path', { d: 'M8.5 15.5c1.5-.7 2.8-.9 3.5-.9s2 .2 3.5.9' });
    } else if (mood === 3) {
      add('circle', { cx: 12, cy: 12, r: 9 });
      add('line', { x1: 9, y1: 10, x2: 9.01, y2: 10, 'stroke-width': 2.6 });
      add('line', { x1: 15, y1: 10, x2: 15.01, y2: 10, 'stroke-width': 2.6 });
      add('line', { x1: 8.5, y1: 15, x2: 15.5, y2: 15 });
    } else if (mood === 4) {
      add('circle', { cx: 12, cy: 12, r: 9 });
      add('line', { x1: 9, y1: 10, x2: 9.01, y2: 10, 'stroke-width': 2.6 });
      add('line', { x1: 15, y1: 10, x2: 15.01, y2: 10, 'stroke-width': 2.6 });
      add('path', { d: 'M8.5 14.5c1 1.4 2.2 2 3.5 2s2.5-.6 3.5-2' });
    } else {
      add('circle', { cx: 12, cy: 12, r: 4.6 });
      add('line', { x1: 12, y1: 2.8, x2: 12, y2: 5 });
      add('line', { x1: 12, y1: 19, x2: 12, y2: 21.2 });
      add('line', { x1: 2.8, y1: 12, x2: 5, y2: 12 });
      add('line', { x1: 19, y1: 12, x2: 21.2, y2: 12 });
      add('line', { x1: 5.5, y1: 5.5, x2: 7, y2: 7 });
      add('line', { x1: 17, y1: 17, x2: 18.5, y2: 18.5 });
      add('line', { x1: 18.5, y1: 5.5, x2: 17, y2: 7 });
      add('line', { x1: 7, y1: 17, x2: 5.5, y2: 18.5 });
    }
    return svg;
  }

  // Local calendar date utilities (avoids UTC drift from toISOString)
  const pad2 = n => String(n).padStart(2, '0');
  const toKey = (y, m, d) => `${y}-${pad2(m)}-${pad2(d)}`;
  function todayKey() {
    const now = new Date();
    return toKey(now.getFullYear(), now.getMonth() + 1, now.getDate());
  }
  function parseKey(key) {
    if (typeof key !== 'string' || !DATE_RE.test(key)) return null;
    const [y, m, d] = key.split('-').map(Number);
    if (y < 1970 || y > 2100 || m < 1 || m > 12 || d < 1 || d > 31) return null;
    const dt = new Date(y, m - 1, d);
    if (dt.getFullYear() !== y || dt.getMonth() !== m - 1 || dt.getDate() !== d) return null;
    return { y, m, d, dt };
  }
  function daysInMonth(year, month1) {
    return new Date(year, month1, 0).getDate();
  }
  function shiftDate(key, deltaDays) {
    const p = parseKey(key);
    if (!p) return todayKey();
    p.dt.setDate(p.dt.getDate() + deltaDays);
    return toKey(p.dt.getFullYear(), p.dt.getMonth() + 1, p.dt.getDate());
  }

  // Sanitize single entry
  function cleanEntry(raw) {
    if (!raw || typeof raw !== 'object') return null;
    const mood = Number(raw.mood);
    if (!Number.isInteger(mood) || mood < 1 || mood > 5) return null;
    const tags = [];
    if (Array.isArray(raw.tags)) {
      const seen = new Set();
      for (const item of raw.tags) {
        if (typeof item !== 'string') continue;
        const clean = item.trim().slice(0, MAX_TAG_LEN);
        if (!clean) continue;
        const norm = clean.toLowerCase();
        if (seen.has(norm)) continue;
        seen.add(norm);
        tags.push(clean);
        if (tags.length >= MAX_TAGS) break;
      }
    }
    const note = typeof raw.note === 'string' ? raw.note.trim().slice(0, MAX_NOTE_LEN) : '';
    return {
      mood,
      tags,
      note,
      demo: Boolean(raw.demo)
    };
  }

  function cleanEntriesMap(raw) {
    const out = {};
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return out;
    let count = 0;
    for (const [k, v] of Object.entries(raw)) {
      if (!parseKey(k)) continue;
      const entry = cleanEntry(v);
      if (!entry) continue;
      out[k] = entry;
      count++;
      if (count >= MAX_IMPORT_ENTRIES) break;
    }
    return out;
  }

  // Safe browser storage wrapper
  function readStorage(key) {
    try { return localStorage.getItem(key); } catch { return null; }
  }
  function writeStorage(key, value) {
    try {
      localStorage.setItem(key, value);
      return true;
    } catch {
      return false;
    }
  }
  function removeStorage(key) {
    try { localStorage.removeItem(key); } catch {}
  }

  // Generate calm, realistic sample entries across the current year up to yesterday
  function buildSampleEntries(langDict) {
    const tKey = todayKey();
    const t = parseKey(tKey);
    const pattern = [
      4, 5, 4, 3, 2, 4, 5, 3, 4, 4,
      1, 2, 3, 4, 5, 5, 4, 3, 4, 2,
      3, 4, 5, 4, 4, 3, 2, 3, 4, 5,
      4, 3, 4, 5, 5, 4, 3, 2, 1, 3,
      4, 4, 5, 3, 4, 5, 4, 3, 4, 4
    ];
    const tagSets = [
      ['focus', 'work'], ['outside', 'move'], ['friends', 'rest'], ['rest', 'sleep'],
      ['work'], ['family', 'rest'], ['move', 'outside'], ['focus'], ['rest']
    ];
    const noteKeys = [
      'sampleNote1', 'sampleNote2', 'sampleNote3', 'sampleNote4', 'sampleNote5', 'sampleNote6'
    ];
    const samples = {};
    // Populate scattered recent days and earlier months for a lively Year-in-Pixels preview
    const totalDays = Math.min(52, Math.max(20, Math.floor((t.dt - new Date(t.y, 0, 1)) / 86400000)));
    for (let i = 1; i <= totalDays; i++) {
      // Spread entries across the last ~95 days with occasional realistic gaps
      const gap = i <= 14 ? i : Math.round(i * 1.9);
      const key = shiftDate(tKey, -gap);
      const pk = parseKey(key);
      if (!pk || pk.y !== t.y) continue;
      const idx = (i - 1) % pattern.length;
      const mood = pattern[idx];
      const tags = tagSets[idx % tagSets.length].slice(0, mood <= 2 ? 1 : 2);
      const note = i % 5 === 0 ? (langDict[noteKeys[(i / 5 | 0) % noteKeys.length]] || '') : '';
      samples[key] = { mood, tags, note, demo: true };
    }
    return samples;
  }

  // Language setup
  const languageSelect = el('language');
  let langChoice = matchLanguage(new URLSearchParams(location.search).get('lang'));
  if (!langChoice) langChoice = matchLanguage(readStorage(LANG_KEY));
  languageSelect.add(new Option('', 'auto'));
  for (const [code, text] of Object.entries(messages)) {
    languageSelect.add(new Option(text.name, code));
  }

  function currentLang() {
    return langChoice || detectLanguage(navigator.languages, navigator.language);
  }
  function tr(key) {
    const code = currentLang();
    return messages[code]?.[key] ?? messages.en[key] ?? key;
  }

  // State
  let entries = {};
  let sampleDismissed = false;
  let selectedDate = todayKey();
  let viewYear = parseKey(selectedDate).y;
  let viewMonth = parseKey(selectedDate).m;
  let viewMode = 'year'; // 'year' | 'month'
  let moodFilter = 0; // 0 = all, 1..5 = highlight matching mood
  let draftMood = 0;
  let draftTags = [];
  let draftNote = '';
  let dirtyNote = false;
  let undoSnapshot = null;
  let undoTimer = 0;
  let toastTimer = 0;

  window.hasUnsavedDraft = () => dirtyNote || pending > 0 || blocked;

  function loadInitialData() {
    let meta = {};
    const rawMeta = readStorage(META_KEY);
    if (rawMeta) {
      try {
        const parsed = JSON.parse(rawMeta);
        if (parsed && typeof parsed === 'object') meta = parsed;
      } catch {}
    }
    sampleDismissed = Boolean(meta.sampleDismissed);

    const rawData = readStorage(DATA_KEY);
    baseline = rawData;
    if (rawData !== null) {
      try {
        const parsed = JSON.parse(rawData);
        entries = cleanEntriesMap(parsed && parsed.entries ? parsed.entries : parsed);
        return;
      } catch {
        entries = {};
        return;
      }
    }
    if (!sampleDismissed) {
      entries = buildSampleEntries(messages[currentLang()] || messages.en);
    }
  }

  // Keep a short-lived revision marker while other tabs receive the storage
  // event. An out-of-date tab must never overwrite a more recent revision.
  function serialized(key, action) {
    if (!navigator.locks?.request) return Promise.resolve().then(action);
    const marker = key + ':saved:';
    const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
    return navigator.locks.request(key, async () => {
      const { held } = await navigator.locks.query();
      const latest = Math.max(0, ...held.filter(l => l.name.startsWith(marker))
        .map(l => Number(l.name.slice(marker.length))));
      if (latest) {
        for (let i = 0; i < 10; i++) {
          let current;
          try { current = JSON.parse(readStorage(key)); }
          catch { return null; }
          if (current?.revision >= latest) break;
          if (i === 9) return null;
          await delay(10);
        }
      }
      const result = action();
      if (result) {
        await new Promise(resolve => {
          navigator.locks.request(marker + result.revision, {mode:'shared'}, () => {
            resolve();
            return delay(1000);
          }).catch(resolve);
        });
      }
      return result;
    });
  }




  let baseline = null;
  let initial = {};
  let blocked = false;
  let revisionCount = 0;
  let pending = 0;

  function persistData(day = null) {
    const snapshot = {...entries};
    const shown = sampleDismissed;
    const expected = baseline;
    const sequence = ++revisionCount;
    pending++;
    return serialized(DATA_KEY, () => {
      const raw = readStorage(DATA_KEY);
      if (blocked || (!day && expected !== raw)) return null;
      let saved, previous;
      try {
        saved = JSON.parse(raw);
        previous = JSON.parse(baseline);
      } catch { return null; }
      const before = previous ? cleanEntriesMap(previous.entries || previous) : initial;
      let next = snapshot;
      if (day) {
        if (baseline && !raw) return null;
        next = saved ? cleanEntriesMap(saved.entries || saved) : {...initial};
        // A date is a single record. Independent dates can merge, while a
        // stale change on the same date must not erase another tab's note.
        if (JSON.stringify(before[day]) !== JSON.stringify(next[day])) return null;
        if (snapshot[day]) next[day] = snapshot[day];
        else delete next[day];
      }
      const revision = (Number.isSafeInteger(saved?.revision) ? saved.revision : 0) + 1;
      const text = JSON.stringify({app:APP_ID, schema:1, entries:next, revision});
      if (!writeStorage(DATA_KEY, text)) return null;
      if (!day) writeStorage(META_KEY, JSON.stringify({sampleDismissed:shown}));
      const rebased = raw !== baseline;
      baseline = text;
      return {entries:next,revision,rebased};
    }).catch(() => null).then(result => {
      pending--;
      if (!result) {
        blocked = dirtyNote = true;
        undoSnapshot = null;
        el('undoBar').hidden = true;
        el('noteState').textContent = tr('writeConflict');
        showToast(tr('writeConflict'),6000);
        return false;
      }
      if (result.rebased) {
        undoSnapshot = null;
        el('undoBar').hidden = true;
      }
      if (sequence === revisionCount) {
        entries = result.entries;
        if (result.rebased && !dirtyNote) {
          syncDraftFromSelectedDate();
          renderAll();
        }
      }
      return true;
    });
  }

  function hasSampleEntries() {
    return Object.values(entries).some(e => e.demo);
  }

  function showToast(message, durationMs = 1800) {
    if (blocked) message = tr('writeConflict');
    const toast = el('toast');
    if (!toast) return;
    clearTimeout(toastTimer);
    toast.textContent = String(message ?? '');
    if (typeof toast.showPopover === 'function') {
      try { if (toast.matches(':popover-open')) toast.hidePopover(); } catch {}
      try { toast.showPopover(); } catch {}
    }
    toast.classList.add('show');
    toastTimer = setTimeout(() => {
      toast.classList.remove('show');
      if (typeof toast.hidePopover === 'function') {
        try { if (toast.matches(':popover-open')) toast.hidePopover(); } catch {}
      }
    }, durationMs);
  }

  function offerUndo(message, prevEntries, prevDismissed) {
    clearTimeout(undoTimer);
    undoSnapshot = {
      sequence:revisionCount + 1,
      entries: JSON.parse(JSON.stringify(prevEntries)),
      sampleDismissed: prevDismissed
    };
    el('undoText').textContent = message;
    el('undoBar').hidden = false;
    undoTimer = setTimeout(() => {
      el('undoBar').hidden = true;
      undoSnapshot = null;
    }, 9000);
  }

  function applyUndo() {
    if (!undoSnapshot) return;
    if (pending || undoSnapshot.sequence !== revisionCount) return showToast(tr('writeConflict'));
    clearTimeout(undoTimer);
    entries = undoSnapshot.entries;
    sampleDismissed = undoSnapshot.sampleDismissed;
    undoSnapshot = null;
    el('undoBar').hidden = true;
    persistData();
    syncDraftFromSelectedDate();
    renderAll();
    showToast(tr('restoredToast'));
  }

  function presetLabel(tag) {
    const found = PRESET_TAGS.find(p => p.key === tag);
    return found ? tr(found.labelKey) : tag;
  }

  function formatDateHeading(key) {
    const p = parseKey(key);
    if (!p) return key;
    const lang = currentLang();
    try {
      const main = new Intl.DateTimeFormat(lang, { month: 'short', day: 'numeric' }).format(p.dt);
      const sub = new Intl.DateTimeFormat(lang, { weekday: 'long', year: 'numeric' }).format(p.dt);
      return { main, sub };
    } catch {
      return { main: key, sub: String(p.y) };
    }
  }

  function formatMonthHeading(y, m) {
    const lang = currentLang();
    try {
      return new Intl.DateTimeFormat(lang, { year: 'numeric', month: 'long' }).format(new Date(y, m - 1, 1));
    } catch {
      return `${y}-${pad2(m)}`;
    }
  }

  function syncDraftFromSelectedDate() {
    const existing = entries[selectedDate];
    if (existing) {
      draftMood = existing.mood;
      draftTags = [...existing.tags];
      draftNote = existing.note;
    } else {
      draftMood = 0;
      draftTags = [];
      draftNote = '';
    }
    dirtyNote = false;
  }

  function saveCurrentEntry(showSavedFeedback = true) {
    if (selectedDate > todayKey()) {
      showToast(tr('futureDayNote'));
      return false;
    }
    if (!draftMood) {
      showToast(tr('pickMoodFirst'));
      return false;
    }
    const cleanNote = el('noteInput').value.trim().slice(0, MAX_NOTE_LEN);
    draftNote = cleanNote;
    entries[selectedDate] = {
      mood: draftMood,
      tags: [...draftTags],
      note: cleanNote,
      demo: false
    };
    dirtyNote = false;
    persistData(selectedDate);
    renderAll();
    if (showSavedFeedback) showToast(tr('savedToast'));
    return true;
  }

  function removeCurrentEntry() {
    if (!entries[selectedDate]) return;
    const prev = entries;
    const prevDismissed = sampleDismissed;
    const copy = { ...entries };
    delete copy[selectedDate];
    offerUndo(tr('removedToast'), prev, prevDismissed);
    entries = copy;
    persistData(selectedDate);
    syncDraftFromSelectedDate();
    renderAll();
  }

  function selectDate(key, syncMonth = true) {
    if (blocked) return showToast(tr('writeConflict'),6000);
    const pk = parseKey(key);
    if (!pk) return;
    const tKey = todayKey();
    if (key > tKey) {
      showToast(tr('futureDayNote'));
      return;
    }
    if (dirtyNote && draftMood) {
      saveCurrentEntry(false);
    }
    selectedDate = key;
    if (syncMonth) {
      viewYear = pk.y;
      viewMonth = pk.m;
    }
    syncDraftFromSelectedDate();
    renderAll();
  }

  // Rendering functions
  function renderHeader() {
    const code = currentLang();
    document.documentElement.lang = code;
    document.documentElement.dir = code === 'ar' ? 'rtl' : 'ltr';
    document.title = tr('appTitle');
    const appleTitle = document.querySelector('meta[name="apple-mobile-web-app-title"]');
    if (appleTitle) appleTitle.setAttribute('content', tr('appTitle'));

    languageSelect.options[0].textContent = tr('auto');
    languageSelect.value = langChoice || 'auto';
    el('language').setAttribute('aria-label', tr('language'));
    el('help').setAttribute('aria-label', tr('help'));
    el('close').setAttribute('aria-label', tr('close'));
    el('prevDay').setAttribute('aria-label', tr('prevDay'));
    el('nextDay').setAttribute('aria-label', tr('nextDay'));
    el('prevYear').setAttribute('aria-label', tr('prevYear'));
    el('nextYear').setAttribute('aria-label', tr('nextYear'));
    el('prevMonth').setAttribute('aria-label', tr('prevMonth'));
    el('nextMonth').setAttribute('aria-label', tr('nextMonth'));
    el('moodRow').setAttribute('aria-label', tr('moodRating'));
    el('customTagInput').placeholder = tr('addTagPlaceholder');
    el('customTagInput').setAttribute('aria-label', tr('addTag'));
    el('noteInput').placeholder = tr('notePlaceholder');
    el('datePicker').setAttribute('aria-label', tr('pickDate'));

    for (const node of document.querySelectorAll('[data-text]')) {
      node.textContent = tr(node.dataset.text);
    }
    // Display Beta badge beside release version while keeping version.js strictly v001
    const ver = typeof RELEASE === 'string' ? RELEASE : 'v001';
    el('version').textContent = ver + ' · Beta';
    const activeVer = el('activeVersion');
    if (activeVer) activeVer.textContent = ver;

    const fb = el('feedback');
    if (fb) {
      const params = new URLSearchParams({ app: APP_ID, v: ver, lang: code });
      fb.setAttribute('href', 'https://peterkuo.github.io/webApps/feedback/?' + params.toString());
    }
  }

  function renderSampleBanner() {
    el('sampleNotice').hidden = !hasSampleEntries();
  }

  function renderLogger() {
    const tKey = todayKey();
    const { main, sub } = formatDateHeading(selectedDate);
    el('loggerHeading').textContent = selectedDate === tKey ? `${tr('today')} · ${main}` : main;
    el('dateSub').textContent = sub;
    el('datePicker').max = tKey;
    el('datePicker').value = selectedDate;
    el('jumpToday').hidden = selectedDate === tKey;
    el('nextDay').disabled = selectedDate >= tKey;

    const moodRow = el('moodRow');
    moodRow.replaceChildren();
    for (let m = 1; m <= 5; m++) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'mood-btn';
      btn.dataset.mood = String(m);
      btn.setAttribute('role', 'radio');
      btn.setAttribute('aria-checked', String(draftMood === m));
      btn.setAttribute('aria-label', `${m} ${tr('mood' + m)}`);

      const badge = document.createElement('span');
      badge.className = 'mood-badge';
      badge.appendChild(createMoodIcon(m));

      const lbl = document.createElement('span');
      lbl.className = 'mood-label';
      lbl.textContent = tr('mood' + m);

      btn.append(badge, lbl);
      btn.onclick = () => {
        draftMood = m;
        saveCurrentEntry(true);
      };
      moodRow.appendChild(btn);
    }

    // Tag chips: preset + any custom tags on this entry
    const chipRow = el('tagChips');
    chipRow.replaceChildren();
    const shownKeys = new Set();
    const addChip = (rawKey, labelText) => {
      const norm = rawKey.toLowerCase();
      if (shownKeys.has(norm)) return;
      shownKeys.add(norm);
      const active = draftTags.some(t => t.toLowerCase() === norm);
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'tag-chip';
      btn.setAttribute('aria-pressed', String(active));
      btn.textContent = labelText;
      btn.onclick = () => toggleTag(rawKey);
      chipRow.appendChild(btn);
    };
    for (const p of PRESET_TAGS) addChip(p.key, tr(p.labelKey));
    for (const custom of draftTags) addChip(custom, presetLabel(custom));

    el('tagCount').textContent = `${draftTags.length}/${MAX_TAGS}`;

    const noteEl = el('noteInput');
    if (document.activeElement !== noteEl && noteEl.value !== draftNote) {
      noteEl.value = draftNote;
    } else if (!dirtyNote && noteEl.value !== draftNote) {
      noteEl.value = draftNote;
    }

    const hasEntry = Boolean(entries[selectedDate]);
    el('removeEntryBtn').hidden = !hasEntry;
    if (blocked) el('noteState').textContent = tr('writeConflict');
    else if (dirtyNote) el('noteState').textContent = tr('unsavedNote');
    else if (hasEntry) el('noteState').textContent = tr('savedState');
    else el('noteState').textContent = '';
  }

  function toggleTag(tag) {
    const norm = tag.toLowerCase();
    const idx = draftTags.findIndex(t => t.toLowerCase() === norm);
    if (idx !== -1) {
      draftTags.splice(idx, 1);
    } else {
      if (draftTags.length >= MAX_TAGS) {
        showToast(tr('tagLimitReached'));
        return;
      }
      draftTags.push(tag);
    }
    if (draftMood) saveCurrentEntry(false);
    else renderLogger();
  }

  function getYearEntries(year) {
    const prefix = `${year}-`;
    const list = [];
    for (const [k, v] of Object.entries(entries)) {
      if (k.startsWith(prefix)) list.push([k, v]);
    }
    return list;
  }

  function renderLegend(yearItems) {
    const counts = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };
    for (const [, v] of yearItems) counts[v.mood]++;

    const bar = el('legendBar');
    bar.replaceChildren();
    for (let m = 1; m <= 5; m++) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'legend-pill';
      btn.setAttribute('aria-pressed', String(moodFilter === m));
      const sw = document.createElement('span');
      sw.className = 'swatch swatch-' + m;
      const lbl = document.createElement('span');
      lbl.textContent = tr('mood' + m);
      const cnt = document.createElement('span');
      cnt.className = 'legend-count';
      cnt.textContent = String(counts[m]);
      btn.append(sw, lbl, cnt);
      btn.onclick = () => {
        moodFilter = moodFilter === m ? 0 : m;
        renderChart();
      };
      bar.appendChild(btn);
    }
    if (moodFilter !== 0) {
      const clearBtn = document.createElement('button');
      clearBtn.type = 'button';
      clearBtn.className = 'legend-pill';
      clearBtn.textContent = tr('clearFilter');
      clearBtn.onclick = () => {
        moodFilter = 0;
        renderChart();
      };
      bar.appendChild(clearBtn);
    }
  }

  function renderYearGrid() {
    const grid = el('pixelGrid');
    grid.replaceChildren();
    const tKey = todayKey();
    const months = tr('monthNames').split('|');

    const corner = document.createElement('div');
    corner.className = 'pg-corner';
    corner.setAttribute('aria-hidden', 'true');
    grid.appendChild(corner);

    for (let m = 0; m < 12; m++) {
      const mh = document.createElement('div');
      mh.className = 'pg-month';
      mh.textContent = months[m] || String(m + 1);
      grid.appendChild(mh);
    }

    for (let d = 1; d <= 31; d++) {
      const dayLbl = document.createElement('div');
      dayLbl.className = 'pg-day';
      dayLbl.textContent = d === 1 || d % 5 === 0 || d === 31 ? String(d) : '';
      dayLbl.setAttribute('aria-hidden', 'true');
      grid.appendChild(dayLbl);

      for (let m = 1; m <= 12; m++) {
        const cell = document.createElement('div');
        cell.className = 'pixel';
        if (d > daysInMonth(viewYear, m)) {
          cell.classList.add('invalid');
          cell.setAttribute('aria-hidden', 'true');
          grid.appendChild(cell);
          continue;
        }
        const key = toKey(viewYear, m, d);
        const entry = entries[key];
        const isFuture = key > tKey;
        cell.setAttribute('role', 'gridcell');
        cell.dataset.date = key;
        if (entry) {
          cell.dataset.mood = String(entry.mood);
          if (moodFilter && entry.mood !== moodFilter) cell.classList.add('dimmed');
        } else if (moodFilter && !isFuture) {
          cell.classList.add('dimmed');
        }
        if (isFuture) {
          cell.classList.add('future');
          cell.setAttribute('aria-disabled', 'true');
        } else {
          cell.tabIndex = key === selectedDate ? 0 : -1;
          cell.onclick = () => selectDate(key);
          cell.onkeydown = e => handleGridKey(e, key);
        }
        if (key === tKey) cell.classList.add('today');
        if (key === selectedDate) cell.classList.add('selected');

        const label = entry
          ? `${key} · ${tr('mood' + entry.mood)}${entry.tags.length ? ' · ' + entry.tags.map(presetLabel).join(', ') : ''}`
          : `${key} · ${tr('noEntryYet')}`;
        cell.title = label;
        cell.setAttribute('aria-label', label);
        grid.appendChild(cell);
      }
    }
  }

  function handleGridKey(e, key) {
    let next = null;
    if (e.key === 'ArrowUp') next = shiftDate(key, -1);
    else if (e.key === 'ArrowDown') next = shiftDate(key, 1);
    else if (e.key === 'ArrowLeft') next = shiftDate(key, -30);
    else if (e.key === 'ArrowRight') next = shiftDate(key, 30);
    else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      selectDate(key);
      return;
    }
    if (next && next <= todayKey()) {
      e.preventDefault();
      selectDate(next);
      requestAnimationFrame(() => {
        const target = el('pixelGrid').querySelector(`[data-date="${next}"]`);
        if (target) target.focus({ preventScroll: true });
      });
    }
  }

  function renderMonthGrid() {
    el('monthHeading').textContent = formatMonthHeading(viewYear, viewMonth);
    const grid = el('monthGrid');
    grid.replaceChildren();
    const dows = tr('dowNames').split('|');
    for (const d of dows) {
      const h = document.createElement('div');
      h.className = 'mg-dow';
      h.textContent = d;
      grid.appendChild(h);
    }

    const first = new Date(viewYear, viewMonth - 1, 1);
    const startOffset = (first.getDay() + 6) % 7; // Monday start
    for (let i = 0; i < startOffset; i++) {
      const pad = document.createElement('div');
      pad.className = 'mg-pad';
      grid.appendChild(pad);
    }

    const total = daysInMonth(viewYear, viewMonth);
    const tKey = todayKey();
    for (let d = 1; d <= total; d++) {
      const key = toKey(viewYear, viewMonth, d);
      const entry = entries[key];
      const isFuture = key > tKey;
      const cell = document.createElement('div');
      cell.className = 'mg-cell';
      cell.setAttribute('role', 'gridcell');
      cell.dataset.date = key;
      if (entry) {
        cell.dataset.mood = String(entry.mood);
        if (moodFilter && entry.mood !== moodFilter) cell.classList.add('dimmed');
      } else if (moodFilter && !isFuture) {
        cell.classList.add('dimmed');
      }
      if (isFuture) {
        cell.classList.add('future');
        cell.setAttribute('aria-disabled', 'true');
      } else {
        cell.tabIndex = key === selectedDate ? 0 : -1;
        cell.onclick = () => selectDate(key, false);
      }
      if (key === tKey) cell.classList.add('today');
      if (key === selectedDate) cell.classList.add('selected');

      const num = document.createElement('span');
      num.textContent = String(d);
      cell.appendChild(num);
      if (entry && (entry.tags.length || entry.note)) {
        const dot = document.createElement('span');
        dot.className = 'mg-dot';
        dot.setAttribute('aria-hidden', 'true');
        cell.appendChild(dot);
      }
      cell.setAttribute('aria-label', entry ? `${key} · ${tr('mood' + entry.mood)}` : `${key} · ${tr('noEntryYet')}`);
      grid.appendChild(cell);
    }
  }

  function renderCaption() {
    const cap = el('selectedCaption');
    cap.replaceChildren();
    const entry = entries[selectedDate];
    const dateStrong = document.createElement('strong');
    dateStrong.dir = 'ltr';
    dateStrong.textContent = selectedDate;
    cap.appendChild(dateStrong);

    if (!entry) {
      const empty = document.createElement('span');
      empty.className = 'caption-muted';
      empty.textContent = tr('noEntryYet');
      cap.appendChild(empty);
      return;
    }

    const sw = document.createElement('span');
    sw.className = 'swatch swatch-' + entry.mood;
    const moodTxt = document.createElement('span');
    moodTxt.textContent = tr('mood' + entry.mood);
    cap.append(sw, moodTxt);

    if (entry.demo) {
      const badge = document.createElement('span');
      badge.className = 'caption-tag';
      badge.textContent = tr('sampleTag');
      cap.appendChild(badge);
    }
    for (const tag of entry.tags) {
      const t = document.createElement('span');
      t.className = 'caption-tag';
      t.textContent = presetLabel(tag);
      cap.appendChild(t);
    }
    if (entry.note) {
      const n = document.createElement('span');
      n.className = 'caption-muted';
      n.textContent = '— ' + entry.note;
      cap.appendChild(n);
    }
  }

  function computeStreak() {
    let cursor = todayKey();
    if (!entries[cursor]) cursor = shiftDate(cursor, -1);
    let streak = 0;
    while (entries[cursor]) {
      streak++;
      cursor = shiftDate(cursor, -1);
      if (streak > 5000) break;
    }
    return streak;
  }

  function renderStats(yearItems) {
    const count = yearItems.length;
    el('statLogged').textContent = String(count);
    el('statStreak').textContent = String(computeStreak());

    if (count === 0) {
      el('statAvg').textContent = '—';
      el('statTopTag').textContent = '—';
    } else {
      let sum = 0;
      const tagFreq = new Map();
      const moodCounts = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };
      for (const [, v] of yearItems) {
        sum += v.mood;
        moodCounts[v.mood]++;
        for (const tag of v.tags) {
          const norm = tag.toLowerCase();
          tagFreq.set(norm, { raw: tag, count: (tagFreq.get(norm)?.count || 0) + 1 });
        }
      }
      el('statAvg').textContent = (sum / count).toFixed(1);
      let top = null;
      for (const info of tagFreq.values()) {
        if (!top || info.count > top.count) top = info;
      }
      el('statTopTag').textContent = top ? presetLabel(top.raw) : '—';

      const dist = el('distributionBar');
      dist.replaceChildren();
      for (let m = 1; m <= 5; m++) {
        if (!moodCounts[m]) continue;
        const seg = document.createElement('div');
        seg.className = 'dist-seg';
        seg.dataset.mood = String(m);
        seg.style.flexGrow = String(moodCounts[m]);
        dist.appendChild(seg);
      }
      return;
    }
    el('distributionBar').replaceChildren();
  }

  function renderChart() {
    const maxYear = parseKey(todayKey()).y;
    el('heatmapHeading').textContent = String(viewYear);
    el('nextYear').disabled = viewYear >= maxYear;
    el('prevYear').disabled = viewYear <= 1970;

    el('viewYearBtn').classList.toggle('active', viewMode === 'year');
    el('viewYearBtn').setAttribute('aria-selected', String(viewMode === 'year'));
    el('viewMonthBtn').classList.toggle('active', viewMode === 'month');
    el('viewMonthBtn').setAttribute('aria-selected', String(viewMode === 'month'));
    el('yearView').hidden = viewMode !== 'year';
    el('monthView').hidden = viewMode !== 'month';

    const yearItems = getYearEntries(viewYear);
    renderLegend(yearItems);
    if (viewMode === 'year') renderYearGrid();
    else renderMonthGrid();
    renderCaption();
    renderStats(yearItems);
  }

  function renderAll() {
    renderHeader();
    renderSampleBanner();
    renderLogger();
    renderChart();
  }

  // Export JSON backup
  function exportJson() {
    const payload = {
      app: APP_ID,
      schema: 1,
      exportedAt: new Date().toISOString(),
      entries
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.setAttribute('href', url);
    a.download = `${APP_ID}-backup-${todayKey()}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast(tr('exportedJsonToast'));
  }

  // Import JSON backup safely with Undo snapshot
  function triggerImport() {
    const input = el('importFile');
    input.value = '';
    input.click();
  }

  function handleImportFile(file) {
    if (!file) return;
    if (file.size > MAX_IMPORT_BYTES) {
      showToast(tr('importTooLargeToast'), 2600);
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result || ''));
        const candidate = parsed && typeof parsed === 'object' && !Array.isArray(parsed)
          ? (parsed.entries && typeof parsed.entries === 'object' ? parsed.entries : parsed)
          : null;
        if (!candidate) throw Error('invalid');
        const cleaned = cleanEntriesMap(candidate);
        const importedCount = Object.keys(cleaned).length;
        if (importedCount === 0) throw Error('empty');

        const prev = entries;
        const prevDismissed = sampleDismissed;
        offerUndo(`${tr('importedToast')} ${importedCount}`, prev, prevDismissed);
        // Merge incoming entries over current entries; keep non-demo user data intact
        entries = { ...entries, ...cleaned };
        sampleDismissed = true;
        persistData();
        syncDraftFromSelectedDate();
        renderAll();
        showToast(`${tr('importedToast')} ${importedCount} ${tr('entriesUnit')}`);
      } catch {
        showToast(tr('importFailedToast'), 2600);
      }
    };
    reader.readAsText(file);
  }

  // Export clean Year-in-Pixels PNG poster (strictly NO private notes or tags)
  function exportYearPng() {
    const W = 1080;
    const H = 1350;
    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Cream linen stationery background
    ctx.fillStyle = '#f5f3ec';
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#fffef9';
    ctx.strokeStyle = '#dfdcd2';
    ctx.lineWidth = 3;
    const cardX = 56, cardY = 56, cardW = W - 112, cardH = H - 112;
    ctx.beginPath();
    ctx.roundRect(cardX, cardY, cardW, cardH, 28);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#243028';
    ctx.font = '600 44px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText(`${tr('appTitle')} · ${viewYear}`, cardX + 56, cardY + 86);

    ctx.fillStyle = '#59645b';
    ctx.font = '400 22px system-ui, -apple-system, sans-serif';
    ctx.fillText(tr('pngSubtitle'), cardX + 56, cardY + 124);

    // Draw 12x31 matrix
    const months = tr('monthNames').split('|');
    const gridLeft = cardX + 94;
    const gridTop = cardY + 195;
    const cellW = 58;
    const cellH = 26;
    const gapX = 11;
    const gapY = 5;

    ctx.textAlign = 'center';
    ctx.font = '600 18px system-ui, -apple-system, sans-serif';
    ctx.fillStyle = '#59645b';
    for (let m = 0; m < 12; m++) {
      ctx.fillText(months[m] || String(m + 1), gridLeft + m * (cellW + gapX) + cellW / 2, gridTop - 16);
    }

    const tKey = todayKey();
    for (let d = 1; d <= 31; d++) {
      const y = gridTop + (d - 1) * (cellH + gapY);
      if (d === 1 || d % 5 === 0 || d === 31) {
        ctx.textAlign = 'right';
        ctx.fillStyle = '#59645b';
        ctx.font = '500 16px system-ui, -apple-system, sans-serif';
        ctx.fillText(String(d), gridLeft - 14, y + cellH - 6);
      }
      for (let m = 1; m <= 12; m++) {
        if (d > daysInMonth(viewYear, m)) continue;
        const x = gridLeft + (m - 1) * (cellW + gapX);
        const key = toKey(viewYear, m, d);
        const entry = entries[key];
        ctx.fillStyle = entry
          ? MOOD_COLORS[entry.mood]
          : (key > tKey ? '#f3f0e8' : '#ece9e0');
        ctx.beginPath();
        ctx.roundRect(x, y, cellW, cellH, 6);
        ctx.fill();
      }
    }

    // Legend & stats summary footer (strictly no notes/tags)
    const yearItems = getYearEntries(viewYear);
    const avg = yearItems.length
      ? (yearItems.reduce((s, [, v]) => s + v.mood, 0) / yearItems.length).toFixed(1)
      : '—';
    const footY = gridTop + 31 * (cellH + gapY) + 34;

    ctx.textAlign = 'left';
    let lx = cardX + 56;
    for (let m = 1; m <= 5; m++) {
      ctx.fillStyle = MOOD_COLORS[m];
      ctx.beginPath();
      ctx.roundRect(lx, footY, 20, 20, 5);
      ctx.fill();
      ctx.fillStyle = '#243028';
      ctx.font = '500 18px system-ui, -apple-system, sans-serif';
      const txt = tr('mood' + m);
      ctx.fillText(txt, lx + 28, footY + 16);
      lx += 48 + ctx.measureText(txt).width + 20;
    }

    ctx.fillStyle = '#59645b';
    ctx.font = '500 21px system-ui, -apple-system, sans-serif';
    ctx.fillText(
      `${tr('pngLogged')}: ${yearItems.length}   ·   ${tr('pngAvg')}: ${avg}   ·   ${tr('pngStreak')}: ${computeStreak()}`,
      cardX + 56,
      footY + 66
    );

    canvas.toBlob(blob => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.setAttribute('href', url);
      a.download = `${APP_ID}-${viewYear}.png`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToast(tr('exportedPngToast'));
    }, 'image/png');
  }

  // Event wiring
  languageSelect.onchange = () => {
    langChoice = matchLanguage(languageSelect.value);
    if (langChoice) writeStorage(LANG_KEY, langChoice);
    else removeStorage(LANG_KEY);
    if (location.protocol !== 'file:') {
      const url = new URL(location.href);
      url.searchParams.delete('lang');
      history.replaceState(null, '', url);
    }
    renderAll();
  };
  window.addEventListener('languagechange', () => {
    if (!langChoice) renderAll();
  });

  el('help').onclick = () => document.querySelector('dialog').showModal();

  el('clearSample').onclick = () => {
    const prev = entries;
    const prevDismissed = sampleDismissed;
    const kept = {};
    for (const [k, v] of Object.entries(entries)) {
      if (!v.demo) kept[k] = v;
    }
    offerUndo(tr('sampleClearedToast'), prev, prevDismissed);
    entries = kept;
    sampleDismissed = true;
    persistData();
    syncDraftFromSelectedDate();
    renderAll();
  };

  el('undoAction').onclick = applyUndo;

  el('prevDay').onclick = () => selectDate(shiftDate(selectedDate, -1));
  el('nextDay').onclick = () => selectDate(shiftDate(selectedDate, 1));
  el('jumpToday').onclick = () => selectDate(todayKey());
  el('pickDateBtn').onclick = () => {
    const picker = el('datePicker');
    if (typeof picker.showPicker === 'function') {
      try { picker.showPicker(); return; } catch {}
    }
    picker.focus();
    picker.click();
  };
  el('datePicker').onchange = () => {
    if (el('datePicker').value) selectDate(el('datePicker').value);
  };

  el('customTagForm').onsubmit = e => {
    e.preventDefault();
    const input = el('customTagInput');
    const clean = input.value.trim().slice(0, MAX_TAG_LEN);
    if (!clean) return;
    if (draftTags.some(t => t.toLowerCase() === clean.toLowerCase())) {
      showToast(tr('tagDuplicate'));
      return;
    }
    if (draftTags.length >= MAX_TAGS) {
      showToast(tr('tagLimitReached'));
      return;
    }
    draftTags.push(clean);
    input.value = '';
    if (draftMood) saveCurrentEntry(false);
    else renderLogger();
  };

  el('noteInput').addEventListener('input', () => {
    dirtyNote = true;
    el('noteState').textContent = tr('unsavedNote');
  });
  el('noteInput').addEventListener('keydown', e => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      saveCurrentEntry(true);
    }
  });
  el('saveEntryBtn').onclick = () => saveCurrentEntry(true);
  el('removeEntryBtn').onclick = removeCurrentEntry;

  el('prevYear').onclick = () => {
    if (viewYear <= 1970) return;
    viewYear--;
    renderChart();
  };
  el('nextYear').onclick = () => {
    const maxYear = parseKey(todayKey()).y;
    if (viewYear >= maxYear) return;
    viewYear++;
    renderChart();
  };

  el('viewYearBtn').onclick = () => {
    viewMode = 'year';
    renderChart();
  };
  el('viewMonthBtn').onclick = () => {
    viewMode = 'month';
    const pk = parseKey(selectedDate);
    if (pk && pk.y === viewYear) viewMonth = pk.m;
    renderChart();
  };

  el('prevMonth').onclick = () => {
    viewMonth--;
    if (viewMonth < 1) { viewMonth = 12; viewYear = Math.max(1970, viewYear - 1); }
    renderChart();
  };
  el('nextMonth').onclick = () => {
    const t = parseKey(todayKey());
    if (viewYear === t.y && viewMonth >= t.m) return;
    viewMonth++;
    if (viewMonth > 12) { viewMonth = 1; viewYear = Math.min(t.y, viewYear + 1); }
    renderChart();
  };

  el('exportJsonBtn').onclick = exportJson;
  el('dlgExportJson').onclick = exportJson;
  el('importJsonBtn').onclick = triggerImport;
  el('dlgImportJson').onclick = triggerImport;
  el('exportPngBtn').onclick = exportYearPng;
  el('dlgExportPng').onclick = exportYearPng;
  el('importFile').onchange = () => {
    handleImportFile(el('importFile').files?.[0]);
  };

  let clearArmed = false;
  let clearArmTimer = 0;
  function resetClearArm() {
    clearArmed = false;
    clearTimeout(clearArmTimer);
    const btn = el('dlgClearAll');
    if (btn) btn.textContent = tr('clearAll');
  }
  el('dlgClearAll').onclick = () => {
    if (!Object.keys(entries).length) return;
    if (!clearArmed) {
      clearArmed = true;
      el('dlgClearAll').textContent = tr('clearAllArmed');
      clearTimeout(clearArmTimer);
      clearArmTimer = setTimeout(resetClearArm, 4000);
      return;
    }
    resetClearArm();
    const prev = entries;
    const prevDismissed = sampleDismissed;
    offerUndo(tr('clearedAllToast'), prev, prevDismissed);
    entries = {};
    sampleDismissed = true;
    persistData();
    syncDraftFromSelectedDate();
    renderAll();
    document.querySelector('dialog').close();
  };
  document.querySelector('dialog').addEventListener('close', resetClearArm);

  loadInitialData();
  initial = {...entries};
  syncDraftFromSelectedDate();
  renderAll();
})();
