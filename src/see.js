(type) => {
  const actionable = Array.from(document.querySelectorAll(selector));
  const active = actionable.filter(enabled);

  // ---- identity -------------------------------------------------------------
  const ROLE = el => (el.getAttribute('role') || '').toLowerCase();
  const TYPE = el => (el.getAttribute('type') || '').toLowerCase();
  const TAG = el => (el.localName || el.tagName || '').toLowerCase();

  // ---- absolute structural selector: html > body > ... > tag:nth-of-type(n) --
  // Pure read-only walk. No ids, no classes, no data-attributes are ever written.
  const toSelector = el => {
    if (!el || el.nodeType !== 1) return null;
    const parts = [];
    let node = el, top = el;
    while (node && node.nodeType === 1) {
      const parent = node.parentElement;
      const root = node.getRootNode ? node.getRootNode() : null;
      const inShadow = !parent && root && root.host;
      const siblings = parent ? parent.children : (inShadow ? root.children : null);
      const container = parent || (inShadow ? root.host : null);

      let part = TAG(node);
      if (siblings) {
        const tag = TAG(node);
        const same = Array.from(siblings).filter(c => c.nodeType === 1 && TAG(c) === tag);
        if (same.length > 1) part += ':nth-of-type(' + (same.indexOf(node) + 1) + ')';
      }
      parts.unshift(part);
      if (!container) break;
      top = container;
      node = container;
    }
    if (top !== document.documentElement) return null;   // detached/partial path
    return parts.length ? parts.join(' > ') : null;
  };

  // ---- visibility / occlusion ----------------------------------------------
  const visible = el => {
    if (typeof el.checkVisibility === 'function')
      return el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true });
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return false;
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const cs = getComputedStyle(n);
      if (cs.display === 'none' || cs.visibility !== 'visible' || cs.opacity === '0') return false;
    }
    return true;
  };

  // only judged when the centre is actually on screen; offscreen => let Playwright scroll
  const occluded = el => {
    const r = el.getBoundingClientRect();
    const x = r.x + r.width / 2, y = r.y + r.height / 2;
    if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) return false;
    if (getComputedStyle(el).pointerEvents === 'none') return true;
    const hit = document.elementFromPoint(x, y);
    return !!hit && !(el === hit || el.contains(hit));
  };

  // ---- href / file / classify ----------------------------------------------
  const OK_SCHEME = /^(https?|mailto|tel):$/i;
  const hrefOf = el => {
    let target = null;
    for (let n = el; n && n.nodeType === 1; n = n.parentElement)
      if (n.matches('a[href], area[href]')) { target = n; break; }
    if (!target) {
      const inner = el.querySelectorAll ? el.querySelectorAll('a[href]') : [];
      if (inner.length === 1) target = inner[0];
    }
    if (!target) return null;
    const raw = target.getAttribute('href');
    if (!raw || raw.startsWith('#')) return null;
    try {
      const u = new URL(target.href, document.baseURI);
      return OK_SCHEME.test(u.protocol) ? u.href : null;
    } catch { return null; }
  };

  const fileControl = (el, depth = 0) => {
    if (!el || el.nodeType !== 1) return null;
    if (el.tagName === 'INPUT' && TYPE(el) === 'file') return el;
    const byFor = el.getAttribute('for') ? document.getElementById(el.getAttribute('for')) : null;
    const sib = el.nextElementSibling;
    const candidates = [byFor, el.querySelector && el.querySelector('input[type=file]'),
      sib && sib.matches && sib.matches('input[type=file]') ? sib : null];
    for (const c of candidates)
      if (c && c.tagName === 'INPUT' && TYPE(c) === 'file') return c;
    const lbl = depth < 2 && el.closest ? el.closest('label') : null;
    return lbl && lbl !== el ? fileControl(lbl, depth + 1) : null;
  };

  const isNavigate = el => !!hrefOf(el);
  const isFile = el => !!fileControl(el);
  const NON_TEXT = new Set(['checkbox', 'radio', 'submit', 'button', 'reset', 'image', 'file', 'hidden', 'range', 'color']);
  const FOCUSABLE = 'input, select, textarea, [contenteditable=""], [contenteditable="true"], [role="textbox"], [role="searchbox"]';

  const isFill = el => el.tagName === 'TEXTAREA' || el.isContentEditable
    || ['textbox', 'searchbox'].includes(ROLE(el))
    || (el.tagName === 'INPUT' && !NON_TEXT.has(TYPE(el)));

  const isSelect = el => {
    if (el.tagName === 'SELECT') return true;
    if (!['listbox', 'combobox'].includes(ROLE(el))) return false;
    // a role=combobox wrapper around a real field is a container, not a control
    return !(el.querySelector && el.querySelector(FOCUSABLE));
  };

  const isToggle = el => el.matches('input[type=checkbox], input[type=radio]')
    || ['checkbox', 'radio', 'switch'].includes(ROLE(el));

  const isClick = el => {
    if (isNavigate(el) || isFill(el) || isSelect(el) || isToggle(el)) return false;
    const tag = el.tagName, role = ROLE(el);
    if (tag === 'BUTTON' || tag === 'SUMMARY') return true;
    if (tag === 'INPUT') return ['button', 'submit', 'reset', 'image'].includes(TYPE(el));
    if (['button', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'tab'].includes(role)) return true;
    if (el.hasAttribute('onclick')) return true;
    return el.tabIndex >= 0;          // focusable non-field: custom widget
  };

  // single source of truth: bucket membership and =use= both come from here
  const classify = el => {
    if (isFile(el)) return 'file';
    if (isSelect(el)) return 'select';
    if (isToggle(el)) return 'toggle';
    if (isFill(el)) return 'fill';
    if (isNavigate(el)) return 'navigate';
    if (isClick(el)) return 'click';
    return null;
  };

  // ---- labelling ------------------------------------------------------------
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();

  const resolveIds = ids =>
    clean(ids.split(/\s+/).map(id => document.getElementById(id) ? document.getElementById(id).textContent : '').join(' '));

  const context = el => {
    const labelled = el.getAttribute('aria-labelledby');
    const fromIds = labelled ? resolveIds(labelled) : '';
    const out = fromIds
      || clean(el.getAttribute('aria-label'))
      || clean(el.labels && el.labels[0] ? el.labels[0].textContent : '')
      || (el.tagName === 'INPUT' && ['button', 'submit', 'reset'].includes(TYPE(el)) ? clean(el.value) : '')
      || clean(el.getAttribute('placeholder'))
      || clean(el.getAttribute('title'))
      || clean(el.getAttribute('alt'))
      || clean(el.textContent).slice(0, 80)
      || (el.name ? 'field "' + el.name + '"' : '');
    return out || null;
  };

  const isPassword = el => el.tagName === 'INPUT' && TYPE(el) === 'password';
  const valueOf = el => {
    if (isPassword(el)) return el.value ? '***' : undefined;
    if (el.isContentEditable) return clean(el.textContent).slice(0, 80) || undefined;
    return el.value || undefined;
  };

  // ---- describe -------------------------------------------------------------
  const USE = { click: 'click', fill: 'type_text', toggle: 'click', select: 'click', navigate: 'go', file: 'attach' };

  const describe = el => {
    const kind = classify(el);
    if (!kind) return null;
    const file = kind === 'file' ? fileControl(el) : null;
    const target = file || el;
    const selector = toSelector(target);
    if (!selector) return null;                     // detached node
    const out = {
      context: context(el) || undefined,
      tag: el.tagName.toLowerCase(),
      role: ROLE(el) || undefined,
      use: USE[kind],
      selector
    };
    if (file) {
      out.accept = file.getAttribute('accept') || undefined;
      out.multiple = file.multiple || undefined;
      out.hidden = !visible(file) || undefined;
      if (file !== el) out.affordance = toSelector(el) || undefined;
    }
    if (kind === 'fill') {
      out.placeholder = el.getAttribute('placeholder') || undefined;
      out.value = valueOf(el);
      out.required = el.required || undefined;
    }
    if (kind === 'toggle') {
      out.checked = el.tagName === 'INPUT' ? !!el.checked : el.getAttribute('aria-checked') === 'true';
    }
    if (kind === 'navigate') out.href = hrefOf(el);
    return out;
  };

  // ---- buckets --------------------------------------------------------------
  const bucket = kind => {
    const seen = new Set();
    const out = [];
    for (const el of active) {
      if (classify(el) !== kind) continue;
      if (seen.has(el)) continue;
      seen.add(el);
      if (kind !== 'file' && !visible(el)) continue;           // would time out
      if (kind === 'click' && occluded(el)) continue;          // something is on top
      const d = describe(el);
      if (!d) continue;
      const i = out.findIndex(x => x.selector === d.selector);
      if (i === -1) out.push(d);
      else if (d.affordance && !out[i].affordance) out[i] = d; // prefer the labelled affordance
    }
    return out;
  };

  const result = {
    click: bucket('click'),
    fill: bucket('fill'),
    select: bucket('select'),
    toggle: bucket('toggle'),
    navigate: bucket('navigate'),
    file: bucket('file')
  };

  const key = type && result[type] ? type : 'all';
  return JSON.stringify(key === 'all' ? result : result[key], null, 2);
}

const selector = [
  'a[href]', 'button', 'input', 'select', 'textarea',
  'summary', 'details', 'option', 'label[for]', 'iframe', '[controls]',
  '[role="button"]', '[role="link"]', '[role="textbox"]', '[role="checkbox"]',
  '[role="radio"]', '[role="switch"]', '[role="tab"]', '[role="menuitem"]',
  '[role="option"]', '[role="combobox"]', '[role="slider"]', '[role="searchbox"]',
  '[tabindex]', '[contenteditable]', '[onclick]'
];

const enabled = el => {
  if (el.matches(':disabled')) return false;
  if (el.getAttribute('aria-disabled') === 'true') return false;
  if (el.closest('fieldset[disabled], [inert], [aria-disabled="true"]')) return false;
  return true;
};
