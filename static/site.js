const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));
$('#hamburger')?.addEventListener('click', () => document.body.classList.add('open'));
$('#shade')?.addEventListener('click', () => document.body.classList.remove('open'));
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.body.classList.remove('open');
});
$$('[data-login]').forEach(button => button.addEventListener('click', () => {
  $('#id_username').value = button.dataset.login;
  $('#id_password').focus();
}));
$('#reveal')?.addEventListener('click', () => {
  const pass = $('#id_password');
  pass.type = pass.type === 'password' ? 'text' : 'password';
  $('#reveal').setAttribute('aria-label', pass.type === 'text' ? 'Parolni yashirish' : 'Parolni ko‘rsatish');
});
$$('[data-submit]').forEach(field => field.addEventListener('change', () => field.form.requestSubmit()));
$$('[data-confirm]').forEach(button => button.addEventListener('click', e => {
  if (!window.confirm(button.dataset.confirm)) e.preventDefault();
}));
$('#all')?.addEventListener('click', () => {
  $$('.choices .present input').forEach(el => el.checked = true);
});
$('#preview')?.addEventListener('click', () => {
  const rows = $$('.roll-row');
  const missed = [];
  let present = 0;
  for (const row of rows) {
    const mark = row.querySelector(':checked');
    if (!mark) {
      row.querySelector('input').focus();
      window.alert('Barcha o‘quvchilarni belgilang.');
      return;
    }
    if (['present', 'late'].includes(mark.value)) present++;
    else missed.push(row.querySelector('b').textContent + ' · ' + mark.nextElementSibling.textContent);
  }
  if (!rows.length) return window.alert('O‘quvchi yo‘q.');
  $('#summary').textContent = 'Jami: ' + rows.length + '   ·   Keldi: ' + present + '   ·   Kelmadi: ' + missed.length + '\n\n' + missed.join('\n');
  $('#confirm').showModal();
});
$('#close')?.addEventListener('click', () => $('#confirm').close());
$$('[data-part]').forEach(input => input.addEventListener('input', () => {
  $('#id_amount').value = $$('[data-part]').reduce((n, x) => n + Number(x.value), 0);
}));
$('#parent-search')?.addEventListener('input', e => {
  $$('#id_guardians>div').forEach(el => el.hidden = !el.textContent.toLowerCase().includes(e.target.value.toLowerCase()));
});

if ($('#graph')) {
  const data = JSON.parse($('#series').textContent);
  const root = $('#graph');
  const ns = 'http://www.w3.org/2000/svg';

  function element(tag, attributes, parent, text) {
    const node = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (text) node.textContent = text;
    parent.append(node);
    return node;
  }

  function draw() {
    const w = root.clientWidth,
      h = root.clientHeight;
    root.replaceChildren();
    const svg = element('svg', {
      viewBox: '0 0 ' + w + ' ' + h
    }, root);
    const grad = element('linearGradient', {
      id: 'ocean',
      x1: 0,
      y1: 0,
      x2: 0,
      y2: 1
    }, element('defs', {}, svg));
    element('stop', {
      offset: '0%',
      'stop-color': '#587bfe',
      'stop-opacity': .28
    }, grad);
    element('stop', {
      offset: '100%',
      'stop-color': '#587bfe',
      'stop-opacity': 0
    }, grad);
    const y = v => h - 29 - (h - 44) * v / 100;
    const x = i => 40 + i * (w - 60) / (data.length - 1);
    const label = {
      fill: '#7c89a2',
      'font-size': w < 390 ? 10 : 12
    };
    for (let i = 0; i <= 100; i += 25) {
      element('line', {
        x1: 40,
        x2: w - 15,
        y1: y(i),
        y2: y(i),
        stroke: '#dfe5f2',
        'stroke-dasharray': '4 4'
      }, svg);
      element('text', {
        ...label,
        x: 0,
        y: y(i) + 4
      }, svg, i + '%');
    }
    let path = '',
      start;
    data.forEach((d, i) => {
      if (w > data.length * 42 || i % 2 === 0) element('text', {
        ...label,
        x: x(i),
        y: h - 4,
        'text-anchor': 'middle'
      }, svg, d.label);
      if (d.percent === null) return;
      const mid = (x(i) + x(i - 1)) / 2;
      if (!path) {
        path = 'M' + x(i) + ' ' + y(d.percent);
        start = i;
      } else path += ' C' + mid + ' ' + y(data[i - 1].percent) + ' ' + mid + ' ' + y(d.percent) + ' ' + x(i) + ' ' + y(d.percent);
      if (data[i + 1]?.percent == null) {
        element('path', {
          d: path + ' L' + x(i) + ' ' + y(0) + ' H' + x(start) + ' Z',
          fill: 'url(#ocean)'
        }, svg);
        element('path', {
          d: path,
          fill: 'none',
          stroke: '#415be8',
          'stroke-width': 3
        }, svg);
        path = '';
      }
    });
    data.forEach((d, i) => {
      if (d.percent === null) return;
      const dot = element('circle', {
        cx: x(i),
        cy: y(d.percent),
        r: 4,
        fill: 'white',
        stroke: '#415be8',
        'stroke-width': 2.5
      }, svg);
      element('title', {}, dot, d.label + ' · ' + d.percent + '%');
    });
    if (data.every(d => d.percent === null)) element('text', {
      ...label,
      x: w / 2,
      y: h / 2,
      'text-anchor': 'middle'
    }, svg, 'Ma’lumot yo‘q');
  }
  new ResizeObserver(draw).observe(root);
}
