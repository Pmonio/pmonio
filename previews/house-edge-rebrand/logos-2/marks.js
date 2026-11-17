// Round 2 logo concepts. Stadium green and white only.
const V = {
  pitch: { tile: '#1E7B3F', stripe: '#248A48', fg: '#FFFFFF', soft: 'rgba(255,255,255,.45)', hole: '#1E7B3F' }, // green tile, white art
  white: { tile: '#FFFFFF', stripe: '#EEF5EF', fg: '#1E7B3F', soft: 'rgba(30,123,63,.42)', hole: '#FFFFFF', stroke: '#D3DED6' }, // white tile, green art
  deep:  { tile: '#0E4724', stripe: '#125430', fg: '#FFFFFF', soft: 'rgba(255,255,255,.4)', hole: '#0E4724' }    // floodlit night version
};
let uid = 0;
const stripes = (c, n = 8) => Array.from({ length: n }, (_, i) => i % 2 ? `<rect x="${i * 48 / n}" width="${48 / n}" height="48" fill="${c.stripe}"/>` : '').join('');

const marks = {
  // 1 · Corner Flag: the corner of the pitch is literally its edge.
  D: (c, small) => {
    const w = small ? 3.4 : 2.6;
    return `${small ? '' : stripes(c)}
      <path d="M13 39H41" stroke="${c.fg}" stroke-width="${w}" stroke-linecap="round"/>
      <path d="M${small ? 23 : 22} 39A${small ? 10 : 9} ${small ? 10 : 9} 0 0 0 13 ${small ? 29 : 30}" stroke="${c.fg}" stroke-width="${w}" fill="none" stroke-linecap="round"/>
      <path d="M13 39V7.5" stroke="${c.fg}" stroke-width="${w}" stroke-linecap="round"/>
      <path d="M13 8C18 5.6 22.5 11 29.5 8.6V18.4C22.5 20.8 18 15.4 13 17.8Z" fill="${c.fg}"/>
      <circle cx="13" cy="39" r="${small ? 3.2 : 2.6}" fill="${c.fg}"/>`;
  },
  // 2 · Mown Monogram: the pitch is mown so the stripes flip direction and spell H.
  E: (c, small) => {
    if (small) return `<path d="M15 11V37M33 11V37M15 24H33" stroke="${c.fg}" stroke-width="7" stroke-linecap="square"/><rect x="4.5" y="4.5" width="39" height="39" rx="8" fill="none" stroke="${c.fg}" stroke-width="2"/>`;
    const id = 'h' + (++uid);
    const inv = Array.from({ length: 8 }, (_, i) => i % 2 ? '' : `<rect x="${i * 6}" width="6" height="48" fill="${c.fg}" opacity=".9"/>`).join('');
    return `<defs><clipPath id="${id}"><path d="M12 10H20V20.5H28V10H36V38H28V27.5H20V38H12Z"/></clipPath></defs>
      ${stripes(c)}
      <g clip-path="url(#${id})"><rect width="48" height="48" fill="${c.fg}" opacity=".18"/>${inv}</g>
      <rect x="4.5" y="4.5" width="39" height="39" rx="8" fill="none" stroke="${c.fg}" stroke-width="1.6" opacity=".9"/>`;
  },
  // 3 · Goal House: the goal frame is the house, the net hangs inside, and the ball is in.
  F: (c, small) => {
    const id = 'n' + (++uid);
    const net = small ? '' : `<defs><clipPath id="${id}"><path d="M12.5 38V20.5L24 10.5 35.5 20.5V38Z"/></clipPath></defs>
      <g clip-path="url(#${id})" stroke="${c.soft}" stroke-width="1">${Array.from({ length: 9 }, (_, i) => `<path d="M${i * 6} 48L${i * 6 + 30} 0M${i * 6 - 12} 0L${i * 6 + 18} 48"/>`).join('')}</g>`;
    return `${net}<path d="M12 39V20L24 9.5 36 20V39" stroke="${c.fg}" stroke-width="${small ? 4 : 3.2}" stroke-linejoin="round" stroke-linecap="round" fill="none"/>
      <path d="M8 39.5H40" stroke="${c.fg}" stroke-width="${small ? 3 : 1.8}" stroke-linecap="round" opacity="${small ? 1 : .8}"/>
      <circle cx="28.5" cy="33" r="${small ? 4.6 : 4.2}" fill="${c.fg}"/>
      ${small ? '' : `<path d="M28.5 30.7l2.1 1.5-.8 2.5h-2.6l-.8-2.5z" fill="${c.hole}"/>`}`;
  },
  // 4 · Floodlight House: the lamp bank on top of the pylon is shaped like a house. Lights on means matchday.
  G: (c, small) => {
    const lights = small
      ? [[18.5, 23], [29.5, 23], [24, 16.5]]
      : [[18, 20], [24, 20], [30, 20], [18, 26], [24, 26], [30, 26], [24, 13.8]];
    return `${small ? '' : `<path d="M14 31L5 48H43L34 31Z" fill="${c.fg}" opacity=".12"/>`}
      <path d="M24 31V43" stroke="${c.fg}" stroke-width="${small ? 4 : 3}" stroke-linecap="round"/>
      ${small ? '' : `<path d="M19 43H29" stroke="${c.fg}" stroke-width="2.2" stroke-linecap="round"/>`}
      <path d="M12 31V17L24 7 36 17V31Z" fill="${c.fg}"/>
      ${lights.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="${small ? 3.4 : 2.3}" fill="${c.hole}"/>`).join('')}`;
  }
};

function svg(id, v = 'pitch', size = 48, small) {
  const c = V[v]; small = small ?? size <= 24;
  return `<svg viewBox="0 0 48 48" width="${size}" height="${size}" role="img" aria-label="The House Edge mark"><defs><clipPath id="t${++uid}"><rect width="48" height="48" rx="12"/></clipPath></defs><g clip-path="url(#t${uid})"><rect width="48" height="48" fill="${c.tile}"/>${marks[id](c, small)}</g>${c.stroke ? `<rect x=".5" y=".5" width="47" height="47" rx="11.5" fill="none" stroke="${c.stroke}"/>` : ''}</svg>`;
}

const WM = {
  D: 'The House <b>Edge</b>',
  E: '<small>The</small>House Edge',
  F: 'House <b>Edge</b>',
  G: 'The House Edge<small>Lights on, every matchday</small>'
};
const wm = id => `<span class="wm wm${id}">${WM[id]}</span>`;

const C = [
  { id: 'D', key: 'corner', num: 'Concept 1', name: 'Corner Flag', rec: true,
    idea: 'The corner of the pitch is where the touchline and the goal line meet: the very edge of the field. The flag flies there, so the mark is the edge, drawn in chalk lines and a white flag.',
    social: 'Every match. <span>A calculated view.</span>',
    why: [['The name, made literal', 'The edge of the pitch is its corner. People get it once, and then can\'t unsee it.'], ['Pure stadium', 'Chalk lines, mown stripes and a flag. No charts, no betting clichés.'], ['Room to move', 'The flag can wave on load, and the corner arc can act as a loading spinner.']] },
  { id: 'E', key: 'mown', num: 'Concept 2', name: 'Mown Monogram',
    idea: 'Groundsmen mow patterns into the grass. Here the stripes flip direction inside a letter H, the way a mower does, so the H for House appears on the pitch rather than being printed on it.',
    social: 'Cut from <span>the pitch.</span>',
    why: [['Feels made, not designed', 'It reads like a real pitch from above.'], ['Crisp small version', 'At tab size it becomes a bold white H in a touchline frame.'], ['Subtle in places', 'The mown effect needs at least 32px to show, so smaller sizes use the solid H.']] },
  { id: 'F', key: 'goal', num: 'Concept 3', name: 'Goal House',
    idea: 'The goal frame becomes the house: two posts and a pitched crossbar. The net hangs inside it, and the ball is already in the back of it.',
    social: 'Back of <span>the net.</span>',
    why: [['Instant football read', 'A goal, a net and a ball, recognisable in a second.'], ['House plus goal', 'It says the name and the sport together.'], ['Busier', 'The net is detailed, so the favicon drops it and keeps the frame and ball.']] },
  { id: 'G', key: 'floodlight', num: 'Concept 4', name: 'Floodlight House',
    idea: 'A stadium floodlight whose lamp bank is shaped like a house, on a pylon, throwing light on the pitch below. When the lights are on, it is matchday.',
    social: 'Lights on. <span>Every matchday.</span>',
    why: [['Night-match atmosphere', 'Floodlights are the most iconic part of a stadium skyline.'], ['Works as a sign', 'The silhouette reads from far away, like real stadium signage.'], ['Fun to animate', 'The lamps can switch on one by one as the page loads.']] }
];

const host = document.getElementById('concepts'), tpl = document.getElementById('concept');
for (const k of C) {
  const n = tpl.content.cloneNode(true), sec = n.querySelector('section'); sec.id = k.key;
  const f = s => n.querySelector(`[data-f="${s}"]`);
  f('num').textContent = k.num;
  f('name').innerHTML = k.name + (k.rec ? '<span class="rec">RECOMMENDED</span>' : '');
  f('idea').textContent = k.idea;
  n.querySelector('.big').outerHTML = svg(k.id, 'white', 170, false).replace('<svg', '<svg class="big"');
  f('lockdark').innerHTML = wm(k.id);
  f('hlt').innerHTML = `<span class="lockup">${svg(k.id, 'pitch', 48)}${wm(k.id)}</span>`;
  f('hdk').innerHTML = `<span class="lockup">${svg(k.id, 'white', 48)}${wm(k.id)}</span>`;
  f('slt').innerHTML = `<span class="stack">${svg(k.id, 'deep', 56)}${wm(k.id)}</span>`;
  f('sdk').innerHTML = `<span class="stack">${svg(k.id, 'deep', 56)}${wm(k.id)}</span>`;
  f('sizes').innerHTML = [16, 24, 32, 48, 64].map(s => `<figure>${svg(k.id, 'pitch', s)}<figcaption>${s}px</figcaption></figure>`).join('') + `<figure>${svg(k.id, 'white', 32)}<figcaption>white</figcaption></figure>`;
  f('tab').innerHTML = svg(k.id, 'pitch', 16) + 'Edge of the Day | The House Edge';
  f('hdr').innerHTML = svg(k.id, 'pitch', 36, false) + wm(k.id);
  f('phone').innerHTML = ['', '', '', ''].map(() => '<div><i></i>App</div>').join('') + `<div class="app">${svg(k.id, 'pitch', 52, false)}House Edge</div>` + ['', '', ''].map(() => '<div><i></i>App</div>').join('');
  f('social').innerHTML = `<div class="ghost">${svg(k.id, 'white', 300, false)}</div><span class="lockup on-dark">${svg(k.id, 'white', 44, false)}${wm(k.id)}</span><div class="t">${k.social}</div><div class="bot"><span>Bayern v Köln · 73%</span><span>thehouseedge.app</span></div>`;
  f('why').innerHTML = k.why.map(([a, b]) => `<div><b>${a}</b>${b}</div>`).join('');
  host.append(n);
}
document.querySelectorAll('svg[data-mark]').forEach(s => s.outerHTML = svg(s.dataset.mark, s.dataset.v, 24));
document.getElementById('row').innerHTML = C.map(k => `<div><span class="lockup">${svg(k.id, 'pitch', 44, false)}${wm(k.id)}</span><div class="minis">${svg(k.id, 'pitch', 16)}${svg(k.id, 'pitch', 32)}${svg(k.id, 'white', 32)}${svg(k.id, 'deep', 32)}</div><a href="#${k.key}">${k.num} · ${k.name}</a></div>`).join('');
