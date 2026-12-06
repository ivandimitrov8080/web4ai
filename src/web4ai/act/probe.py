_FILEC = """
e => {
  const T = n => (n.getAttribute('type') || '').toLowerCase();
  const isFileInput = n => !!n && n.tagName === 'INPUT' && T(n) === 'file';
  const forId = e.getAttribute('for');
  const byFor = forId ? document.getElementById(forId) : null;
  const file = isFileInput(e) ? e
    : isFileInput(byFor) ? byFor
    : e.querySelector('input[type=file]')
    || (e.nextElementSibling && e.nextElementSibling.matches('input[type=file]') ? e.nextElementSibling : null)
    || (e.closest('label') && e.closest('label').querySelector('input[type=file]')) || null;
  return {
    tag: e.tagName.toLowerCase(),
    role: e.getAttribute('role'),
    file: !!file,
    editable: e.matches('input, textarea, select') || e.isContentEditable,
  };
}
"""

async def probe(el):
    return await el.evaluate(_FILEC)
