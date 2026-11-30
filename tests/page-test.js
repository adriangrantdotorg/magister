// Presses every control on the lessons page. Run with an off-screen WebKit page tester:
//   webprobe <lessons.html> tests/page-test.js      (prints JSON; "ok": true means every check passed)
const out = {};
const box = document.querySelector('[data-math]');
const per = box.querySelector('[data-in=per]'), each = box.querySelector('[data-in=each]');
const total = () => box.querySelector('[data-k=total]').textContent;
const head = () => document.querySelector('[data-out]').textContent;
const hit = el => { const r = el.getBoundingClientRect(); el.scrollIntoView({block: 'center'}); const q = el.getBoundingClientRect();
  const top = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); return top === el || el.contains(top); };
const type = (el, v) => { el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); };
out.start = [total(), head()];
type(per, '2000'); type(each, '60');
out.typed = [total(), head(), box.querySelector('[data-k=kept]').textContent];
type(per, ''); out.empty = total();
const reset = box.querySelector('[data-reset]');
out.resetOnTop = hit(reset); reset.click();
out.reset = [total(), head(), per.value, each.value];
const copy = document.querySelector('[data-copy]');
out.copyOnTop = hit(copy); copy.click(); await sleep(100);
out.copy = [copy.dataset.copy, copy.textContent];
const d = document.querySelector('details'); d.querySelector('summary').click(); await sleep(50);
out.proofOpens = [d.open, d.querySelectorAll('li').length];
out.errors = window.__errors;
out.ok = JSON.stringify([out.start, out.typed, out.empty, out.resetOnTop, out.reset, out.copyOnTop, out.copy, out.proofOpens, out.errors]) ===
  JSON.stringify([['$8,100', '$8K'], ['$18,000', '$18K', '300'], '$0', true, ['$8,100', '$8K', '1200', '45'], true,
                  ['send lesson 1 to Live it Up', 'Copied'], [true, 8], []]);
return out;
