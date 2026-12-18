/*
 * Nhắn Tin Fanpage
 * Gửi tin nhắn tới những người đã nhắn tin cho Fanpage, qua Messenger API chính thức
 * (Graph API: /{page-id}/conversations và /{page-id}/messages).
 * Toàn bộ chạy trên trình duyệt của bạn; token chỉ gửi tới graph.facebook.com.
 */
'use strict';

(() => {
  // ------------------------------------------------------------------ tiện ích
  const $ = (sel, root = document) => root.querySelector(sel);
  const HOUR = 3600e3;
  const DAY = 24 * HOUR;
  const MAX_TEXT = 2000;
  const MAX_CONVS = 5000;
  const MAX_LOG = 1000;

  const store = {
    get(key, fallback) {
      try {
        const raw = localStorage.getItem(key);
        return raw == null ? fallback : JSON.parse(raw);
      } catch { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* bộ nhớ đầy hoặc bị chặn */ }
    },
    del(key) {
      try { localStorage.removeItem(key); } catch { /* bỏ qua */ }
    },
  };

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }

  function fmtTime(ts) {
    if (!ts) return '';
    const d = new Date(ts);
    const pad = (n) => String(n).padStart(2, '0');
    return `${pad(d.getHours())}:${pad(d.getMinutes())} ${pad(d.getDate())}/${pad(d.getMonth() + 1)}`;
  }

  function fmtAgo(ts) {
    if (!ts) return '';
    const diff = Date.now() - ts;
    if (diff < 60e3) return 'vừa xong';
    if (diff < HOUR) return `${Math.floor(diff / 60e3)} phút trước`;
    if (diff < DAY) return `${Math.floor(diff / HOUR)} giờ trước`;
    if (diff < 30 * DAY) return `${Math.floor(diff / DAY)} ngày trước`;
    return fmtTime(ts);
  }

  function fmtDuration(sec) {
    sec = Math.max(0, Math.round(sec));
    if (sec < 60) return `${sec} giây`;
    const m = Math.floor(sec / 60);
    if (m < 60) return `${m} phút`;
    return `${Math.floor(m / 60)} giờ ${m % 60} phút`;
  }

  function normalizeVersion(v) {
    const m = String(v || '').trim().match(/^v?(\d+)(?:\.(\d+))?$/i);
    return m ? `v${m[1]}.${m[2] || '0'}` : 'v26.0';
  }

  let toastTimer = 0;
  function toast(msg, kind = '') {
    const t = $('#toast');
    t.textContent = msg;
    t.className = `toast ${kind}`;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.hidden = true; }, kind === 'error' ? 6000 : 3500);
  }

  function setStatus(node, msg, kind = 'info') {
    node.textContent = msg || '';
    node.className = `status ${kind}`;
  }

  // ------------------------------------------------------------------ trạng thái
  const state = {
    version: 'v26.0',
    token: '',            // token người dùng dán vào (user hoặc page)
    page: null,           // { id, name, token }
    convs: [],            // hội thoại đã tải
    selected: new Set(),  // PSID đã chọn
    history: {},          // { psid: thời điểm gửi thành công gần nhất }
    log: [],              // nhật ký gửi
    sending: false,
    stopRequested: false,
    loading: false,
    previewSeed: 0,
  };

  const KEYS = {
    settings: 'ntf_settings',
    auth: 'ntf_auth',
    templates: 'ntf_templates',
    draft: 'ntf_draft',
    history: (pageId) => `ntf_history_${pageId}`,
    log: (pageId) => `ntf_log_${pageId}`,
  };

  // ------------------------------------------------------------------ Graph API
  class GraphError extends Error {
    constructor(err = {}, httpStatus = 0) {
      super(err.message || 'Lỗi không xác định');
      this.code = err.code;
      this.subcode = err.error_subcode;
      this.userMsg = err.error_user_msg;
      this.httpStatus = httpStatus;
    }
  }

  function graphUrl(path, params = {}) {
    const url = new URL(`https://graph.facebook.com/${state.version}/${String(path).replace(/^\/+/, '')}`);
    for (const [k, v] of Object.entries(params)) {
      if (v != null && v !== '') url.searchParams.set(k, v);
    }
    return url.toString();
  }

  async function graphFetch(url, options) {
    let res;
    try {
      res = await fetch(url, { ...options, cache: 'no-store', referrerPolicy: 'no-referrer' });
    } catch {
      throw new GraphError({ message: 'Không kết nối được tới Facebook. Kiểm tra mạng rồi thử lại.', code: -1 });
    }
    let data = null;
    try { data = await res.json(); } catch { /* không phải JSON */ }
    if (!res.ok || (data && data.error)) {
      throw new GraphError((data && data.error) || { message: `Facebook trả về lỗi HTTP ${res.status}` }, res.status);
    }
    return data || {};
  }

  function graphGet(path, params, token) {
    return graphFetch(graphUrl(path, { ...params, access_token: token }));
  }

  // Gửi dạng form (application/x-www-form-urlencoded) để trình duyệt không cần preflight CORS.
  function graphPost(path, params, token) {
    const body = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...params, access_token: token })) {
      if (v == null || v === '') continue;
      body.set(k, typeof v === 'string' ? v : JSON.stringify(v));
    }
    return graphFetch(graphUrl(path), { method: 'POST', body });
  }

  function isOutsideWindow(e) {
    return e.subcode === 2018278 || e.subcode === 2018065 || /outside of allowed window/i.test(e.message || '');
  }

  function isRateLimit(e) {
    return [4, 17, 32, 613].includes(e.code) || e.subcode === 2018022;
  }

  function errorText(e) {
    if (!(e instanceof GraphError)) return e && e.message ? e.message : String(e);
    const code = e.code;
    const raw = e.userMsg || e.message || '';
    const suffix = code != null && code !== -1 ? ` (mã ${code}${e.subcode ? '/' + e.subcode : ''})` : '';
    if (code === -1) return raw;
    if (code === 190 && /page access token/i.test(raw)) {
      return 'Cần Page Access Token cho thao tác này. Hãy dán token người dùng để app tự lấy token page, hoặc dán đúng token của page.' + suffix;
    }
    if (code === 190) return 'Token đã hết hạn hoặc không hợp lệ. Hãy lấy token mới rồi kết nối lại.' + suffix;
    if (isOutsideWindow(e)) return 'Ngoài khung cho phép: người này nhắn page đã quá 24 giờ (hoặc quá 7 ngày với thẻ nhân viên).' + suffix;
    if (code === 551 || e.subcode === 1545041) return 'Người này hiện không nhận được tin (đã chặn page hoặc tài khoản không còn khả dụng).' + suffix;
    if (isRateLimit(e)) return 'Facebook đang giới hạn tốc độ gửi. Hãy đợi một lúc rồi gửi tiếp và tăng thời gian chờ giữa các tin.' + suffix;
    if (code === 368) return 'Page đang bị Facebook tạm chặn hành động này (thường do gửi quá nhiều hoặc bị báo cáo spam).' + suffix;
    if (code === 100 && e.subcode === 2018001) return 'Không tìm thấy người nhận này.' + suffix;
    if (code === 200 || code === 230 || code === 10 || code === 3) {
      return `Thiếu quyền: app/token cần quyền pages_messaging (và được duyệt để nhắn cho khách thật). Facebook báo: ${raw}` + suffix;
    }
    if (code === 100 && /\(conversations\)/i.test(raw)) {
      return 'Token này không phải token của Page. Hãy dùng Page Access Token, hoặc token người dùng để app tự lấy token page.' + suffix;
    }
    return raw + suffix;
  }

  // Lỗi khiến việc gửi phải dừng hẳn (không chỉ lỗi với một người).
  function isFatal(e) {
    if (!(e instanceof GraphError)) return true;
    if (isOutsideWindow(e)) return false;
    if (e.code === 551 || e.subcode === 1545041 || (e.code === 100 && e.subcode === 2018001)) return false;
    return e.code === -1 || e.code === 190 || isRateLimit(e) || e.code === 368 ||
      e.code === 200 || e.code === 230 || e.code === 10 || e.code === 3;
  }

  // ------------------------------------------------------------------ cài đặt
  function loadSettings() {
    const s = store.get(KEYS.settings, {});
    state.version = normalizeVersion(s.version || 'v26.0');
    $('#apiVersion').value = state.version;
    if (typeof s.remember === 'boolean') $('#rememberToken').checked = s.remember;
    if (s.range != null) $('#rangeSelect').value = String(s.range);
    if (s.filter) $('#filterSelect').value = s.filter;
    if (typeof s.hideSent === 'boolean') $('#hideSent').checked = s.hideSent;
    if (s.mode) $('#sendMode').value = s.mode;
    if (s.delayMin) $('#delayMin').value = s.delayMin;
    if (s.delayMax) $('#delayMax').value = s.delayMax;
    const draft = store.get(KEYS.draft, null);
    if (draft) {
      $('#msgText').value = draft.text || '';
      $('#imageUrl').value = draft.image || '';
    }
  }

  function saveSettings() {
    store.set(KEYS.settings, {
      version: state.version,
      remember: $('#rememberToken').checked,
      range: $('#rangeSelect').value,
      filter: $('#filterSelect').value,
      hideSent: $('#hideSent').checked,
      mode: $('#sendMode').value,
      delayMin: $('#delayMin').value,
      delayMax: $('#delayMax').value,
    });
  }

  function saveAuth() {
    if ($('#rememberToken').checked && state.page) {
      store.set(KEYS.auth, { token: state.token, page: state.page });
    } else {
      store.del(KEYS.auth);
    }
  }

  // ------------------------------------------------------------------ tab
  function showTab(name) {
    document.querySelectorAll('.tabs [role="tab"]').forEach((b) => {
      b.setAttribute('aria-selected', String(b.dataset.tab === name));
    });
    document.querySelectorAll('.panel').forEach((p) => { p.hidden = p.id !== `tab-${name}`; });
    if (name === 'compose') { renderPreview(); renderSendSummary(); }
    if (name === 'log') renderLog();
    window.scrollTo({ top: 0 });
  }

  // ------------------------------------------------------------------ kết nối
  async function connect() {
    const token = $('#tokenInput').value.trim().replace(/\s+/g, '');
    const statusEl = $('#connectStatus');
    if (!token) { setStatus(statusEl, 'Hãy dán access token vào ô trên.', 'error'); return; }
    state.version = normalizeVersion($('#apiVersion').value);
    $('#apiVersion').value = state.version;
    saveSettings();

    const btn = $('#connectBtn');
    btn.disabled = true;
    $('#pagePicker').hidden = true;
    setStatus(statusEl, 'Đang kiểm tra token…');
    try {
      // Trường "category" chỉ có ở Page: thành công nghĩa là token của Page.
      let asPage = null;
      try {
        asPage = await graphGet('me', { fields: 'id,name,category' }, token);
      } catch (e) {
        if (e.code === 190 || e.code === -1) throw e;
      }

      state.token = token;
      if (asPage && asPage.category) {
        usePage({ id: asPage.id, name: asPage.name, token });
        return;
      }

      // Token người dùng: lấy danh sách page người này quản lý.
      const me = await graphGet('me', { fields: 'id,name' }, token);
      const pages = [];
      let url = graphUrl('me/accounts', { fields: 'id,name,access_token,tasks', limit: 100, access_token: token });
      while (url && pages.length < 500) {
        const res = await graphFetch(url);
        pages.push(...(res.data || []).filter((p) => p.access_token));
        url = res.paging && res.paging.next;
      }
      if (!pages.length) {
        throw new Error(`Đã đăng nhập là ${me.name}, nhưng không thấy page nào. Token cần quyền pages_show_list và bạn phải là quản trị viên của page.`);
      }
      if (pages.length === 1) {
        usePage({ id: pages[0].id, name: pages[0].name, token: pages[0].access_token });
        return;
      }
      const sel = $('#pageSelect');
      sel.replaceChildren(...pages.map((p) => {
        const o = el('option', '', p.name);
        o.value = p.id;
        o.dataset.token = p.access_token;
        return o;
      }));
      $('#pagePicker').hidden = false;
      setStatus(statusEl, `Xin chào ${me.name}. Chọn page muốn nhắn tin.`, 'ok');
    } catch (e) {
      setStatus(statusEl, errorText(e), 'error');
    } finally {
      btn.disabled = false;
    }
  }

  function usePage(page) {
    state.page = page;
    state.convs = [];
    state.selected.clear();
    state.history = store.get(KEYS.history(page.id), {});
    state.log = store.get(KEYS.log(page.id), []);
    saveAuth();
    $('#pagePicker').hidden = true;
    $('#pageChip').hidden = false;
    $('#pageChipName').textContent = page.name;
    setStatus($('#connectStatus'), `Đã kết nối page “${page.name}”.`, 'ok');
    renderList();
    renderLog();
    toast(`Đã kết nối page ${page.name}`, 'ok');
    showTab('recipients');
    loadConversations();
  }

  function logout() {
    if (state.sending) { toast('Đang gửi tin, hãy dừng trước.', 'error'); return; }
    store.del(KEYS.auth);
    state.token = '';
    state.page = null;
    state.convs = [];
    state.selected.clear();
    $('#tokenInput').value = '';
    $('#pageChip').hidden = true;
    $('#pagePicker').hidden = true;
    setStatus($('#connectStatus'), 'Đã xoá token khỏi thiết bị.', 'info');
    renderList();
  }

  // ------------------------------------------------------------------ hội thoại
  function parseConversation(c) {
    const pageId = state.page.id;
    const participants = (c.participants && c.participants.data) || [];
    const customer = participants.find((p) => p.id !== pageId) || {};
    const messages = (c.messages && c.messages.data) || [];
    // Tin nhắn được trả về từ mới đến cũ: tìm tin gần nhất do khách gửi.
    const lastIncoming = messages.find((m) => m.from && m.from.id !== pageId);
    return {
      id: c.id,
      psid: customer.id,
      name: customer.name || 'Người dùng Facebook',
      snippet: c.snippet || '',
      updated: Date.parse(c.updated_time) || 0,
      unread: c.unread_count || 0,
      lastIn: lastIncoming ? Date.parse(lastIncoming.created_time) : null,
    };
  }

  function windowOf(c) {
    if (!c.lastIn) return 'unknown';
    const age = Date.now() - c.lastIn;
    if (age <= DAY) return 'w24';
    if (age <= 7 * DAY) return 'w7';
    return 'old';
  }

  async function loadConversations() {
    if (!state.page) { toast('Hãy kết nối page trước.', 'error'); showTab('connect'); return; }
    if (state.loading) return;
    state.loading = true;
    const statusEl = $('#loadStatus');
    const btn = $('#loadBtn');
    btn.disabled = true;
    saveSettings();

    const days = Number($('#rangeSelect').value);
    const cutoff = days ? Date.now() - days * DAY : 0;
    const out = [];
    const seen = new Set();
    setStatus(statusEl, 'Đang tải hội thoại…');
    try {
      let url = graphUrl(`${state.page.id}/conversations`, {
        platform: 'messenger',
        fields: 'participants,updated_time,snippet,unread_count,messages.limit(10){from,created_time}',
        limit: 25,
        access_token: state.page.token,
      });
      let reachedCutoff = false;
      while (url && !reachedCutoff && out.length < MAX_CONVS) {
        const res = await graphFetch(url);
        for (const raw of res.data || []) {
          const c = parseConversation(raw);
          if (cutoff && c.updated && c.updated < cutoff) { reachedCutoff = true; break; }
          if (!c.psid || seen.has(c.psid)) continue;
          seen.add(c.psid);
          out.push(c);
        }
        url = res.paging && res.paging.next;
        setStatus(statusEl, `Đang tải… đã có ${out.length} hội thoại`);
      }
      state.convs = out;
      // Giữ lại lựa chọn cũ nếu người đó vẫn còn trong danh sách.
      for (const psid of [...state.selected]) if (!seen.has(psid)) state.selected.delete(psid);
      const n24 = out.filter((c) => windowOf(c) === 'w24').length;
      setStatus(statusEl, `Đã tải ${out.length} hội thoại, trong đó ${n24} người nhắn page trong 24 giờ qua.`, 'ok');
    } catch (e) {
      state.convs = out;
      setStatus(statusEl, errorText(e), 'error');
    } finally {
      state.loading = false;
      btn.disabled = false;
      renderList();
    }
  }

  function wasSentRecently(c) {
    const t = state.history[c.psid];
    return Boolean(t && Date.now() - t < DAY);
  }

  function visibleConvs() {
    const q = $('#searchInput').value.trim().toLocaleLowerCase('vi');
    const filter = $('#filterSelect').value;
    const hideSent = $('#hideSent').checked;
    return state.convs.filter((c) => {
      if (q && !c.name.toLocaleLowerCase('vi').includes(q)) return false;
      if (hideSent && wasSentRecently(c)) return false;
      const w = windowOf(c);
      switch (filter) {
        case 'w24': return w === 'w24';
        case 'w7': return w === 'w7';
        case 'old': return w === 'old' || w === 'unknown';
        case 'unread': return c.unread > 0;
        default: return true;
      }
    });
  }

  const WINDOW_LABEL = { w24: 'Trong 24 giờ', w7: '24 giờ – 7 ngày', old: 'Quá 7 ngày', unknown: 'Chưa rõ' };

  function renderList() {
    const list = $('#convList');
    const items = visibleConvs();
    const frag = document.createDocumentFragment();
    for (const c of items) {
      const li = el('li');
      const label = el('label', 'conv');
      const cb = el('input');
      cb.type = 'checkbox';
      cb.checked = state.selected.has(c.psid);
      cb.dataset.psid = c.psid;
      cb.setAttribute('aria-label', `Chọn ${c.name}`);
      const initial = (c.name.trim().split(/\s+/).pop() || '?').charAt(0).toLocaleUpperCase('vi');
      const avatar = el('span', 'avatar', initial);
      const meta = el('span', 'meta');
      meta.append(el('span', 'name', c.name), el('span', 'snip', c.snippet));
      const side = el('span', 'side');
      const w = windowOf(c);
      side.append(el('span', 'time', c.lastIn ? `Khách nhắn ${fmtAgo(c.lastIn)}` : fmtAgo(c.updated)));
      side.append(el('span', `tag ${w}`, WINDOW_LABEL[w]));
      if (c.unread) side.append(el('span', 'tag unread', 'Chưa đọc'));
      if (state.history[c.psid]) side.append(el('span', 'tag sent', `Đã gửi ${fmtTime(state.history[c.psid])}`));
      label.append(cb, avatar, meta, side);
      li.append(label);
      frag.append(li);
    }
    list.replaceChildren(frag);

    const empty = $('#convEmpty');
    if (!state.page) {
      empty.textContent = 'Hãy kết nối page ở bước 1.';
    } else if (!state.convs.length) {
      empty.textContent = state.loading ? 'Đang tải…' : 'Chưa có hội thoại. Bấm “Tải hội thoại”.';
    } else {
      empty.textContent = 'Không có hội thoại nào khớp bộ lọc. Thử chọn bộ lọc khác.';
    }
    empty.hidden = items.length > 0;
    renderListSummary(items);
  }

  function renderListSummary(items = visibleConvs()) {
    const shownSelected = items.filter((c) => state.selected.has(c.psid)).length;
    $('#listSummary').textContent = state.convs.length
      ? `Đang hiện ${items.length}/${state.convs.length} hội thoại · đã chọn ${state.selected.size}` +
        (shownSelected !== state.selected.size ? ` (${state.selected.size - shownSelected} người đang bị ẩn bởi bộ lọc)` : '')
      : 'Chưa tải hội thoại.';
    renderCounts();
  }

  function renderCounts() {
    const n = state.selected.size;
    $('#selCountTab').textContent = n;
    $('#selCountBtn').textContent = n;
    renderSendSummary();
  }

  // ------------------------------------------------------------------ soạn tin
  function nameVars(c) {
    const full = ((c && c.name) || '').trim();
    const words = full.split(/\s+/).filter(Boolean);
    return {
      ten: full || 'bạn',
      ten_goi: words.length ? words[words.length - 1] : 'bạn',
      page: (state.page && state.page.name) || '',
    };
  }

  // rand: hàm trả số ngẫu nhiên trong [0,1), cho phép xem trước ổn định.
  function renderMessage(template, c, rand = Math.random) {
    const vars = nameVars(c);
    let s = String(template || '').replace(/\{(ten_goi|ten|page)\}/gi, (_, k) => vars[k.toLowerCase()]);
    s = s.replace(/\{([^{}]*\|[^{}]*)\}/g, (_, group) => {
      const opts = group.split('|');
      return opts[Math.floor(rand() * opts.length)];
    });
    return s.replace(/[ \t]+\n/g, '\n').trim();
  }

  function seededRandom(seed) {
    let x = (seed * 9301 + 49297) % 233280 || 1;
    return () => {
      x = (x * 9301 + 49297) % 233280;
      return x / 233280;
    };
  }

  function selectedConvs() {
    return state.convs.filter((c) => state.selected.has(c.psid));
  }

  function renderPreview() {
    const text = $('#msgText').value;
    $('#charCount').textContent = `${text.length}/${MAX_TEXT}`;
    const first = selectedConvs()[0] || visibleConvs()[0] || { name: 'Nguyễn Văn An' };
    $('#previewName').textContent = first.name;
    const bubble = $('#previewBubble');
    const out = renderMessage(text, first, seededRandom(state.previewSeed + 1));
    const image = $('#imageUrl').value.trim();
    bubble.textContent = out || (image ? '(Chỉ gửi ảnh)' : '(Chưa có nội dung)');
    bubble.classList.toggle('empty-bubble', !out);
    if (image) bubble.textContent += `\n\n[Ảnh: ${image}]`;
  }

  function insertAtCursor(textarea, snippet) {
    const start = textarea.selectionStart ?? textarea.value.length;
    const end = textarea.selectionEnd ?? textarea.value.length;
    textarea.setRangeText(snippet, start, end, 'end');
    textarea.focus();
    textarea.dispatchEvent(new Event('input'));
  }

  function saveDraft() {
    store.set(KEYS.draft, { text: $('#msgText').value, image: $('#imageUrl').value });
  }

  // Mẫu tin
  function loadTemplates() { return store.get(KEYS.templates, []); }

  function renderTemplates(selectId = '') {
    const sel = $('#tplSelect');
    const opts = [el('option', '', '(Chưa chọn mẫu)')];
    opts[0].value = '';
    for (const t of loadTemplates()) {
      const o = el('option', '', t.name);
      o.value = t.id;
      opts.push(o);
    }
    sel.replaceChildren(...opts);
    sel.value = selectId;
  }

  async function saveTemplate() {
    const text = $('#msgText').value.trim();
    if (!text) { toast('Hãy nhập nội dung trước khi lưu mẫu.', 'error'); return; }
    const current = loadTemplates().find((t) => t.id === $('#tplSelect').value);
    const name = window.prompt('Tên mẫu tin:', current ? current.name : text.slice(0, 40));
    if (!name || !name.trim()) return;
    const list = loadTemplates();
    const existing = list.find((t) => t.name === name.trim());
    let id;
    if (existing) {
      existing.text = text;
      id = existing.id;
    } else {
      id = String(Date.now());
      list.push({ id, name: name.trim(), text });
    }
    store.set(KEYS.templates, list);
    renderTemplates(id);
    toast('Đã lưu mẫu tin.', 'ok');
  }

  function deleteTemplate() {
    const id = $('#tplSelect').value;
    if (!id) { toast('Chọn một mẫu để xoá.', 'error'); return; }
    store.set(KEYS.templates, loadTemplates().filter((t) => t.id !== id));
    renderTemplates('');
    toast('Đã xoá mẫu.');
  }

  // ------------------------------------------------------------------ chế độ gửi
  const MODE_NOTES = {
    RESPONSE: ['info', 'Chỉ gửi được cho người đã nhắn page trong 24 giờ qua. Người quá 24 giờ sẽ bị Facebook từ chối và được ghi vào nhật ký.'],
    CONFIRMED_EVENT_UPDATE: ['warn', 'Chỉ dùng để nhắc lịch hẹn hoặc sự kiện mà khách ĐÃ đăng ký. Không dùng cho quảng cáo, khuyến mãi; vi phạm có thể khiến page bị khoá nhắn tin.'],
    POST_PURCHASE_UPDATE: ['warn', 'Chỉ dùng để báo tình trạng đơn hàng khách ĐÃ mua (xác nhận, giao hàng, hoá đơn). Không dùng cho quảng cáo, khuyến mãi.'],
    ACCOUNT_UPDATE: ['warn', 'Chỉ dùng để báo thay đổi về tài khoản/hồ sơ của khách (ví dụ hồ sơ được duyệt). Không dùng cho quảng cáo, khuyến mãi.'],
    HUMAN_AGENT: ['warn', 'Chỉ dành cho nhân viên trả lời câu hỏi của khách trong vòng 7 ngày, và app phải được Facebook duyệt quyền Human Agent. Không dùng để gửi hàng loạt nội dung quảng cáo.'],
  };

  function currentMode() {
    const v = $('#sendMode').value;
    if (v.startsWith('TAG:')) return { type: 'MESSAGE_TAG', tag: v.slice(4), key: v.slice(4) };
    return { type: 'RESPONSE', tag: null, key: 'RESPONSE' };
  }

  function renderModeNote() {
    const [kind, text] = MODE_NOTES[currentMode().key];
    const note = $('#modeNote');
    note.className = `note ${kind}`;
    note.textContent = text;
  }

  function delays() {
    let min = Math.max(1, Number($('#delayMin').value) || 4);
    let max = Math.max(1, Number($('#delayMax').value) || 8);
    if (max < min) [min, max] = [max, min];
    return { min, max };
  }

  function renderSendSummary() {
    const n = state.selected.size;
    const { min, max } = delays();
    const node = $('#sendSummary');
    if (!state.page) { node.textContent = 'Chưa kết nối page.'; return; }
    if (!n) { node.textContent = 'Chưa chọn người nhận. Quay lại bước 2 để chọn.'; return; }
    const outside = currentMode().type === 'RESPONSE'
      ? selectedConvs().filter((c) => windowOf(c) !== 'w24').length : 0;
    node.textContent = `Sẽ gửi tới ${n} người · ước tính khoảng ${fmtDuration(((min + max) / 2) * Math.max(0, n - 1))}` +
      (outside ? ` · ${outside} người đã quá 24 giờ, Facebook nhiều khả năng sẽ từ chối` : '');
  }

  // ------------------------------------------------------------------ hộp thoại xác nhận
  function confirmDialog(title, bodyNodes, okText = 'Đồng ý') {
    const dlg = $('#confirmDlg');
    $('#confirmTitle').textContent = title;
    $('#confirmBody').replaceChildren(...bodyNodes);
    $('#confirmOk').textContent = okText;
    if (typeof dlg.showModal !== 'function') {
      return Promise.resolve(window.confirm(`${title}\n\n${bodyNodes.map((n) => n.textContent).join('\n')}`));
    }
    return new Promise((resolve) => {
      const done = (ok) => {
        $('#confirmOk').onclick = null;
        $('#confirmCancel').onclick = null;
        dlg.onclose = null;
        if (dlg.open) dlg.close();
        resolve(ok);
      };
      $('#confirmOk').onclick = () => done(true);
      $('#confirmCancel').onclick = () => done(false);
      dlg.onclose = () => done(false);
      dlg.showModal();
    });
  }

  // ------------------------------------------------------------------ gửi tin
  let wakeLock = null;
  async function keepAwake(on) {
    try {
      if (on && 'wakeLock' in navigator) wakeLock = await navigator.wakeLock.request('screen');
      else if (!on && wakeLock) { await wakeLock.release(); wakeLock = null; }
    } catch { /* không hỗ trợ */ }
  }

  function updateProgress(done, total, ok, fail, extra = '', kind = 'info') {
    $('#progressFill').style.width = `${total ? Math.round((done / total) * 100) : 0}%`;
    setStatus($('#progressText'), `Đã xử lý ${done}/${total} · thành công ${ok} · lỗi ${fail}${extra ? ' · ' + extra : ''}`, kind);
  }

  async function waitWithCountdown(seconds, onTick) {
    const end = Date.now() + seconds * 1000;
    while (!state.stopRequested && Date.now() < end) {
      onTick(Math.ceil((end - Date.now()) / 1000));
      await sleep(250);
    }
  }

  async function postWithRetry(path, params) {
    try {
      return await graphPost(path, params, state.page.token);
    } catch (e) {
      // Lỗi mạng hoặc lỗi tạm thời của Facebook: thử lại một lần.
      if (e instanceof GraphError && (e.code === -1 || e.code === 1 || e.code === 2)) {
        await sleep(3000);
        return graphPost(path, params, state.page.token);
      }
      throw e;
    }
  }

  function addLog(entry) {
    state.log.unshift(entry);
    if (state.log.length > MAX_LOG) state.log.length = MAX_LOG;
    store.set(KEYS.log(state.page.id), state.log);
  }

  async function startSending() {
    if (state.sending) return;
    if (!state.page) { toast('Hãy kết nối page trước.', 'error'); showTab('connect'); return; }
    const targets = selectedConvs();
    if (!targets.length) { toast('Chưa chọn người nhận nào.', 'error'); showTab('recipients'); return; }
    const template = $('#msgText').value;
    const imageUrl = $('#imageUrl').value.trim();
    if (!template.trim() && !imageUrl) { toast('Hãy nhập nội dung tin nhắn.', 'error'); $('#msgText').focus(); return; }
    if (imageUrl && !/^https:\/\/\S+$/i.test(imageUrl)) { toast('Link ảnh phải bắt đầu bằng https://', 'error'); return; }
    const tooLong = targets.find((c) => renderMessage(template, c).length > MAX_TEXT);
    if (tooLong) { toast(`Tin gửi cho ${tooLong.name} dài quá ${MAX_TEXT} ký tự.`, 'error'); return; }

    const mode = currentMode();
    const { min, max } = delays();
    saveSettings();

    const sample = el('div', 'bubble', renderMessage(template, targets[0]) || '(Chỉ gửi ảnh)');
    const body = [
      el('p', '', `Gửi tới ${targets.length} người từ page “${state.page.name}”.`),
      el('p', 'muted', `Loại tin: ${$('#sendMode').selectedOptions[0].textContent}. Chờ ${min}–${max} giây giữa các tin, ước tính ${fmtDuration(((min + max) / 2) * (targets.length - 1))}.`),
      el('p', 'muted', `Tin mẫu gửi cho ${targets[0].name}:`),
      sample,
    ];
    if (imageUrl) body.push(el('p', 'muted', 'Kèm 1 ảnh sau nội dung chữ.'));
    if (!(await confirmDialog('Xác nhận gửi tin', body, `Gửi ${targets.length} tin`))) return;

    state.sending = true;
    state.stopRequested = false;
    $('#sendBtn').hidden = true;
    $('#stopBtn').hidden = false;
    $('#progressWrap').hidden = false;
    document.querySelectorAll('#connectBtn, #logoutBtn, #loadBtn').forEach((b) => { b.disabled = true; });
    keepAwake(true);

    const base = { messaging_type: mode.type, tag: mode.tag };
    let ok = 0;
    let fail = 0;
    let stopReason = '';
    updateProgress(0, targets.length, ok, fail, 'đang chuẩn bị…');

    try {
      let attachmentId = null;
      if (imageUrl) {
        try {
          const up = await postWithRetry(`${state.page.id}/message_attachments`, {
            message: { attachment: { type: 'image', payload: { url: imageUrl, is_reusable: true } } },
          });
          attachmentId = up.attachment_id;
        } catch (e) {
          stopReason = `Không tải được ảnh lên Facebook: ${errorText(e)}`;
          return;
        }
      }

      for (let i = 0; i < targets.length; i++) {
        if (state.stopRequested) { stopReason = 'Bạn đã dừng gửi.'; break; }
        const c = targets[i];
        const text = renderMessage(template, c);
        updateProgress(i, targets.length, ok, fail, `đang gửi cho ${c.name}`);
        try {
          if (text) {
            await postWithRetry(`${state.page.id}/messages`, { ...base, recipient: { id: c.psid }, message: { text } });
          }
          if (attachmentId) {
            await postWithRetry(`${state.page.id}/messages`, {
              ...base,
              recipient: { id: c.psid },
              message: { attachment: { type: 'image', payload: { attachment_id: attachmentId } } },
            });
          }
          ok++;
          state.history[c.psid] = Date.now();
          store.set(KEYS.history(state.page.id), state.history);
          state.selected.delete(c.psid);
          addLog({ ts: Date.now(), name: c.name, psid: c.psid, ok: true, detail: text || '(ảnh)' });
        } catch (e) {
          fail++;
          addLog({ ts: Date.now(), name: c.name, psid: c.psid, ok: false, detail: errorText(e) });
          if (isFatal(e)) { stopReason = `Đã dừng: ${errorText(e)}`; break; }
        }
        updateProgress(i + 1, targets.length, ok, fail);
        if (i < targets.length - 1 && !state.stopRequested) {
          const wait = min + Math.random() * (max - min);
          await waitWithCountdown(wait, (s) => updateProgress(i + 1, targets.length, ok, fail, `gửi tin tiếp theo sau ${s} giây`));
        }
      }
    } finally {
      state.sending = false;
      state.stopRequested = false;
      keepAwake(false);
      $('#sendBtn').hidden = false;
      $('#stopBtn').hidden = true;
      document.querySelectorAll('#connectBtn, #logoutBtn, #loadBtn').forEach((b) => { b.disabled = false; });
      const kind = !stopReason ? 'ok' : (ok ? 'info' : 'error');
      updateProgress(ok + fail, targets.length, ok, fail, stopReason || 'hoàn tất', kind);
      toast(stopReason || `Xong: ${ok} thành công, ${fail} lỗi.`, stopReason ? 'error' : 'ok');
      renderList();
      renderLog();
    }
  }

  // ------------------------------------------------------------------ nhật ký
  function renderLog() {
    const list = $('#logList');
    const frag = document.createDocumentFragment();
    for (const entry of state.log.slice(0, 300)) {
      const li = el('li', `log-item ${entry.ok ? 'ok' : 'fail'}`);
      li.append(el('span', 'icon', entry.ok ? '✓' : '!'));
      const head = el('span', 'head', entry.name);
      head.append(el('small', '', fmtTime(entry.ts)));
      li.append(head, el('span', 'detail', entry.detail));
      frag.append(li);
    }
    list.replaceChildren(frag);
    $('#logEmpty').hidden = state.log.length > 0;
    const okCount = state.log.filter((e) => e.ok).length;
    $('#logSummary').textContent = state.log.length
      ? `${state.log.length} lượt gửi · ${okCount} thành công · ${state.log.length - okCount} lỗi` +
        (state.log.length > 300 ? ' (hiện 300 lượt gần nhất, xuất CSV để xem đủ)' : '')
      : '';
  }

  function exportCsv() {
    if (!state.log.length) { toast('Nhật ký đang trống.'); return; }
    const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const rows = [['Thời gian', 'Tên', 'PSID', 'Kết quả', 'Nội dung / lỗi']];
    for (const e of state.log) {
      rows.push([new Date(e.ts).toLocaleString('vi-VN'), e.name, e.psid, e.ok ? 'Thành công' : 'Lỗi', e.detail]);
    }
    const csv = '\ufeff' + rows.map((r) => r.map(esc).join(',')).join('\r\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const a = el('a');
    a.href = URL.createObjectURL(blob);
    a.download = `nhat-ky-gui-tin-${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }

  async function clearLog() {
    if (!state.page || !state.log.length) return;
    if (!(await confirmDialog('Xoá nhật ký?', [el('p', '', 'Toàn bộ nhật ký gửi của page này sẽ bị xoá khỏi thiết bị.')], 'Xoá'))) return;
    state.log = [];
    store.del(KEYS.log(state.page.id));
    renderLog();
  }

  async function clearHistory() {
    if (!state.page) return;
    const body = [el('p', '', 'App sẽ quên những ai đã được gửi tin, nên họ sẽ hiện lại trong danh sách và có thể bị gửi trùng.')];
    if (!(await confirmDialog('Xoá đánh dấu “đã gửi”?', body, 'Xoá'))) return;
    state.history = {};
    store.del(KEYS.history(state.page.id));
    renderList();
    toast('Đã xoá đánh dấu.');
  }

  // ------------------------------------------------------------------ cài đặt ứng dụng (PWA)
  let installEvent = null;
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    installEvent = e;
    $('#installBtn').hidden = false;
  });
  window.addEventListener('appinstalled', () => { $('#installBtn').hidden = true; });

  // ------------------------------------------------------------------ gắn sự kiện
  function bind() {
    document.querySelectorAll('.tabs [role="tab"]').forEach((b) => {
      b.addEventListener('click', () => showTab(b.dataset.tab));
    });

    $('#toggleToken').addEventListener('click', () => {
      const input = $('#tokenInput');
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      $('#toggleToken').textContent = show ? 'Ẩn' : 'Hiện';
    });
    $('#tokenInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') connect(); });
    $('#connectBtn').addEventListener('click', connect);
    $('#logoutBtn').addEventListener('click', logout);
    $('#rememberToken').addEventListener('change', () => { saveSettings(); saveAuth(); });
    $('#usePageBtn').addEventListener('click', () => {
      const opt = $('#pageSelect').selectedOptions[0];
      if (opt) usePage({ id: opt.value, name: opt.textContent, token: opt.dataset.token });
    });

    $('#loadBtn').addEventListener('click', loadConversations);
    $('#searchInput').addEventListener('input', renderList);
    $('#filterSelect').addEventListener('change', () => { saveSettings(); renderList(); });
    $('#hideSent').addEventListener('change', () => { saveSettings(); renderList(); });
    $('#convList').addEventListener('change', (e) => {
      const cb = e.target;
      if (!cb.matches('input[type="checkbox"]')) return;
      if (cb.checked) state.selected.add(cb.dataset.psid); else state.selected.delete(cb.dataset.psid);
      renderListSummary();
    });
    $('#selectAllBtn').addEventListener('click', () => {
      visibleConvs().forEach((c) => state.selected.add(c.psid));
      renderList();
    });
    $('#selectNoneBtn').addEventListener('click', () => {
      visibleConvs().forEach((c) => state.selected.delete(c.psid));
      renderList();
    });
    $('#toComposeBtn').addEventListener('click', () => showTab('compose'));

    $('#msgText').addEventListener('input', () => { renderPreview(); saveDraft(); renderSendSummary(); });
    $('#imageUrl').addEventListener('input', () => { renderPreview(); saveDraft(); });
    document.querySelectorAll('.chip[data-insert]').forEach((chip) => {
      chip.addEventListener('click', () => insertAtCursor($('#msgText'), chip.dataset.insert));
    });
    $('#previewBtn').addEventListener('click', () => { state.previewSeed++; renderPreview(); });
    $('#tplSelect').addEventListener('change', () => {
      const t = loadTemplates().find((x) => x.id === $('#tplSelect').value);
      if (t) { $('#msgText').value = t.text; renderPreview(); saveDraft(); }
    });
    $('#saveTplBtn').addEventListener('click', saveTemplate);
    $('#delTplBtn').addEventListener('click', deleteTemplate);

    $('#sendMode').addEventListener('change', () => { renderModeNote(); renderSendSummary(); saveSettings(); });
    ['#delayMin', '#delayMax'].forEach((s) => $(s).addEventListener('input', () => { renderSendSummary(); saveSettings(); }));
    $('#sendBtn').addEventListener('click', startSending);
    $('#stopBtn').addEventListener('click', () => {
      state.stopRequested = true;
      setStatus($('#progressText'), 'Đang dừng…', 'info');
    });

    $('#exportBtn').addEventListener('click', exportCsv);
    $('#clearLogBtn').addEventListener('click', clearLog);
    $('#clearHistBtn').addEventListener('click', clearHistory);

    $('#installBtn').addEventListener('click', async () => {
      if (!installEvent) return;
      installEvent.prompt();
      await installEvent.userChoice.catch(() => null);
      installEvent = null;
      $('#installBtn').hidden = true;
    });

    window.addEventListener('beforeunload', (e) => {
      if (state.sending) { e.preventDefault(); e.returnValue = ''; }
    });
    // Màn hình bật lại: xin giữ sáng màn hình tiếp nếu đang gửi.
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible' && state.sending) keepAwake(true);
    });
  }

  // ------------------------------------------------------------------ khởi động
  function init() {
    loadSettings();
    renderTemplates();
    renderModeNote();
    bind();
    renderPreview();

    const auth = store.get(KEYS.auth, null);
    if (auth && auth.page && auth.page.token) {
      state.token = auth.token || '';
      $('#tokenInput').value = auth.token || '';
      usePage(auth.page);
    } else {
      renderList();
      renderLog();
    }

    if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
      navigator.serviceWorker.register('sw.js').catch(() => { /* không bắt buộc */ });
    }
  }

  document.addEventListener('DOMContentLoaded', init);
})();
