/* CRM phòng khám — hồ sơ khách hàng, tương tác, cơ hội bán hàng, lịch chăm sóc.
   Lưu dữ liệu: cơ sở dữ liệu của trang khi chạy như artifact trên claude.ai,
   ngược lại lưu trên trình duyệt (localStorage). */
(() => {
'use strict';

/* ---------- danh mục ---------- */
const ST = [
  { id: 'tiem-nang', n: 'Tiềm năng' },
  { id: 'moi', n: 'Khách mới' },
  { id: 'dieu-tri', n: 'Đang điều trị' },
  { id: 'than-thiet', n: 'Thân thiết' },
  { id: 'ngung', n: 'Ngừng chăm sóc' },
];
const SOURCES = ['Facebook', 'Zalo', 'Website', 'Người quen giới thiệu', 'Khách vãng lai', 'Hợp đồng doanh nghiệp', 'Bảo hiểm', 'Khác'];
const GROUPS = ['Cá nhân', 'Gia đình', 'Doanh nghiệp', 'VIP'];
const SPECS = ['Khám tổng quát', 'Nội khoa', 'Nhi khoa', 'Sản phụ khoa', 'Tai mũi họng', 'Răng hàm mặt', 'Da liễu', 'Mắt', 'Cơ xương khớp', 'Tim mạch', 'Tiêu hoá', 'Xét nghiệm', 'Chẩn đoán hình ảnh', 'Tiêm chủng', 'Vật lý trị liệu'];
const STAGES = [
  { id: 'moi', n: 'Mới', p: 10 },
  { id: 'tu-van', n: 'Đã tư vấn', p: 30 },
  { id: 'bao-gia', n: 'Đã báo giá', p: 50 },
  { id: 'dat-lich', n: 'Đã đặt lịch', p: 80 },
  { id: 'thanh-cong', n: 'Thành công', p: 100 },
  { id: 'that-bai', n: 'Thất bại', p: 0 },
];
const IT_TYPES = ['Cuộc gọi', 'Zalo / tin nhắn', 'Khám tại phòng khám', 'Tư vấn trực tiếp', 'Email', 'Facebook / Messenger', 'Khác'];
const IT_RES = ['Tích cực', 'Bình thường', 'Chưa liên lạc được', 'Phàn nàn / khiếu nại'];
const CARE_TYPES = ['Tái khám', 'Gọi hỏi thăm sau khám', 'Nhắc lịch điều trị', 'Nhắc tiêm chủng', 'Xét nghiệm định kỳ', 'Chúc mừng sinh nhật', 'Tư vấn gói dịch vụ', 'Khác'];
const CHANNELS = ['Gọi điện', 'Zalo', 'SMS', 'Email', 'Tại phòng khám'];
const CH2IT = { 'Gọi điện': 'Cuộc gọi', 'Zalo': 'Zalo / tin nhắn', 'SMS': 'Zalo / tin nhắn', 'Email': 'Email', 'Tại phòng khám': 'Khám tại phòng khám' };
const CARE_ST = [['cho', 'Cần thực hiện'], ['done', 'Đã hoàn thành'], ['huy', 'Đã huỷ']];
const NEXT = [['', 'Không lên lịch'], ['3', 'Sau 3 ngày'], ['7', 'Sau 1 tuần'], ['14', 'Sau 2 tuần'], ['30', 'Sau 1 tháng'], ['90', 'Sau 3 tháng'], ['180', 'Sau 6 tháng']];
const QUICK = [[1, 'Ngày mai'], [3, '+3 ngày'], [7, '+1 tuần'], [30, '+1 tháng'], [90, '+3 tháng'], [180, '+6 tháng']];
const SORTS = [['upd', 'Mới cập nhật'], ['new', 'Mới thêm'], ['name', 'Tên A–Z'], ['last', 'Tương tác gần nhất'], ['next', 'Lịch chăm sóc gần nhất']];
const COLS = ['customers', 'interactions', 'deals', 'care'];
const VIEWS = ['tong-quan', 'khach-hang', 'co-hoi', 'cham-soc'];
const WD = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'];
const WDL = ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];
const LS = 'crm-phong-kham-v1', LP = 'crm-phong-kham-pref';

/* ---------- tiện ích ---------- */
const $ = id => document.getElementById(id);
const str = v => v == null ? '' : String(v);
const esc = s => str(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const norm = s => str(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/đ/g, 'd');
const digits = s => str(s).replace(/\D/g, '');
const pad = n => String(n).padStart(2, '0');
const ymd = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
const today = () => ymd(new Date());
const pd = s => { const [y, m, d] = str(s).slice(0, 10).split('-').map(Number); return new Date(y, (m || 1) - 1, d || 1); };
const addDays = (s, n) => { const d = pd(s); d.setDate(d.getDate() + n); return ymd(d); };
const diff = (a, b) => Math.round((pd(a) - pd(b)) / 864e5);
const localDT = (d = new Date()) => ymd(d) + 'T' + pad(d.getHours()) + ':' + pad(d.getMinutes());
const nowISO = () => new Date().toISOString();
const isoDay = s => { const d = new Date(s); return isNaN(d) ? '' : ymd(d); };
const fmtD = s => { if (!s) return ''; const d = pd(s); return isNaN(d) ? '' : pad(d.getDate()) + '/' + pad(d.getMonth() + 1) + '/' + d.getFullYear(); };
const fmtDM = s => { const d = pd(s); return pad(d.getDate()) + '/' + pad(d.getMonth() + 1); };
const fmtDT = s => s ? fmtD(s) + (str(s).length > 10 ? ' ' + str(s).slice(11, 16) : '') : '';
const nf = new Intl.NumberFormat('vi-VN'), nf1 = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 });
const vnd = n => nf.format(Math.round(+n || 0)) + ' ₫';
const compact = n => { n = +n || 0; const a = Math.abs(n); return a >= 1e9 ? [nf1.format(n / 1e9), 'tỷ'] : a >= 1e6 ? [nf1.format(n / 1e6), 'tr'] : a >= 1e3 ? [nf1.format(n / 1e3), 'k'] : [nf.format(n), '']; };
const vndC = n => compact(n).join(' ').trim();
const vndH = n => { const [v, u] = compact(n); return esc(v) + (u ? `<small>${u}</small>` : ''); };
const sum = (a, f) => a.reduce((s, x) => s + (+f(x) || 0), 0);
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
const coll = new Intl.Collator('vi');
const given = n => str(n).trim().split(/\s+/).pop();
const byName = (a, b) => coll.compare(given(a.name), given(b.name)) || coll.compare(str(a.name), str(b.name));
const byDue = (a, b) => (str(a.due) + str(a.time)).localeCompare(str(b.due) + str(b.time));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const stOf = id => ST.find(s => s.id === id) || ST[0];
const sgOf = id => STAGES.find(s => s.id === id) || STAGES[0];
const CLOSED = id => id === 'thanh-cong' || id === 'that-bai';
const chip = id => `<span class="st st-${stOf(id).id}">${esc(stOf(id).n)}</span>`;
const stg = id => `<span class="stg s-${sgOf(id).id}">${esc(sgOf(id).n)}</span>`;
const tagsOf = c => Array.isArray(c.tags) ? c.tags.map(str) : [];
const relPast = s => { const d = diff(today(), s); return d === 0 ? 'Hôm nay' : d === 1 ? 'Hôm qua' : d > 1 && d <= 30 ? d + ' ngày trước' : fmtD(s); };
const relNext = s => { const d = diff(s, today()); return d < 0 ? 'Quá hạn ' + -d + ' ngày' : d === 0 ? 'Hôm nay' : d === 1 ? 'Ngày mai' : d <= 7 ? d + ' ngày nữa' : fmtD(s); };
const ageOf = dob => {
  const b = pd(dob), n = new Date();
  let mo = (n.getFullYear() - b.getFullYear()) * 12 + n.getMonth() - b.getMonth() - (n.getDate() < b.getDate() ? 1 : 0);
  mo = Math.max(0, mo);
  return mo >= 12 ? Math.floor(mo / 12) + ' tuổi' : mo + ' tháng tuổi';
};

/* ---------- trạng thái ---------- */
const D = { customers: new Map(), interactions: new Map(), deals: new Map(), care: new Map() };
const VALID = {
  customers: r => typeof r.name === 'string' && r.name !== '',
  interactions: r => typeof r.customerId === 'string' && typeof r.at === 'string',
  deals: r => typeof r.customerId === 'string' && typeof r.stage === 'string',
  care: r => typeof r.customerId === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(str(r.due)),
};
let mode = 'init', db = null, loaded = false, canWrite = true, busy = false, X = new Map(), khList = [];
let pendingDrawer = null, pendingModal = null, focusAfter = null, lastUndo = null;
const ui = {
  view: 'tong-quan',
  kh: { q: '', st: '', src: '', grp: '', own: '', sort: 'upd', lim: 100 },
  ch: { q: '', own: '', spec: '' },
  cs: { q: '', st: 'cho', type: '', own: '' },
  drawer: null, modal: null,
};
let pref = {};
try { pref = JSON.parse(localStorage.getItem(LP) || '{}') || {}; } catch (e) { pref = {}; }
const savePref = () => { try { localStorage.setItem(LP, JSON.stringify(pref)); } catch (e) { /* bỏ qua */ } };
const rememberStaff = s => { if (s && s !== pref.staff) { pref.staff = s; savePref(); } };

const live = r => D.customers.has(r.customerId);
const cname = id => str(D.customers.get(id)?.name);
const pendingCare = () => [...D.care.values()].filter(c => c.status === 'cho' && live(c));
const openDeals = () => [...D.deals.values()].filter(d => !CLOSED(d.stage) && live(d));
const staffList = () => {
  const s = new Set();
  for (const c of D.customers.values()) c.owner && s.add(str(c.owner));
  for (const d of D.deals.values()) d.owner && s.add(str(d.owner));
  for (const c of D.care.values()) c.staff && s.add(str(c.staff));
  for (const i of D.interactions.values()) i.staff && s.add(str(i.staff));
  return [...s].sort(coll.compare);
};
const nextCode = () => {
  let m = 0;
  for (const c of D.customers.values()) { const n = +digits(c.code); if (n > m) m = n; }
  return 'KH-' + String(m + 1).padStart(4, '0');
};
const hay = c => norm([c.name, c.code, c.phone, c.email, c.address, c.company, c.specialty, c.insurance, tagsOf(c).join(' '), c.note].map(str).join(' '));

/* ---------- lưu trữ ---------- */
const BN = {};
function banner(k, m) {
  if (m) BN[k] = m; else delete BN[k];
  const t = Object.values(BN).join(' ');
  $('banner').textContent = t;
  $('banner').hidden = !t;
}
const ERR = {
  quota_exceeded: 'kho dữ liệu đã đầy, hãy xoá bớt bản ghi cũ',
  invalid_argument: 'bạn không có quyền ghi hoặc dữ liệu không hợp lệ',
  resource_exhausted: 'thao tác quá nhanh, hãy thử lại sau giây lát',
  unavailable: 'mất kết nối tạm thời',
  revoked: 'mất quyền truy cập kho dữ liệu',
};
const errMsg = e => ERR[e && e.code] || (e && e.message) || 'lỗi không xác định';
const clean = o => JSON.parse(JSON.stringify(o));

function setRO(msg) {
  canWrite = false;
  document.body.classList.add('ro');
  banner('ro', msg);
  if ($('dlg').open && ui.modal && ui.modal.kind !== 'confirm') $('dlg').close();
  schedule();
}

async function dbCall(fn) {
  for (let n = 0; ; n++) {
    try { return await fn(); } catch (e) {
      const c = e && e.code;
      if ((c === 'unavailable' || c === 'resource_exhausted') && n < 4) { await sleep(600 * (n + 1) + Math.random() * 500); continue; }
      if (c === 'invalid_argument' || c === 'revoked' || c === 'not_granted') setRO('Bạn không có quyền ghi dữ liệu trong trang này nên các nút thêm, sửa, xoá đã được ẩn.');
      throw e;
    }
  }
}
async function put(col, o, keep) {
  o = clean(keep && o.updatedAt ? o : { ...o, updatedAt: nowISO() });
  D[col].set(o.id, o);
  schedule();
  if (mode === 'db') await dbCall(() => db.collection(col).doc(o.id).set(o));
  else saveLocal();
}
async function del(col, id) {
  D[col].delete(id);
  schedule();
  if (mode === 'db') await dbCall(() => db.collection(col).doc(id).delete());
  else saveLocal();
}
async function commit(msg, changes, undoable = true) {
  if (!canWrite) { toast('Bạn chỉ có quyền xem.'); return false; }
  const inverse = changes.map(ch => {
    const id = ch.put ? ch.put.id : ch.del, prev = D[ch.col].get(id);
    return prev ? { col: ch.col, put: prev, keep: true } : { col: ch.col, del: id };
  }).reverse();
  try {
    for (const ch of changes) ch.put ? await put(ch.col, ch.put, ch.keep) : await del(ch.col, ch.del);
  } catch (e) { toast('Không lưu được: ' + errMsg(e)); return false; }
  if (msg) toast(msg, undoable ? () => commit('Đã hoàn tác', inverse, false) : null);
  return true;
}
async function runBulk(list, label) {
  if (!canWrite) { toast('Bạn chỉ có quyền xem.'); return false; }
  if (busy) return false;
  busy = true;
  let i = 0, done = 0, err = null;
  const step = () => { if (done === 1 || done % 4 === 0 || done === list.length) banner('bulk', `${label}… ${done}/${list.length}`); };
  const worker = async () => {
    while (i < list.length && !err) {
      const ch = list[i++];
      try { ch.put ? await put(ch.col, ch.put, true) : await del(ch.col, ch.del); } catch (e) { err = e; }
      done++; step();
    }
  };
  try { await Promise.all(Array.from({ length: mode === 'db' ? 4 : 1 }, worker)); } finally { busy = false; banner('bulk', ''); }
  if (err) { toast(`Dừng ở ${done}/${list.length}: ${errMsg(err)}`); return false; }
  return true;
}

function loadLocal() {
  let o = null;
  try { o = JSON.parse(localStorage.getItem(LS) || 'null'); } catch (e) { o = null; }
  for (const c of COLS) {
    const rows = Array.isArray(o && o[c]) ? o[c] : [];
    D[c] = new Map(rows.filter(r => r && typeof r.id === 'string' && VALID[c](r)).map(r => [r.id, r]));
  }
}
function saveLocal() {
  try { localStorage.setItem(LS, JSON.stringify(Object.fromEntries(COLS.map(c => [c, [...D[c].values()]])))); banner('ls', ''); }
  catch (e) { banner('ls', 'Không lưu được vào bộ nhớ trình duyệt (đầy hoặc bị chặn). Hãy sao chép bản sao lưu ngay.'); }
}

function subscribe() {
  const pending = new Set(COLS);
  let failed = false;
  const timer = setTimeout(() => { if (pending.size) banner('conn', 'Chưa kết nối được kho dữ liệu, đang thử lại… Dữ liệu đang hiển thị có thể chưa đầy đủ.'); }, 10000);
  const settle = col => {
    if (pending.delete(col) && !pending.size) {
      clearTimeout(timer);
      if (!failed) banner('conn', '');
      if (!loaded) { loaded = true; afterLoad(); }
    }
  };
  for (const col of COLS) {
    db.collection(col).onSnapshot(snap => {
      const m = new Map();
      for (const d of snap.docs) { const v = d.data(); if (v && VALID[col](v)) m.set(d.id, { ...v, id: d.id }); }
      D[col] = m;
      if (!snap.metadata.fromCache) settle(col);
      schedule();
    }, e => {
      failed = true;
      banner('conn', 'Mất kết nối tới kho dữ liệu (' + errMsg(e) + '). Tải lại trang để kết nối lại.');
      settle(col);
      schedule();
    });
  }
}

async function boot() {
  const C = window.claude;
  if (C && typeof C.use === 'function') {
    info();
    const tm = setTimeout(() => { if (mode === 'init') banner('conn', 'Đang chờ kết nối kho dữ liệu…'); }, 10000);
    let d = null;
    try { d = await C.use('db'); } catch (e) { d = null; }
    clearTimeout(tm);
    banner('conn', '');
    if (d) {
      db = d; mode = 'db'; info(); subscribe();
      C.use('user').then(async u => {
        if (!u) return;
        let w = null;
        try { w = await u.can('data.write'); } catch (e) { w = null; }
        if (w === false) setRO('Bạn đang ở chế độ chỉ xem. Hồ sơ khách hàng chỉ hiển thị và chỉnh sửa được với người được chia sẻ quyền Contributor trở lên.');
      }).catch(() => {});
      return;
    }
    banner('conn', 'Không kết nối được kho dữ liệu dùng chung, nên dữ liệu đang được lưu tạm trên trình duyệt này.');
  }
  mode = 'local'; loadLocal(); loaded = true; info(); afterLoad();
  addEventListener('storage', e => { if (e.key === LS) { loadLocal(); schedule(); } });
}
function info() {
  $('store-info').textContent = mode === 'db'
    ? 'Dữ liệu lưu trong cơ sở dữ liệu của trang và đồng bộ trực tiếp với những người được chia sẻ.'
    : mode === 'local' ? 'Dữ liệu lưu trên trình duyệt này. Hãy sao chép bản sao lưu định kỳ.' : 'Đang kết nối kho dữ liệu…';
}
function afterLoad() {
  schedule();
  const dr = pendingDrawer, m = pendingModal;
  pendingDrawer = pendingModal = null;
  if (dr && D.customers.has(dr)) openDrawer(dr);
  if (m && FORMS[m.kind] && canWrite) { try { openForm(m.kind, m.id, m.pre || {}, m.vals); } catch (e) { /* bỏ qua */ } }
}

/* ---------- hiển thị chung ---------- */
let raf = 0;
function schedule() { if (!raf) raf = requestAnimationFrame(() => { raf = 0; render(); }); }
function index() {
  const by = new Map();
  for (const c of D.customers.values()) by.set(c.id, { its: [], deals: [], care: [], last: null, next: null });
  for (const i of D.interactions.values()) by.get(i.customerId)?.its.push(i);
  for (const d of D.deals.values()) by.get(d.customerId)?.deals.push(d);
  for (const c of D.care.values()) by.get(c.customerId)?.care.push(c);
  for (const x of by.values()) {
    x.its.sort((a, b) => str(b.at).localeCompare(str(a.at)));
    x.care.sort(byDue);
    x.last = x.its[0] || null;
    x.next = x.care.find(c => c.status === 'cho') || null;
  }
  return by;
}
function render() {
  X = index();
  rNav();
  rSelects();
  ({ 'tong-quan': rDash, 'khach-hang': rKH, 'co-hoi': rCH, 'cham-soc': rCS })[ui.view]();
  if (ui.drawer) rDrawer();
  rFoot();
  if (focusAfter) { const el = document.querySelector(focusAfter); focusAfter = null; el?.focus(); }
}
function rNav() {
  const t = today();
  $('n-kh').textContent = loaded && D.customers.size ? D.customers.size : '';
  const od = openDeals().length;
  $('n-ch').textContent = loaded && od ? od : '';
  const due = pendingCare().filter(c => c.due <= t).length;
  $('n-cs').textContent = due || '';
  $('n-cs').title = due ? due + ' lịch cần làm hôm nay, gồm cả quá hạn' : '';
}
function opts(list, v) {
  return list.map(o => {
    const [val, lab] = Array.isArray(o) ? o : [o, o];
    return `<option value="${esc(val)}"${str(val) === str(v) ? ' selected' : ''}>${esc(lab)}</option>`;
  }).join('');
}
function fillSel(id, list, cur) {
  const el = $(id);
  if (cur && !list.some(o => (Array.isArray(o) ? o[0] : o) === cur)) list.push([cur, cur]);
  const h = opts(list, cur);
  if (el._h !== h && document.activeElement !== el) { el.innerHTML = h; el._h = h; el.value = cur; }
}
function rSelects() {
  const s = staffList();
  fillSel('f-own', [['', 'Mọi nhân viên'], ...s], ui.kh.own);
  fillSel('f-ch-own', [['', 'Mọi nhân viên'], ...s], ui.ch.own);
  fillSel('f-cs-own', [['', 'Mọi người thực hiện'], ...s], ui.cs.own);
}
function rFoot() {
  const hasDemo = COLS.some(c => { for (const r of D[c].values()) if (r.demo) return true; return false; });
  $('b-demo').hidden = !(loaded && !D.customers.size);
  $('b-demo-x').hidden = !hasDemo;
}

/* ---------- biểu đồ (thanh ngang, cột) ---------- */
function bars(rows, fmt) {
  const m = Math.max(1, ...rows.map(r => r.v));
  return `<div class="bars">${rows.map(r => {
    const tag = r.act ? 'button' : 'div';
    const at = r.act ? ` type="button" data-act="${r.act}" data-id="${esc(r.id)}"` : ' tabindex="0"';
    return `<${tag} class="bar-row"${at} data-tip="${esc(r.tip || '')}"><span class="bl">${esc(r.l)}${r.sub ? `<small>${esc(r.sub)}</small>` : ''}</span><span class="bt"><i class="${r.cls || ''}" style="width:calc((100% - 76px) * ${(r.v / m).toFixed(4)})${r.v ? '' : ';visibility:hidden'}"></i><b>${esc(fmt(r.v))}</b></span></${tag}>`;
  }).join('')}</div>`;
}
function cols(rows, fmt) {
  const m = Math.max(1, ...rows.map(r => r.v));
  return `<div class="cols">${rows.map(r => `<div class="col" tabindex="0" data-tip="${esc(r.tip || '')}"><div class="cb">${r.v ? `<b>${esc(fmt(r.v))}</b>` : ''}<i class="${r.cls || ''}" style="height:calc((100% - 22px) * ${(r.v / m).toFixed(4)})"></i></div></div>`).join('')}</div><div class="cl-x" aria-hidden="true">${rows.map(r => `<span class="${r.lc || ''}">${r.l}</span>`).join('')}</div>`;
}
const panel = (title, cap, body, link) => `<section class="panel"><div class="ph"><h2>${title}</h2>${link || ''}</div>${cap ? `<p class="cap">${cap}</p>` : ''}${body}</section>`;

/* ---------- lịch chăm sóc: một dòng ---------- */
function careItem(k, where) {
  const cu = D.customers.get(k.customerId) || {}, d = pd(k.due), dd = diff(k.due, today());
  const late = k.status === 'cho' && dd < 0;
  const tag = late ? `<em class="red">Quá hạn ${-dd} ngày</em>` : k.status === 'done' ? '<em>Đã xong</em>' : k.status === 'huy' ? '<em class="mu">Đã huỷ</em>' : '';
  const yr = d.getFullYear() !== new Date().getFullYear() ? ' ' + d.getFullYear() : '';
  const id = esc(k.id);
  return `<li class="ci ${esc(k.status)}${late ? ' late' : ''}">
    <div class="ci-d"><b>${d.getDate()}</b><span>Th${d.getMonth() + 1}${yr}</span><small>${WD[d.getDay()]}${k.time ? ' · ' + esc(k.time) : ''}</small></div>
    <div class="ci-m">
      <p class="ci-t"><strong>${esc(k.type)}</strong>${k.channel ? ' · ' + esc(k.channel) : ''} ${tag}</p>
      ${where === 'drawer' ? '' : `<p><button type="button" class="nm" data-act="open" data-id="${esc(k.customerId)}">${esc(cu.name)}</button> <span class="mu">${esc(cu.phone)}</span></p>`}
      ${k.note ? `<p class="note">${esc(k.note)}</p>` : ''}
      ${k.result ? `<p class="note">Kết quả: ${esc(k.result)}</p>` : ''}
      ${k.staff && where !== 'todo' ? `<p class="mu">${esc(k.staff)}</p>` : ''}
    </div>
    <div class="ci-a w">${k.status === 'cho' ? `<button type="button" class="pri sm" data-act="cs-done" data-id="${id}">Hoàn thành</button>` : ''}${where === 'todo' ? '' : `<button type="button" class="ghost sm" data-act="cs-edit" data-id="${id}">Sửa</button><button type="button" class="lnk sm" data-act="cs-del" data-id="${id}">Xoá</button>`}</div>
  </li>`;
}

/* ---------- tổng quan ---------- */
const emptyHTML = () => `<div class="empty-st">
  <p class="lead">Lưu hồ sơ và thông tin liên hệ của khách hàng, ghi lại mỗi lần gọi điện, nhắn tin hay thăm khám, theo dõi các gói dịch vụ đang tư vấn và không bỏ sót lịch tái khám, hỏi thăm.</p>
  <div class="acts w"><button type="button" class="pri" data-act="kh-new">Thêm khách hàng đầu tiên</button><button type="button" class="ghost" data-act="demo-load">Xem thử với dữ liệu mẫu</button></div>
  <ol class="steps">
    <li><h3>Hồ sơ khách hàng</h3><p>Liên hệ, nguồn, nhóm, nhân viên phụ trách, tiền sử và dị ứng.</p></li>
    <li><h3>Lịch sử tương tác</h3><p>Cuộc gọi, tin nhắn Zalo, lần khám, buổi tư vấn trực tiếp.</p></li>
    <li><h3>Cơ hội bán hàng</h3><p>Kéo thẻ gói dịch vụ qua các giai đoạn từ Mới đến Thành công.</p></li>
    <li><h3>Lịch chăm sóc</h3><p>Tái khám, hỏi thăm sau khám, nhắc tiêm chủng, chúc mừng sinh nhật.</p></li>
  </ol>
</div>`;

function rDash() {
  const t = today(), now = pd(t), el = $('tq');
  $('tq-date').textContent = WDL[now.getDay()] + ', ' + fmtD(t);
  if (!loaded) { $('h-tq').textContent = 'Tổng quan'; el.innerHTML = '<p class="loading">Đang tải dữ liệu…</p>'; return; }
  if (!D.customers.size) { $('h-tq').textContent = 'Bắt đầu với hồ sơ khách hàng đầu tiên'; el.innerHTML = emptyHTML(); return; }

  const pc = pendingCare().sort(byDue);
  const over = pc.filter(c => c.due < t), tod = pc.filter(c => c.due === t), wk = pc.filter(c => c.due > t && c.due <= addDays(t, 7));
  $('h-tq').textContent = over.length && tod.length ? `${over.length} lịch chăm sóc quá hạn và ${tod.length} lịch cần làm hôm nay`
    : over.length ? `${over.length} lịch chăm sóc quá hạn cần xử lý`
    : tod.length ? `Hôm nay có ${tod.length} lịch chăm sóc cần thực hiện`
    : wk.length ? `Hôm nay trống lịch, ${wk.length} lịch chăm sóc trong 7 ngày tới` : 'Không có lịch chăm sóc nào đang chờ';

  const cs = [...D.customers.values()];
  const mStart = t.slice(0, 8) + '01', month = now.getMonth() + 1;
  const newM = cs.filter(c => isoDay(c.createdAt) >= mStart).length;
  const od = openDeals(), openV = sum(od, d => d.value), wV = sum(od, d => d.value * sgOf(d.stage).p / 100);
  const deals = [...D.deals.values()].filter(live);
  const won = deals.filter(d => d.stage === 'thanh-cong'), lost = deals.filter(d => d.stage === 'that-bai');
  const wonM = sum(won.filter(d => str(d.closedAt) >= mStart), d => d.value);
  const c90 = addDays(t, -90);
  const w90 = won.filter(d => str(d.closedAt) >= c90), l90 = lost.filter(d => str(d.closedAt) >= c90);
  const rate = w90.length + l90.length ? Math.round(w90.length / (w90.length + l90.length) * 100) + '%' : 'chưa đủ dữ liệu';
  const hasDemo = cs.some(c => c.demo);

  const todo = [...over, ...tod, ...wk];
  const bd = cs.filter(c => c.dob && c.status !== 'ngung').map(c => {
    const b = pd(c.dob);
    let nb = new Date(now.getFullYear(), b.getMonth(), b.getDate());
    if (nb < now) nb = new Date(now.getFullYear() + 1, b.getMonth(), b.getDate());
    const ds = ymd(nb);
    return { c, ds, n: diff(ds, t), age: nb.getFullYear() - b.getFullYear() };
  }).filter(x => x.n <= 7 && !isNaN(x.n)).sort((a, b) => a.n - b.n);
  const hasBdayCare = (id, ds) => (X.get(id)?.care || []).some(k => k.type === 'Chúc mừng sinh nhật' && k.status !== 'huy' && Math.abs(diff(k.due, ds)) <= 7);

  const funnel = STAGES.map(s => {
    const ds = deals.filter(d => d.stage === s.id && (!CLOSED(s.id) || str(d.closedAt) >= c90));
    const v = sum(ds, d => d.value);
    return { l: s.n, sub: ds.length + ' cơ hội', v, cls: s.id === 'that-bai' ? 'g' : '', tip: `${s.n}: ${ds.length} cơ hội · ${vnd(v)}` };
  });
  const months = [];
  for (let k = 5; k >= 0; k--) months.push(ymd(new Date(now.getFullYear(), now.getMonth() - k, 1)).slice(0, 7));
  const rev = months.map((m, k) => {
    const ws = won.filter(d => str(d.closedAt).startsWith(m)), v = sum(ws, d => d.value);
    return { l: 'T' + +m.slice(5), v, cls: k === 5 ? 'r' : '', lc: k === 5 ? 'b' : '', tip: `Tháng ${+m.slice(5)}/${m.slice(0, 4)}: ${vnd(v)} từ ${ws.length} cơ hội` };
  });
  const days = [{ l: 'Trễ', v: over.length, cls: 'r', lc: 'r', tip: `Quá hạn: ${over.length} lịch` }];
  for (let k = 0; k < 14; k++) {
    const ds = addDays(t, k), d = pd(ds), n = pc.filter(c => c.due === ds).length;
    days.push({ l: `${d.getDate()}<br>${WD[d.getDay()]}`, v: n, lc: k === 0 ? 'b' : '', tip: `${WDL[d.getDay()]} ${fmtDM(ds)}: ${n} lịch` });
  }
  const src = SOURCES.map(s => ({ l: s, v: cs.filter(c => c.source === s).length, act: 'kh-src', id: s, tip: 'Xem khách hàng từ nguồn ' + s })).filter(r => r.v).sort((a, b) => b.v - a.v);
  const sts = ST.map(s => ({ l: s.n, v: cs.filter(c => stOf(c.status).id === s.id).length, act: 'kh-st', id: s.id, cls: s.id === 'ngung' ? 'g' : s.id === 'dieu-tri' ? 'r' : '', tip: 'Xem khách hàng ' + s.n.toLowerCase() }));
  const feed = [...D.interactions.values()].filter(live).sort((a, b) => str(b.at).localeCompare(str(a.at))).slice(0, 7);

  el.innerHTML = `
  ${hasDemo ? '<p class="demo-note">Đang hiển thị dữ liệu mẫu: tên, số điện thoại và doanh nghiệp đều hư cấu. Xoá bằng nút “Xoá dữ liệu mẫu” cuối trang.</p>' : ''}
  <div class="dash-top">
    <div class="kpis">
      <div class="kpi hero${over.length ? ' alert' : ''}"><span class="num">${over.length + tod.length}</span><div><b>Lịch chăm sóc cần làm hôm nay</b><small>${over.length ? `<span class="red">${over.length} quá hạn</span> · ` : ''}${wk.length} lịch trong 7 ngày tới</small></div></div>
      <div class="kpi"><span class="num">${nf.format(cs.length)}</span><div><b>Khách hàng</b><small>${newM ? '+' + newM : 'Chưa có'} khách mới trong tháng ${month}</small></div></div>
      <div class="kpi"><span class="num">${vndH(openV)}</span><div><b>Cơ hội đang mở</b><small>${od.length} cơ hội · ${esc(vndC(wV))} theo xác suất chốt</small></div></div>
      <div class="kpi"><span class="num">${vndH(wonM)}</span><div><b>Doanh thu chốt tháng ${month}</b><small>Tỷ lệ chốt 90 ngày: ${rate}</small></div></div>
    </div>
    <section class="panel todo">
      <div class="ph"><h2>Việc cần làm</h2><a href="#cham-soc">Xem tất cả lịch</a></div>
      <ul>${todo.slice(0, 7).map(k => careItem(k, 'todo')).join('') || '<li class="none">Không có lịch nào trong 7 ngày tới.</li>'}</ul>
      ${todo.length > 7 ? `<p class="more"><a href="#cham-soc">Còn ${todo.length - 7} lịch khác trong 7 ngày tới</a></p>` : ''}
      ${bd.length ? `<div class="bdays"><h3>Sinh nhật trong 7 ngày tới</h3><ul>${bd.map(x => `<li><span><button type="button" class="nm" data-act="open" data-id="${esc(x.c.id)}">${esc(x.c.name)}</button> <span class="mu">${fmtDM(x.ds)} · ${x.n === 0 ? 'hôm nay' : x.n === 1 ? 'ngày mai' : x.n + ' ngày nữa'} · tròn ${x.age} tuổi</span></span>${hasBdayCare(x.c.id, x.ds) ? '<span class="mu">Đã lên lịch chúc mừng</span>' : `<button type="button" class="ghost sm w" data-act="bday" data-id="${esc(x.c.id)}" data-d="${x.ds}">Lên lịch chúc mừng</button>`}</li>`).join('')}</ul></div>` : ''}
    </section>
  </div>
  <div class="panels">
    ${panel('Quy trình bán hàng', 'Giá trị cơ hội theo giai đoạn; Thành công và Thất bại tính trong 90 ngày qua', bars(funnel, vndC), '<a href="#co-hoi">Mở bảng cơ hội</a>')}
    ${panel('Doanh thu đã chốt', '6 tháng gần nhất, tháng này tô đỏ', cols(rev, vndC))}
    ${panel('Lịch chăm sóc 14 ngày tới', 'Số lịch đang chờ mỗi ngày; cột đầu là lịch quá hạn', cols(days, String), '<a href="#cham-soc">Xem lịch</a>')}
    ${panel('Nguồn khách hàng', 'Bấm vào một nguồn để xem danh sách', bars(src, v => nf.format(v)))}
    ${panel('Khách hàng theo trạng thái', 'Bấm vào một trạng thái để lọc danh sách', bars(sts, v => nf.format(v)), '<a href="#khach-hang">Danh sách</a>')}
    ${panel('Tương tác gần đây', '', `<ul class="feed">${feed.map(i => `<li><span class="when">${esc(relPast(i.at))}<br>${esc(str(i.at).slice(11, 16))}</span><div><button type="button" class="nm" data-act="open" data-id="${esc(i.customerId)}">${esc(cname(i.customerId))}</button> · ${esc(i.type)}<br><span class="mu">${esc(i.content)}</span></div></li>`).join('') || '<li class="none">Chưa có tương tác nào.</li>'}</ul>`)}
  </div>`;
}

/* ---------- khách hàng ---------- */
function initChips() {
  $('st-kh').innerHTML = [['', 'Tất cả'], ...ST.map(s => [s.id, s.n])].map(([id, n]) => `<button type="button" data-st="${id}" aria-pressed="false">${n}<b></b></button>`).join('');
  $('st-kh').addEventListener('click', e => {
    const b = e.target.closest('[data-st]');
    if (b) { ui.kh.st = b.dataset.st; ui.kh.lim = 100; schedule(); }
  });
}
function rKH() {
  const f = ui.kh, raw = f.q.trim(), q = norm(raw), qd = /^[\d\s.+-]+$/.test(raw) ? digits(raw) : '';
  const base = [...D.customers.values()].filter(c => (!f.src || c.source === f.src) && (!f.grp || c.group === f.grp) && (!f.own || c.owner === f.own)
    && (!q || (qd && digits(c.phone).includes(qd)) || hay(c).includes(q)));
  const cnt = {};
  for (const c of base) { const s = stOf(c.status).id; cnt[s] = (cnt[s] || 0) + 1; }
  for (const b of $('st-kh').children) {
    const id = b.dataset.st;
    b.setAttribute('aria-pressed', String(id === f.st));
    b.lastChild.textContent = id ? cnt[id] || 0 : base.length;
  }
  const list = base.filter(c => !f.st || stOf(c.status).id === f.st);
  const nk = c => { const n = X.get(c.id)?.next; return n ? n.due + str(n.time) : '9999'; };
  const S = {
    upd: (a, b) => str(b.updatedAt).localeCompare(str(a.updatedAt)),
    new: (a, b) => str(b.createdAt).localeCompare(str(a.createdAt)),
    name: byName,
    last: (a, b) => str(X.get(b.id)?.last?.at).localeCompare(str(X.get(a.id)?.last?.at)),
    next: (a, b) => nk(a).localeCompare(nk(b)),
  };
  list.sort(S[f.sort] || S.upd);
  khList = list;
  const t = today(), tb = $('kh-body');
  $('kh-sub').textContent = !loaded ? '' : list.length === D.customers.size ? `${nf.format(list.length)} khách hàng` : `${nf.format(list.length)} trên ${nf.format(D.customers.size)} khách hàng phù hợp`;
  if (!loaded) tb.innerHTML = '<tr><td colspan="7" class="empty" data-l="">Đang tải dữ liệu…</td></tr>';
  else if (!D.customers.size) tb.innerHTML = '<tr><td colspan="7" class="empty" data-l="">Chưa có khách hàng nào. <button type="button" class="lnk w" data-act="kh-new">Thêm khách hàng</button> <button type="button" class="lnk w" data-act="demo-load">Tải dữ liệu mẫu</button></td></tr>';
  else if (!list.length) tb.innerHTML = '<tr><td colspan="7" class="empty" data-l="">Không có khách hàng phù hợp. <button type="button" class="lnk" data-act="kh-reset">Xoá bộ lọc</button></td></tr>';
  else tb.innerHTML = list.slice(0, f.lim).map(c => {
    const x = X.get(c.id) || {}, id = esc(c.id);
    const nx = x.next, late = nx && nx.due < t;
    return `<tr data-id="${id}">
      <td><button type="button" class="nm" data-act="open" data-id="${id}">${esc(c.name)}</button><small>${esc(c.code)} · ${esc(c.phone)}</small></td>
      <td>${chip(c.status)}</td>
      <td>${esc(c.source)}</td>
      <td>${esc(c.owner)}</td>
      <td>${x.last ? `${esc(relPast(x.last.at))}<small>${esc(x.last.type)}</small>` : '<span class="mu">Chưa có</span>'}</td>
      <td>${nx ? `<span class="${late ? 'red' : ''}">${esc(relNext(nx.due))}</span><small>${esc(nx.type)}</small>` : '<span class="mu">Chưa lên lịch</span>'}</td>
      <td class="acts"><button type="button" class="ghost sm w" data-act="kh-edit" data-id="${id}">Sửa</button><button type="button" class="lnk sm w" data-act="kh-del" data-id="${id}">Xoá</button></td>
    </tr>`;
  }).join('');
  $('kh-more').innerHTML = list.length > f.lim ? `<button type="button" class="ghost" data-act="kh-more">Xem thêm ${nf.format(Math.min(100, list.length - f.lim))} khách hàng</button>` : '';
}

/* ---------- cơ hội (bảng kanban) ---------- */
function card(d, i) {
  const c = D.customers.get(d.customerId) || {}, s = STAGES[i];
  const late = !CLOSED(d.stage) && d.expected && d.expected < today();
  const prev = CLOSED(s.id) ? STAGES[3] : STAGES[i - 1], next = CLOSED(s.id) ? null : STAGES[i + 1];
  const id = esc(d.id);
  return `<article class="card" draggable="${canWrite}" data-id="${id}">
    <h3>${esc(d.title)}</h3>
    <button type="button" class="nm" data-act="open" data-id="${esc(d.customerId)}">${esc(c.name)}</button>
    <p class="val">${esc(vnd(d.value))}</p>
    <p class="mu">${d.closedAt ? 'Đóng ' + esc(fmtD(d.closedAt)) : d.expected ? `<span class="${late ? 'red' : ''}">${late ? 'Trễ hẹn chốt ' : 'Dự kiến '}${esc(fmtD(d.expected))}</span>` : ''}${d.owner ? ' · ' + esc(d.owner) : ''}</p>
    ${d.stage === 'that-bai' && d.note ? `<p class="mu">${esc(d.note)}</p>` : ''}
    <div class="mv w">${prev ? `<button type="button" data-act="ch-mv" data-id="${id}" data-to="${prev.id}" aria-label="Chuyển về ${prev.n}" title="Chuyển về ${prev.n}">‹</button>` : ''}<button type="button" data-act="ch-edit" data-id="${id}">Sửa</button><span class="sp"></span>${next ? `<button type="button" data-act="ch-mv" data-id="${id}" data-to="${next.id}" aria-label="Chuyển sang ${next.n}" title="Chuyển sang ${next.n}">›</button>` : ''}</div>
  </article>`;
}
function rCH() {
  const t = today(), f = ui.ch, q = norm(f.q.trim()), cut = addDays(t, -60);
  const ds = [...D.deals.values()].filter(d => live(d) && (!f.own || d.owner === f.own) && (!f.spec || d.specialty === f.spec)
    && (!q || norm([d.title, d.note, d.owner, d.specialty, cname(d.customerId), D.customers.get(d.customerId)?.phone].map(str).join(' ')).includes(q)));
  const open = ds.filter(d => !CLOSED(d.stage));
  $('ch-sub').textContent = loaded ? `${open.length} cơ hội đang mở · ${vnd(sum(open, d => d.value))} · theo xác suất chốt ${vnd(sum(open, d => d.value * sgOf(d.stage).p / 100))}` : '';
  if (!loaded) { $('board').innerHTML = '<p class="loading">Đang tải dữ liệu…</p>'; return; }
  $('board').innerHTML = STAGES.map((s, i) => {
    let list = ds.filter(d => sgOf(d.stage).id === s.id), older = 0;
    if (CLOSED(s.id)) {
      const recent = list.filter(d => str(d.closedAt) >= cut);
      older = list.length - recent.length;
      list = recent.sort((a, b) => str(b.closedAt).localeCompare(str(a.closedAt)));
    } else list.sort((a, b) => (str(a.expected) || '9999').localeCompare(str(b.expected) || '9999'));
    return `<div class="lane ${s.id}" data-stage="${s.id}" role="group" aria-label="${s.n}">
      <div class="lane-h"><b>${s.n}</b><span class="lv">${vndH(sum(list, d => d.value))}</span><span>${list.length} cơ hội${CLOSED(s.id) ? ' · 60 ngày qua' : ' · xác suất ' + s.p + '%'}</span></div>
      ${list.map(d => card(d, i)).join('') || '<p class="none">Chưa có cơ hội</p>'}
      ${older ? `<p class="mu">và ${older} cơ hội cũ hơn</p>` : ''}
    </div>`;
  }).join('');
}
function moveDeal(id, stage) {
  const d = D.deals.get(id), s = STAGES.find(x => x.id === stage);
  if (!d || !s || d.stage === stage) return;
  const o = { ...d, stage };
  if (CLOSED(stage)) o.closedAt = today(); else delete o.closedAt;
  const ch = [{ col: 'deals', put: o }];
  const extra = winBump(ch, o, d);
  focusAfter = `[data-act="ch-edit"][data-id="${CSS.escape(id)}"]`;
  commit(`Đã chuyển “${d.title}” sang ${s.n}${extra}`, ch);
}
function winBump(ch, o, prev) {
  if (o.stage !== 'thanh-cong' || (prev && prev.stage === 'thanh-cong')) return '';
  const c = D.customers.get(o.customerId);
  if (!c || stOf(c.status).id !== 'tiem-nang') return '';
  ch.push({ col: 'customers', put: { ...c, status: 'moi' } });
  return ' · khách chuyển sang Khách mới';
}

/* ---------- lịch chăm sóc ---------- */
function rCS() {
  const t = today(), f = ui.cs, q = norm(f.q.trim());
  const all = [...D.care.values()].filter(k => live(k) && (!f.type || k.type === f.type) && (!f.own || k.staff === f.own)
    && (!q || norm([cname(k.customerId), D.customers.get(k.customerId)?.phone, k.type, k.note, k.result, k.staff, k.channel].map(str).join(' ')).includes(q)));
  const pend = all.filter(k => k.status === 'cho').sort(byDue);
  const closed = all.filter(k => k.status !== 'cho').sort((a, b) => (str(b.doneAt) || b.due).localeCompare(str(a.doneAt) || a.due));
  $('cs-sub').textContent = loaded ? `${pend.length} lịch đang chờ · ${pend.filter(k => k.due < t).length} quá hạn · ${closed.filter(k => k.status === 'done').length} đã hoàn thành` : '';
  const grp = (n, ks, cls) => `<section class="grp ${cls || ''}"><h2>${n} <span>${ks.length}</span></h2><ul>${ks.map(k => careItem(k, 'list')).join('')}</ul></section>`;
  const t1 = addDays(t, 1), t7 = addDays(t, 7);
  const G = [
    ['Quá hạn', k => k.due < t, 'late'],
    ['Hôm nay', k => k.due === t],
    ['Ngày mai', k => k.due === t1],
    ['Trong 7 ngày tới', k => k.due > t1 && k.due <= t7],
    ['Sau đó', k => k.due > t7],
  ];
  let h = '';
  if (!loaded) h = '<p class="loading">Đang tải dữ liệu…</p>';
  else if (!D.customers.size) h = '<p class="none">Chưa có khách hàng nào. Hãy thêm khách hàng trước khi lên lịch chăm sóc.</p>';
  else {
    if (f.st !== 'done') h += G.map(([n, fn, cls]) => { const ks = pend.filter(fn); return ks.length ? grp(n, ks, cls) : ''; }).join('');
    if (f.st !== 'cho' && closed.length) h += grp('Đã hoàn thành hoặc huỷ', closed.slice(0, 200));
    if (!h) h = `<p class="none">${f.st === 'done' ? 'Chưa có lịch nào hoàn thành.' : 'Không có lịch chăm sóc nào phù hợp.'}</p>`;
  }
  $('cs-list').innerHTML = h;
}

/* ---------- hồ sơ khách hàng (ngăn bên phải) ---------- */
let drawerFrom = null;
function openDrawer(id) {
  if (!D.customers.has(id)) return;
  if (!ui.drawer) drawerFrom = document.activeElement;
  ui.drawer = id;
  $('drawer').hidden = false;
  $('scrim').hidden = false;
  document.body.style.overflow = 'hidden';
  X = index();
  rDrawer();
  $('drawer').scrollTop = 0;
  $('drawer').focus();
}
function closeDrawer() {
  ui.drawer = null;
  $('drawer').hidden = true;
  $('scrim').hidden = true;
  document.body.style.overflow = '';
  if (drawerFrom && document.contains(drawerFrom)) drawerFrom.focus();
  drawerFrom = null;
}
function rDrawer() {
  const c = D.customers.get(ui.drawer);
  if (!c) { closeDrawer(); return; }
  const x = X.get(c.id) || { its: [], deals: [], care: [] }, id = esc(c.id), tel = digits(c.phone);
  const won = x.deals.filter(d => d.stage === 'thanh-cong'), open = x.deals.filter(d => !CLOSED(d.stage));
  const info = [
    ['Điện thoại', c.phone ? `<a href="tel:${tel}">${esc(c.phone)}</a> · <a href="https://zalo.me/${tel}" target="_blank" rel="noopener">Nhắn Zalo</a>` : ''],
    ['Email', c.email ? `<a href="mailto:${esc(c.email)}">${esc(c.email)}</a>` : ''],
    ['Ngày sinh', c.dob ? `${fmtD(c.dob)} (${ageOf(c.dob)})` : ''],
    ['Giới tính', esc(c.gender)],
    ['Địa chỉ', esc(c.address)],
    ['Nguồn', esc(c.source)],
    ['Nhóm', esc(c.group)],
    ['Phụ trách', esc(c.owner)],
    ['Chuyên khoa', esc(c.specialty)],
    ['Số thẻ BHYT', esc(c.insurance)],
    ['Cơ quan', esc(c.company)],
    ['Nhãn', tagsOf(c).map(g => `<span class="tag">${esc(g)}</span>`).join('')],
    ['Ngày tạo hồ sơ', c.createdAt ? fmtD(isoDay(c.createdAt)) : ''],
  ].filter(r => r[1]);
  const pend = x.care.filter(k => k.status === 'cho');
  const past = x.care.filter(k => k.status !== 'cho').sort((a, b) => (str(b.doneAt) || b.due).localeCompare(str(a.doneAt) || a.due)).slice(0, 5);
  const none = s => `<li class="none">${s}</li>`;
  const dealRow = d => `<li class="dl"><div><h3>${esc(d.title)}</h3><p class="mu">${stg(d.stage)}${d.specialty ? ' · ' + esc(d.specialty) : ''}${d.closedAt ? ' · đóng ' + esc(fmtD(d.closedAt)) : d.expected ? ' · dự kiến ' + esc(fmtD(d.expected)) : ''}</p></div><div class="val">${esc(vnd(d.value))}</div><div class="ti-a w"><button type="button" class="lnk" data-act="ch-edit" data-id="${esc(d.id)}">Sửa</button><button type="button" class="lnk" data-act="ch-del" data-id="${esc(d.id)}">Xoá</button></div></li>`;
  const itRow = i => `<li class="ti"><div class="ti-d">${esc(fmtDT(i.at))}</div><div><p><strong>${esc(i.type)}</strong>${i.outcome ? ' · ' + esc(i.outcome) : ''}</p><p>${esc(i.content)}</p>${i.staff ? `<p class="mu">${esc(i.staff)}</p>` : ''}</div><div class="ti-a w"><button type="button" class="lnk" data-act="it-edit" data-id="${esc(i.id)}">Sửa</button><button type="button" class="lnk" data-act="it-del" data-id="${esc(i.id)}">Xoá</button></div></li>`;
  $('dr').innerHTML = `
  <div class="dr-top"><span class="code">${esc(c.code)}</span><button type="button" class="ghost sm" data-act="dr-close">Đóng</button></div>
  <div class="dr-h">${chip(c.status)}<h2>${esc(c.name)}</h2>
    <div class="acts w"><button type="button" class="pri sm" data-act="it-new" data-id="${id}">Ghi tương tác</button><button type="button" class="ghost sm" data-act="cs-new" data-id="${id}">Lên lịch chăm sóc</button><button type="button" class="ghost sm" data-act="ch-new" data-id="${id}">Thêm cơ hội</button><button type="button" class="ghost sm" data-act="kh-edit" data-id="${id}">Sửa hồ sơ</button><button type="button" class="sm danger" data-act="kh-del" data-id="${id}">Xoá</button></div>
  </div>
  <div class="mini">
    <div><span class="num">${vndH(sum(won, d => d.value))}</span><small>Đã sử dụng dịch vụ</small></div>
    <div><span class="num">${vndH(sum(open, d => d.value))}</span><small>${open.length} cơ hội đang mở</small></div>
    <div><span class="num">${x.its.length}</span><small>Lần tương tác${x.last ? ', gần nhất ' + esc(relPast(x.last.at).toLowerCase()) : ''}</small></div>
  </div>
  ${c.medical ? `<div class="med"><b>Tiền sử bệnh, dị ứng</b>${esc(c.medical)}</div>` : ''}
  <dl class="info">${info.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>
  ${c.note ? `<p class="note">${esc(c.note)}</p>` : ''}
  <section class="sec"><div class="ph"><h2>Lịch chăm sóc</h2><button type="button" class="lnk w" data-act="cs-new" data-id="${id}">Thêm lịch</button></div>
    <ul>${pend.map(k => careItem(k, 'drawer')).join('') || none('Chưa có lịch nào đang chờ.')}${past.map(k => careItem(k, 'drawer')).join('')}</ul></section>
  <section class="sec"><div class="ph"><h2>Cơ hội bán hàng</h2><button type="button" class="lnk w" data-act="ch-new" data-id="${id}">Thêm cơ hội</button></div>
    <ul>${x.deals.slice().sort((a, b) => str(b.createdAt).localeCompare(str(a.createdAt))).map(dealRow).join('') || none('Chưa có cơ hội nào.')}</ul></section>
  <section class="sec"><div class="ph"><h2>Lịch sử tương tác</h2><button type="button" class="lnk w" data-act="it-new" data-id="${id}">Ghi tương tác</button></div>
    <ul>${x.its.map(itRow).join('') || none('Chưa có tương tác nào.')}</ul></section>`;
}

/* ---------- biểu mẫu ---------- */
const custOpts = () => [['', 'Chọn khách hàng…'], ...[...D.customers.values()].sort(byName).map(c => [c.id, `${c.name} · ${str(c.phone)}${c.code ? ' · ' + c.code : ''}`])];
function field(f, v) {
  const id = 'f-' + f.id, cls = 'fld' + (f.w ? ' s2' : '');
  v = v == null ? '' : v;
  if (f.t === 'info') return `<p class="s2 mu">${f.html}</p>`;
  if (f.t === 'check') return `<label class="chk s2"><input type="checkbox" id="${id}" data-f="${f.id}"${v ? ' checked' : ''}> ${esc(f.l)}</label>`;
  const lab = `<label for="${id}">${esc(f.l)}${f.req ? ' <em>*</em>' : ''}</label>`;
  const ph = f.ph ? ` placeholder="${esc(f.ph)}"` : '';
  let inp;
  switch (f.t) {
    case 'select': inp = `<select id="${id}" data-f="${f.id}">${opts(f.o, v)}</select>`; break;
    case 'cust': inp = `<select id="${id}" data-f="${f.id}">${opts(custOpts(), v)}</select>`; break;
    case 'area': inp = `<textarea id="${id}" data-f="${f.id}" rows="${f.rows || 3}"${ph}>${esc(v)}</textarea>`; break;
    case 'list': inp = `<input id="${id}" data-f="${f.id}" list="${id}-l" value="${esc(v)}" autocomplete="off"${ph}><datalist id="${id}-l">${staffList().map(s => `<option value="${esc(s)}"></option>`).join('')}</datalist>`; break;
    case 'money': inp = `<input id="${id}" data-f="${f.id}" data-money="" inputmode="numeric" autocomplete="off" value="${esc(+digits(v) ? nf.format(+digits(v)) : '')}" placeholder="Ví dụ: 2.500.000">`; break;
    case 'due': inp = `<input id="${id}" data-f="${f.id}" type="date" value="${esc(v)}"><div class="quick">${QUICK.map(([d, l]) => `<button type="button" data-act="due" data-id="${d}">${l}</button>`).join('')}</div>`; break;
    default: inp = `<input id="${id}" data-f="${f.id}" type="${f.t || 'text'}" value="${esc(v)}"${ph}${f.t === 'tel' ? ' inputmode="tel" autocomplete="off"' : ''}>`;
  }
  return `<div class="${cls}">${lab}${inp}</div>`;
}
function gather() {
  const o = {};
  for (const el of $('dlg-b').querySelectorAll('[data-f]')) o[el.dataset.f] = el.type === 'checkbox' ? el.checked : el.value.trim();
  return o;
}

const FORMS = {
  customer: {
    col: 'customers', del: 'kh-del',
    title: r => r ? 'Sửa hồ sơ ' + str(r.code) : 'Thêm khách hàng',
    init: (r, p) => r ? { ...r, tags: tagsOf(r).join(', ') } : { status: 'tiem-nang', source: SOURCES[0], group: GROUPS[0], owner: pref.staff || '', ...p },
    fields: () => [
      { id: 'name', l: 'Họ và tên', req: 1, w: 1 },
      { id: 'phone', l: 'Số điện thoại', t: 'tel', req: 1, ph: 'Ví dụ: 0912 555 101' },
      { id: 'email', l: 'Email', t: 'email' },
      { id: 'gender', l: 'Giới tính', t: 'select', o: [['', 'Chưa rõ'], 'Nữ', 'Nam', 'Khác'] },
      { id: 'dob', l: 'Ngày sinh', t: 'date' },
      { id: 'address', l: 'Địa chỉ', w: 1 },
      { id: 'status', l: 'Trạng thái', t: 'select', o: ST.map(s => [s.id, s.n]) },
      { id: 'source', l: 'Nguồn khách hàng', t: 'select', o: SOURCES },
      { id: 'group', l: 'Nhóm khách hàng', t: 'select', o: GROUPS },
      { id: 'specialty', l: 'Chuyên khoa quan tâm', t: 'select', o: [['', 'Chọn chuyên khoa'], ...SPECS] },
      { id: 'owner', l: 'Nhân viên phụ trách', t: 'list' },
      { id: 'insurance', l: 'Số thẻ BHYT' },
      { id: 'company', l: 'Cơ quan / doanh nghiệp' },
      { id: 'tags', l: 'Nhãn, cách nhau bởi dấu phẩy', ph: 'khám định kỳ, VIP' },
      { id: 'medical', l: 'Tiền sử bệnh, dị ứng', t: 'area', w: 1 },
      { id: 'note', l: 'Ghi chú', t: 'area', w: 1 },
    ],
    save(v, r, m) {
      const ph = digits(v.phone);
      if (ph.length < 9 || ph.length > 12) return 'Số điện thoại cần có từ 9 đến 12 chữ số.';
      if (v.email && !/^\S+@\S+\.\S+$/.test(v.email)) return 'Email chưa đúng định dạng.';
      if (v.dob && v.dob > today()) return 'Ngày sinh không thể ở tương lai.';
      const dup = [...D.customers.values()].find(c => c.id !== (r && r.id) && digits(c.phone) === ph);
      if (dup && m.warned !== ph) { m.warned = ph; return `Số điện thoại trùng với hồ sơ ${str(dup.code)} ${dup.name}. Bấm Lưu lần nữa nếu vẫn muốn lưu (ví dụ phụ huynh và con dùng chung số).`; }
      const o = { ...(r || { id: uid(), code: nextCode(), createdAt: nowISO() }), ...v, tags: v.tags.split(',').map(s => s.trim()).filter(Boolean) };
      return { ch: [{ col: 'customers', put: o }], msg: r ? 'Đã cập nhật hồ sơ ' + o.name : `Đã thêm ${o.name} (${o.code})`, then: r ? null : () => openDrawer(o.id) };
    },
  },
  interaction: {
    col: 'interactions', del: 'it-del',
    title: r => r ? 'Sửa tương tác' : 'Ghi lại tương tác',
    init: (r, p) => r ? { ...r } : { type: IT_TYPES[0], at: localDT(), outcome: IT_RES[1], staff: pref.staff || '', ...p },
    fields: () => [
      { id: 'customerId', l: 'Khách hàng', t: 'cust', req: 1, w: 1 },
      { id: 'type', l: 'Hình thức', t: 'select', o: IT_TYPES },
      { id: 'at', l: 'Thời gian', t: 'datetime-local', req: 1 },
      { id: 'content', l: 'Nội dung trao đổi', t: 'area', req: 1, w: 1, rows: 4 },
      { id: 'outcome', l: 'Kết quả', t: 'select', o: IT_RES },
      { id: 'staff', l: 'Nhân viên', t: 'list' },
    ],
    save(v, r) {
      if (!D.customers.has(v.customerId)) return 'Vui lòng chọn khách hàng.';
      rememberStaff(v.staff);
      const o = { ...(r || { id: uid(), createdAt: nowISO() }), ...v };
      return { ch: [{ col: 'interactions', put: o }], msg: r ? 'Đã cập nhật tương tác' : 'Đã ghi tương tác với ' + cname(v.customerId) };
    },
  },
  deal: {
    col: 'deals', del: 'ch-del',
    title: r => r ? 'Sửa cơ hội' : 'Thêm cơ hội bán hàng',
    init: (r, p) => r ? { ...r } : { stage: 'moi', expected: addDays(today(), 14), owner: pref.staff || '', ...p },
    fields: () => [
      { id: 'title', l: 'Tên cơ hội hoặc gói dịch vụ', req: 1, w: 1, ph: 'Ví dụ: Gói khám sức khoẻ tổng quát' },
      { id: 'customerId', l: 'Khách hàng', t: 'cust', req: 1, w: 1 },
      { id: 'value', l: 'Giá trị dự kiến (₫)', t: 'money', req: 1 },
      { id: 'stage', l: 'Giai đoạn', t: 'select', o: STAGES.map(s => [s.id, `${s.n} · ${s.p}%`]) },
      { id: 'specialty', l: 'Chuyên khoa', t: 'select', o: [['', 'Chọn chuyên khoa'], ...SPECS] },
      { id: 'expected', l: 'Ngày dự kiến chốt', t: 'date' },
      { id: 'owner', l: 'Nhân viên phụ trách', t: 'list' },
      { id: 'note', l: 'Ghi chú', t: 'area', w: 1, ph: 'Nhu cầu, báo giá đã gửi, lý do thất bại…' },
    ],
    save(v, r) {
      if (!D.customers.has(v.customerId)) return 'Vui lòng chọn khách hàng.';
      const value = +digits(v.value);
      if (!value) return 'Vui lòng nhập giá trị dự kiến.';
      rememberStaff(v.owner);
      const o = { ...(r || { id: uid(), createdAt: nowISO() }), ...v, value };
      if (!CLOSED(o.stage)) delete o.closedAt;
      else if (!(r && r.stage === o.stage && r.closedAt)) o.closedAt = today();
      const ch = [{ col: 'deals', put: o }];
      const extra = winBump(ch, o, r);
      return { ch, msg: (r ? 'Đã cập nhật cơ hội' : `Đã thêm cơ hội “${o.title}”`) + extra };
    },
  },
  care: {
    col: 'care', del: 'cs-del',
    title: r => r ? 'Sửa lịch chăm sóc' : 'Thêm lịch chăm sóc',
    init: (r, p) => r ? { ...r } : { type: CARE_TYPES[1], channel: CHANNELS[0], due: addDays(today(), 1), time: '', staff: pref.staff || '', ...p },
    fields: r => [
      { id: 'customerId', l: 'Khách hàng', t: 'cust', req: 1, w: 1 },
      { id: 'type', l: 'Loại chăm sóc', t: 'select', o: CARE_TYPES },
      { id: 'channel', l: 'Kênh liên hệ', t: 'select', o: CHANNELS },
      { id: 'due', l: 'Ngày thực hiện', t: 'due', req: 1 },
      { id: 'time', l: 'Giờ (không bắt buộc)', t: 'time' },
      { id: 'staff', l: 'Người thực hiện', t: 'list' },
      ...(r ? [{ id: 'status', l: 'Tình trạng', t: 'select', o: CARE_ST }] : []),
      { id: 'note', l: 'Nội dung cần làm', t: 'area', w: 1 },
      ...(r ? [{ id: 'result', l: 'Kết quả', t: 'area', w: 1 }] : []),
    ],
    save(v, r) {
      if (!D.customers.has(v.customerId)) return 'Vui lòng chọn khách hàng.';
      rememberStaff(v.staff);
      const o = { ...(r || { id: uid(), createdAt: nowISO(), status: 'cho' }), ...v };
      if (o.status === 'cho') delete o.doneAt; else if (!o.doneAt) o.doneAt = localDT();
      return { ch: [{ col: 'care', put: o }], msg: r ? 'Đã cập nhật lịch chăm sóc' : `Đã lên lịch ${o.type.toLowerCase()} ngày ${fmtD(o.due)}` };
    },
  },
  done: {
    col: 'care', ok: 'Xác nhận hoàn thành',
    title: r => 'Hoàn thành: ' + str(r && r.type).toLowerCase(),
    init: r => ({ result: '', outcome: IT_RES[0], log: true, next: '', nextType: r.type }),
    fields: r => [
      { id: 'info', t: 'info', html: `${esc(cname(r.customerId))} · ${esc(fmtD(r.due))}${r.note ? ' · ' + esc(r.note) : ''}` },
      { id: 'result', l: 'Kết quả chăm sóc', t: 'area', req: 1, w: 1, rows: 4, ph: 'Ví dụ: Khách khoẻ, huyết áp ổn định, hẹn tái khám sau 1 tháng' },
      { id: 'outcome', l: 'Đánh giá', t: 'select', o: IT_RES },
      { id: 'next', l: 'Lên lịch tiếp theo', t: 'select', o: NEXT },
      { id: 'nextType', l: 'Loại lịch tiếp theo', t: 'select', o: CARE_TYPES },
      { id: 'log', l: 'Ghi vào lịch sử tương tác của khách hàng', t: 'check' },
    ],
    save(v, r) {
      const stamp = localDT(), t = today();
      const ch = [{ col: 'care', put: { ...r, status: 'done', result: v.result, doneAt: stamp } }];
      if (v.log) ch.push({ col: 'interactions', put: { id: uid(), customerId: r.customerId, type: CH2IT[r.channel] || 'Khác', at: stamp, content: `${r.type}: ${v.result}`, outcome: v.outcome, staff: str(r.staff) || pref.staff || '', careId: r.id, createdAt: nowISO() } });
      if (v.next) ch.push({ col: 'care', put: { id: uid(), customerId: r.customerId, type: v.nextType, channel: str(r.channel), due: addDays(t, +v.next), time: str(r.time), staff: str(r.staff), note: '', status: 'cho', createdAt: nowISO() } });
      return { ch, msg: 'Đã hoàn thành lịch chăm sóc' + (v.next ? ' · lịch tiếp theo ngày ' + fmtD(addDays(t, +v.next)) : '') };
    },
  },
  import: {
    ok: 'Nhập dữ liệu',
    title: () => 'Nhập dữ liệu từ bản sao lưu',
    init: () => ({ json: '' }),
    fields: () => [
      { id: 'info', t: 'info', html: 'Dán nội dung bản sao lưu (JSON) đã sao chép bằng nút “Sao chép bản sao lưu”. Bản ghi trùng mã sẽ được ghi đè, các bản ghi khác giữ nguyên.' },
      { id: 'json', l: 'Nội dung bản sao lưu', t: 'area', req: 1, w: 1, rows: 8 },
    ],
    save(v) {
      let o;
      try { o = JSON.parse(v.json); } catch (e) { return 'Nội dung không phải JSON hợp lệ.'; }
      const list = [];
      for (const c of COLS) for (const r of (Array.isArray(o && o[c]) ? o[c] : [])) {
        if (r && typeof r === 'object' && typeof r.id === 'string' && /^[\w.~:@+-]{1,120}$/.test(r.id) && r.id !== '.' && r.id !== '..' && VALID[c](r)) list.push({ col: c, put: r });
      }
      if (!list.length) return 'Không tìm thấy bản ghi hợp lệ nào để nhập.';
      return { bulk: list, msg: `Đã nhập ${list.length} bản ghi` };
    },
  },
};

const dlg = $('dlg');
function openForm(kind, id = null, pre = {}, restore = null) {
  if (!canWrite) { toast('Bạn chỉ có quyền xem.'); return; }
  const K = FORMS[kind], r = id ? D[K.col].get(id) : null;
  if (id && !r) { toast('Không tìm thấy bản ghi, có thể đã bị xoá.'); return; }
  if (K.col && K.col !== 'customers' && !D.customers.size) { toast('Hãy thêm khách hàng trước.'); return; }
  ui.modal = { kind, id, pre };
  $('dlg-t').textContent = K.title(r);
  const v = { ...K.init(r, pre), ...(restore || {}) };
  $('dlg-b').innerHTML = '<div class="grid">' + K.fields(r).map(f => field(f, v[f.id])).join('') + '</div>';
  $('dlg-e').textContent = '';
  $('dlg-a').innerHTML = (r && K.del ? `<button type="button" class="danger" data-act="${K.del}" data-id="${esc(r.id)}">Xoá</button>` : '')
    + '<span class="sp"></span><button type="button" class="ghost" data-act="dlg-close">Huỷ</button>'
    + `<button type="submit" class="pri">${esc(K.ok || 'Lưu')}</button>`;
  if (!dlg.open) dlg.showModal();
  const els = [...$('dlg-b').querySelectorAll('input,select,textarea')];
  (els.find(e => !(e.id === 'f-customerId' && e.value)) || els[0])?.focus();
}
function ask(title, msg, ok = 'Xoá') {
  return new Promise(res => {
    if (ui.modal && ui.modal.resolve) ui.modal.resolve(false);
    ui.modal = { kind: 'confirm', resolve: res };
    $('dlg-t').textContent = title;
    $('dlg-b').innerHTML = `<p>${esc(msg)}</p>`;
    $('dlg-e').textContent = '';
    $('dlg-a').innerHTML = `<span class="sp"></span><button type="button" class="ghost" data-act="dlg-close">Huỷ</button><button type="submit" class="danger-fill">${esc(ok)}</button>`;
    if (!dlg.open) dlg.showModal();
    $('dlg-a').querySelector('.ghost').focus();
  });
}
function showText(title, text) {
  ui.modal = { kind: 'confirm', resolve: null };
  $('dlg-t').textContent = title;
  $('dlg-b').innerHTML = '<p>Trình duyệt không cho sao chép tự động. Hãy chọn toàn bộ nội dung dưới đây và sao chép thủ công.</p><textarea id="f-out" rows="10" readonly></textarea>';
  $('f-out').value = text;
  $('dlg-e').textContent = '';
  $('dlg-a').innerHTML = '<span class="sp"></span><button type="button" class="pri" data-act="dlg-close">Đóng</button>';
  if (!dlg.open) dlg.showModal();
  $('f-out').select();
}
dlg.addEventListener('close', () => {
  const m = ui.modal;
  ui.modal = null;
  if (m && m.resolve) m.resolve(false);
});
$('dlg-f').addEventListener('submit', async e => {
  e.preventDefault();
  const m = ui.modal;
  if (!m) return;
  if (m.kind === 'confirm') { const r = m.resolve; m.resolve = null; dlg.close(); if (r) r(true); return; }
  const K = FORMS[m.kind], rec = m.id ? D[K.col].get(m.id) : null;
  if (m.id && !rec) { $('dlg-e').textContent = 'Bản ghi này vừa bị xoá ở nơi khác.'; return; }
  const v = gather();
  for (const f of K.fields(rec)) {
    if (f.req && !v[f.id]) {
      $('dlg-e').textContent = (/select|cust|date|due|datetime/.test(f.t || '') ? 'Vui lòng chọn ' : 'Vui lòng nhập ') + f.l.toLowerCase() + '.';
      $('f-' + f.id)?.focus();
      return;
    }
  }
  const r = K.save(v, rec, m);
  if (typeof r === 'string') { $('dlg-e').textContent = r; return; }
  dlg.close();
  if (r.bulk) { if (await runBulk(r.bulk, 'Đang nhập dữ liệu')) toast(r.msg); return; }
  if (await commit(r.msg, r.ch) && r.then) r.then();
});
$('dlg-b').addEventListener('focusout', e => {
  const el = e.target;
  if (el.dataset && el.dataset.money != null) { const n = +digits(el.value); el.value = n ? nf.format(n) : ''; }
});

/* ---------- thao tác ---------- */
async function delCustomer(id) {
  const c = D.customers.get(id);
  if (!c) return;
  const rel = col => [...D[col].values()].filter(r => r.customerId === id);
  const its = rel('interactions'), ds = rel('deals'), cs = rel('care');
  const ok = await ask(`Xoá hồ sơ ${c.name}?`, `Hồ sơ ${str(c.code)} cùng ${its.length} tương tác, ${ds.length} cơ hội và ${cs.length} lịch chăm sóc sẽ bị xoá. Bạn có thể bấm Hoàn tác ngay sau khi xoá.`);
  if (!ok) return;
  if (ui.drawer === id) closeDrawer();
  commit('Đã xoá hồ sơ ' + c.name, [
    ...its.map(r => ({ col: 'interactions', del: r.id })),
    ...ds.map(r => ({ col: 'deals', del: r.id })),
    ...cs.map(r => ({ col: 'care', del: r.id })),
    { col: 'customers', del: id },
  ]);
}
async function loadDemo() {
  if (!loaded || D.customers.size || busy) return;
  if (typeof window.CRM_DEMO !== 'function') { toast('Thiếu tệp dữ liệu mẫu.'); return; }
  const d = window.CRM_DEMO({ today: today(), addDays });
  const list = COLS.flatMap(c => d[c].map(r => ({ col: c, put: r })));
  if (await runBulk(list, 'Đang tạo dữ liệu mẫu')) toast(`Đã tải ${d.customers.length} khách hàng mẫu`);
}
async function clearDemo() {
  const demoC = new Set([...D.customers.values()].filter(c => c.demo).map(c => c.id));
  const list = COLS.flatMap(col => [...D[col].values()].filter(r => r.demo || demoC.has(r.customerId)).map(r => ({ col, del: r.id })));
  if (!list.length) return;
  const ok = await ask('Xoá dữ liệu mẫu?', `${list.length} bản ghi mẫu sẽ bị xoá, gồm cả tương tác, cơ hội và lịch bạn đã thêm cho khách hàng mẫu. Dữ liệu của khách hàng khác được giữ nguyên.`, 'Xoá dữ liệu mẫu');
  if (!ok) return;
  if (ui.drawer && demoC.has(ui.drawer)) closeDrawer();
  if (await runBulk(list, 'Đang xoá dữ liệu mẫu')) toast('Đã xoá dữ liệu mẫu');
}
function copy(text, ok, title) {
  const fail = () => showText(title, text);
  try { navigator.clipboard.writeText(text).then(() => toast(ok), fail); } catch (e) { fail(); }
}
function copyTable() {
  const head = ['Mã KH', 'Họ tên', 'Điện thoại', 'Email', 'Giới tính', 'Ngày sinh', 'Địa chỉ', 'Trạng thái', 'Nguồn', 'Nhóm', 'Chuyên khoa', 'Phụ trách', 'Nhãn', 'Ghi chú'];
  const rows = khList.map(c => [c.code, c.name, c.phone, c.email, c.gender, fmtD(c.dob), c.address, stOf(c.status).n, c.source, c.group, c.specialty, c.owner, tagsOf(c).join(', '), c.note]);
  const tsv = [head, ...rows].map(r => r.map(v => str(v).replace(/[\t\r\n]+/g, ' ')).join('\t')).join('\n');
  copy(tsv, `Đã sao chép ${rows.length} khách hàng. Dán vào Excel hoặc Google Sheets.`, 'Bảng khách hàng');
}
function copyBackup() {
  const o = { app: 'crm-phong-kham', version: 1, exportedAt: nowISO(), ...Object.fromEntries(COLS.map(c => [c, [...D[c].values()]])) };
  const n = COLS.reduce((s, c) => s + D[c].size, 0);
  copy(JSON.stringify(o), `Đã sao chép bản sao lưu gồm ${n} bản ghi. Hãy dán vào một tệp văn bản để cất giữ.`, 'Bản sao lưu');
}
function resetKH() {
  Object.assign(ui.kh, { q: '', st: '', src: '', grp: '', own: '', lim: 100 });
  $('q-kh').value = '';
  for (const id of ['f-src', 'f-grp', 'f-own']) $(id).value = '';
}

const ACT = {
  open: id => openDrawer(id),
  'dr-close': () => closeDrawer(),
  'dlg-close': () => dlg.close(),
  'kh-new': () => openForm('customer'),
  'kh-edit': id => openForm('customer', id),
  'kh-del': id => delCustomer(id),
  'kh-copy': () => copyTable(),
  'kh-reset': () => { resetKH(); schedule(); },
  'kh-more': () => { ui.kh.lim += 100; schedule(); },
  'kh-st': id => { resetKH(); ui.kh.st = id; location.hash = 'khach-hang'; schedule(); },
  'kh-src': id => { resetKH(); ui.kh.src = id; $('f-src').value = id; location.hash = 'khach-hang'; schedule(); },
  'it-new': id => openForm('interaction', null, id ? { customerId: id } : {}),
  'it-edit': id => openForm('interaction', id),
  'it-del': id => { if (dlg.open) dlg.close(); commit('Đã xoá tương tác', [{ col: 'interactions', del: id }]); },
  'ch-new': id => openForm('deal', null, id ? { customerId: id } : {}),
  'ch-edit': id => openForm('deal', id),
  'ch-del': id => { const d = D.deals.get(id); if (dlg.open) dlg.close(); commit(`Đã xoá cơ hội “${str(d && d.title)}”`, [{ col: 'deals', del: id }]); },
  'ch-mv': (id, b) => moveDeal(id, b.dataset.to),
  'cs-new': id => openForm('care', null, id ? { customerId: id } : {}),
  'cs-edit': id => openForm('care', id),
  'cs-del': id => { if (dlg.open) dlg.close(); commit('Đã xoá lịch chăm sóc', [{ col: 'care', del: id }]); },
  'cs-done': id => openForm('done', id),
  bday: (id, b) => commit('Đã lên lịch chúc mừng sinh nhật ' + cname(id), [{ col: 'care', put: { id: uid(), customerId: id, type: 'Chúc mừng sinh nhật', channel: 'SMS', due: b.dataset.d, time: '08:00', staff: pref.staff || str(D.customers.get(id)?.owner), note: '', status: 'cho', createdAt: nowISO() } }]),
  due: d => { const el = $('f-due'); if (el) el.value = addDays(today(), +d); },
  'demo-load': () => loadDemo(),
  'demo-clear': () => clearDemo(),
  'bk-copy': () => copyBackup(),
  'bk-import': () => openForm('import'),
};
document.addEventListener('click', e => {
  const b = e.target.closest('[data-act]');
  if (b) { const f = ACT[b.dataset.act]; if (f) f(b.dataset.id, b); return; }
  const tr = e.target.closest('tr[data-id]');
  if (tr && !e.target.closest('a,button')) openDrawer(tr.dataset.id);
});
$('scrim').addEventListener('click', closeDrawer);

/* kéo thả thẻ cơ hội */
let dragId = null;
const board = $('board');
board.addEventListener('dragstart', e => {
  const c = e.target.closest && e.target.closest('.card');
  if (!c || !canWrite) return;
  dragId = c.dataset.id;
  c.classList.add('drag');
  e.dataTransfer.effectAllowed = 'move';
  try { e.dataTransfer.setData('text/plain', dragId); } catch (err) { /* bỏ qua */ }
});
board.addEventListener('dragover', e => {
  const l = e.target.closest && e.target.closest('.lane');
  if (!l || !dragId) return;
  e.preventDefault();
  e.dataTransfer.dropEffect = 'move';
  for (const x of board.querySelectorAll('.lane.over')) if (x !== l) x.classList.remove('over');
  l.classList.add('over');
});
board.addEventListener('dragleave', e => {
  const l = e.target.closest && e.target.closest('.lane');
  if (l && !l.contains(e.relatedTarget)) l.classList.remove('over');
});
board.addEventListener('drop', e => {
  const l = e.target.closest && e.target.closest('.lane');
  if (!l || !dragId) return;
  e.preventDefault();
  const id = dragId;
  dragId = null;
  l.classList.remove('over');
  moveDeal(id, l.dataset.stage);
});
board.addEventListener('dragend', () => {
  dragId = null;
  for (const x of board.querySelectorAll('.over,.drag')) x.classList.remove('over', 'drag');
});

/* thông báo, hoàn tác, chú giải */
let toastT = 0;
function toast(msg, undo) {
  const el = $('toast');
  el.innerHTML = `<span>${esc(msg)}</span>${undo ? '<button type="button" id="undo">Hoàn tác</button>' : ''}`;
  if (undo) { lastUndo = undo; $('undo').onclick = () => { const u = lastUndo; lastUndo = null; hideToast(); if (u) u(); }; }
  requestAnimationFrame(() => el.classList.add('on'));
  clearTimeout(toastT);
  toastT = setTimeout(hideToast, undo ? 9000 : 4500);
}
function hideToast() { $('toast').classList.remove('on'); }
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && !dlg.open && ui.drawer) { closeDrawer(); return; }
  if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'z' && lastUndo && !dlg.open && !/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) {
    e.preventDefault();
    const u = lastUndo;
    lastUndo = null;
    hideToast();
    u();
  }
});
const tip = $('tip');
function showTip(el) {
  const t = el.dataset.tip;
  if (!t) { tip.hidden = true; return; }
  tip.textContent = t;
  tip.hidden = false;
  const r = el.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + 'px';
  tip.style.top = (r.top - h - 8 < 8 ? r.bottom + 8 : r.top - h - 8) + 'px';
}
document.addEventListener('pointerover', e => { const el = e.target.closest && e.target.closest('[data-tip]'); if (el) showTip(el); else tip.hidden = true; });
document.addEventListener('focusin', e => { const el = e.target.closest && e.target.closest('[data-tip]'); if (el) showTip(el); else tip.hidden = true; });
addEventListener('scroll', () => { tip.hidden = true; }, true);

/* xuất Markdown của claude.ai: trao toàn bộ danh sách, không chỉ phần đang hiện */
addEventListener('claude:export', e => {
  const set = e.detail && e.detail.setRows;
  if (!set) return;
  set('#kh-table', [...D.customers.values()].sort(byName).map(c => ({ 'Mã KH': str(c.code), 'Họ tên': str(c.name), 'Điện thoại': str(c.phone), 'Email': str(c.email), 'Trạng thái': stOf(c.status).n, 'Nguồn': str(c.source), 'Nhóm': str(c.group), 'Phụ trách': str(c.owner), 'Ngày sinh': fmtD(c.dob), 'Địa chỉ': str(c.address) })));
  set('#cs-list', [...D.care.values()].filter(live).sort(byDue).map(k => ({ 'Ngày': fmtD(k.due), 'Giờ': str(k.time), 'Khách hàng': cname(k.customerId), 'Loại': str(k.type), 'Kênh': str(k.channel), 'Tình trạng': (CARE_ST.find(s => s[0] === k.status) || CARE_ST[0])[1], 'Nội dung': str(k.note), 'Kết quả': str(k.result), 'Người thực hiện': str(k.staff) })));
});

/* ---------- điều hướng và khởi động ---------- */
function route() {
  const h = location.hash.slice(1);
  ui.view = VIEWS.includes(h) ? h : 'tong-quan';
  for (const v of VIEWS) $('v-' + v).hidden = v !== ui.view;
  for (const a of document.querySelectorAll('#nav a')) {
    if (a.dataset.v === ui.view) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  }
  schedule();
}
addEventListener('hashchange', () => { route(); scrollTo(0, 0); });

function initControls() {
  fillSel('f-src', [['', 'Mọi nguồn'], ...SOURCES], ui.kh.src);
  fillSel('f-grp', [['', 'Mọi nhóm'], ...GROUPS], ui.kh.grp);
  fillSel('f-sort', SORTS.slice(), ui.kh.sort);
  fillSel('f-ch-spec', [['', 'Mọi chuyên khoa'], ...SPECS], ui.ch.spec);
  fillSel('f-cs-st', [['cho', 'Cần thực hiện'], ['done', 'Đã hoàn thành'], ['all', 'Tất cả']], ui.cs.st);
  fillSel('f-cs-type', [['', 'Mọi loại chăm sóc'], ...CARE_TYPES], ui.cs.type);
  $('q-kh').value = ui.kh.q;
  $('q-ch').value = ui.ch.q;
  $('q-cs').value = ui.cs.q;
  const bind = (id, obj, key) => $(id).addEventListener(id.startsWith('q-') ? 'input' : 'change', e => {
    obj[key] = e.target.value;
    if ('lim' in obj) obj.lim = 100;
    schedule();
  });
  bind('q-kh', ui.kh, 'q'); bind('f-src', ui.kh, 'src'); bind('f-grp', ui.kh, 'grp'); bind('f-own', ui.kh, 'own'); bind('f-sort', ui.kh, 'sort');
  bind('q-ch', ui.ch, 'q'); bind('f-ch-own', ui.ch, 'own'); bind('f-ch-spec', ui.ch, 'spec');
  bind('q-cs', ui.cs, 'q'); bind('f-cs-st', ui.cs, 'st'); bind('f-cs-type', ui.cs, 'type'); bind('f-cs-own', ui.cs, 'own');
  initChips();
}

/* giữ bộ lọc, hồ sơ đang mở và biểu mẫu đang nhập khi trang được cập nhật phiên bản mới */
const HOT = window.claude && window.claude.hot;
if (HOT && HOT.snapshot) HOT.snapshot(() => ({
  ui: {
    kh: ui.kh, ch: ui.ch, cs: ui.cs, drawer: ui.drawer,
    modal: ui.modal && ui.modal.kind !== 'confirm' ? { kind: ui.modal.kind, id: ui.modal.id, pre: ui.modal.pre, vals: gather() } : null,
  },
}));
function start(data) {
  const s = data && data.ui;
  if (s) {
    Object.assign(ui.kh, s.kh || {});
    Object.assign(ui.ch, s.ch || {});
    Object.assign(ui.cs, s.cs || {});
    pendingDrawer = s.drawer || null;
    pendingModal = s.modal || null;
  }
  initControls();
  route();
  boot();
}
if (HOT && HOT.ready) HOT.ready(start); else start((HOT && HOT.data) || {});
})();
