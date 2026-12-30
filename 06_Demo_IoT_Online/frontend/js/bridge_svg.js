/**
 * Render & cap nhat So do cau day vang 540 m (SVG 2D, ty le 120:300:120)
 * + 10 cam bien chuan (khop sensor_layout.json GD2)
 * + Lop xe tai & gio dong bo truc tiep voi `excitation` tu `seed` goc FEM GD2.
 */
const SVG_NS = 'http://www.w3.org/2000/svg';

// Toa do trong viewBox 760 x 210
const X_A1 = 55;     // 0 m
const X_A2 = 705;    // 540 m (scale = 650 / 540 = 1.2037 px/m)
const SPAN_PX = X_A2 - X_A1;
const X_T1 = X_A1 + (120 / 540) * SPAN_PX;
const X_T2 = X_A1 + (420 / 540) * SPAN_PX;
const X_MID = (X_T1 + X_T2) / 2;
const X_1Q = X_T1 + (X_T2 - X_T1) * 0.25;
const X_3Q = X_T1 + (X_T2 - X_T1) * 0.75;

const Y_DECK = 148;
const Y_TOWER_TOP = 30;
const Y_FOUND = 178;

function xFromMeters(x_m) {
  return X_A1 + (x_m / 540) * SPAN_PX;
}

function el(tag, attrs = {}, parent = null) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    node.setAttribute(k, String(v));
  }
  if (parent) parent.appendChild(node);
  return node;
}

export class BridgeSvg {
  constructor(container) {
    this.container = container;
    this.svg = null;
    this.cable4030 = null;
    this.cable4030Mid = null;
    this.sensorDots = {};
    this.vehicleLayer = null;
    this.windArrows = [];
    this.build();
  }

  build() {
    this.container.innerHTML = '';
    const svg = el('svg', { viewBox: '0 0 760 212', preserveAspectRatio: 'xMidYMid meet' }, this.container);
    this.svg = svg;

    // Wind arrows layer (behind towers/cables, very subtle)
    const windLayer = el('g', { id: 'wind-layer' }, svg);
    const arrowYs = [42, 74, 108];
    this.windArrows = arrowYs.map((y, i) => {
      const g = el('g', { opacity: '0.25' }, windLayer);
      const x0 = i === 0 ? 18 : i === 1 ? 660 : 325;
      const line = el('line', {
        x1: x0, y1: y, x2: x0 + 38, y2: y,
        stroke: '#64748B', 'stroke-width': '1.2', 'stroke-linecap': 'round',
      }, g);
      const head = el('polyline', {
        points: `${x0 + 33},${y - 3} ${x0 + 38},${y} ${x0 + 33},${y + 3}`,
        fill: 'none', stroke: '#64748B', 'stroke-width': '1.2', 'stroke-linejoin': 'round',
      }, g);
      return { g, line, head, x0, y };
    });

    // Semi-fan stay cables (background)
    const cabGroup = el('g', { stroke: '#94A3B8', 'stroke-width': '0.9' }, svg);
    for (let i = 0; i < 10; i++) {
      const ty = Y_TOWER_TOP + 8 + i * 3.8;
      const sideOff = 18 + i * 11.2;
      const mainOff = 22 + i * 12.6;
      // T1 side & main
      el('line', { x1: X_T1 - 3, y1: ty, x2: X_T1 - sideOff, y2: Y_DECK }, cabGroup);
      if (i !== 9) {
        el('line', { x1: X_T1 + 3, y1: ty, x2: X_T1 + mainOff, y2: Y_DECK }, cabGroup);
      }
      // T2 side & main
      el('line', { x1: X_T2 + 3, y1: ty, x2: X_T2 + sideOff, y2: Y_DECK }, cabGroup);
      if (i !== 9) {
        el('line', { x1: X_T2 - 3, y1: ty, x2: X_T2 - mainOff, y2: Y_DECK }, cabGroup);
      }
    }

    // Highlighted reference cable 4020 (T1 main span longest)
    const c4020_x1 = X_T1 + 3, c4020_y1 = Y_TOWER_TOP + 8;
    const c4020_x2 = X_T1 + (22 + 9 * 12.6), c4020_y2 = Y_DECK;
    el('line', {
      x1: c4020_x1, y1: c4020_y1, x2: c4020_x2, y2: c4020_y2,
      stroke: '#334155', 'stroke-width': '1.9',
    }, svg);

    // Highlighted monitored cable 4030 (T2 main span longest)
    const c4030_x1 = X_T2 - 3, c4030_y1 = Y_TOWER_TOP + 8;
    const c4030_x2 = X_T2 - (22 + 9 * 12.6), c4030_y2 = Y_DECK;
    this.cable4030 = el('line', {
      x1: c4030_x1, y1: c4030_y1, x2: c4030_x2, y2: c4030_y2,
      stroke: '#001B44', 'stroke-width': '2.2',
    }, svg);

    // Cable labels
    const t4020 = el('text', {
      x: (c4020_x1 + c4020_x2) / 2 - 4, y: (c4020_y1 + c4020_y2) / 2 - 6,
      'font-size': '10', 'font-weight': '600', fill: '#334155', 'text-anchor': 'end',
      'font-family': 'JetBrains Mono, monospace',
    }, svg);
    t4020.textContent = '4020 (chuẩn)';

    const t4030 = el('text', {
      x: (c4030_x1 + c4030_x2) / 2 + 4, y: (c4030_y1 + c4030_y2) / 2 - 6,
      'font-size': '10', 'font-weight': '600', fill: '#001B44', 'text-anchor': 'start',
      'font-family': 'JetBrains Mono, monospace',
    }, svg);
    t4030.textContent = '4030';
    this.cable4030Label = t4030;

    // Ground line & foundations
    el('line', { x1: 28, y1: Y_FOUND, x2: 732, y2: Y_FOUND, stroke: '#CBD5E1', 'stroke-width': '1' }, svg);
    for (const [xa, w] of [[X_A1, 14], [X_T1, 24], [X_T2, 24], [X_A2, 14]]) {
      el('rect', { x: xa - w / 2, y: Y_DECK + 5, width: w, height: Y_FOUND - (Y_DECK + 5), fill: '#E2E8F0', stroke: '#94A3B8', 'stroke-width': '1' }, svg);
    }

    // Two towers (T1, T2)
    for (const [xt, name] of [[X_T1, 'T1'], [X_T2, 'T2']]) {
      el('rect', {
        x: xt - 5.5, y: Y_TOWER_TOP, width: 11, height: Y_DECK - Y_TOWER_TOP,
        fill: '#F1F5F9', stroke: '#001B44', 'stroke-width': '1.4',
      }, svg);
      const lbl = el('text', {
        x: xt, y: Y_TOWER_TOP - 8, 'font-size': '11', 'font-weight': '700',
        fill: '#001B44', 'text-anchor': 'middle', 'font-family': 'Inter, sans-serif',
      }, svg);
      lbl.textContent = name;
    }

    // Deck
    el('rect', {
      x: X_A1 - 8, y: Y_DECK, width: SPAN_PX + 16, height: 6,
      fill: '#001B44', rx: '1',
    }, svg);

    // Dynamic vehicle layer (sits directly on deck top)
    this.vehicleLayer = el('g', { id: 'vehicle-layer' }, svg);

    // Span dimension ticks
    const dimY = Y_FOUND + 16;
    el('line', { x1: X_A1, y1: dimY, x2: X_A2, y2: dimY, stroke: '#CBD5E1', 'stroke-width': '1' }, svg);
    for (const [x1, x2, txt] of [
      [X_A1, X_T1, '120 m'],
      [X_T1, X_T2, '300 m'],
      [X_T2, X_A2, '120 m'],
    ]) {
      const t = el('text', {
        x: (x1 + x2) / 2, y: dimY + 11, 'font-size': '10', fill: '#64748B',
        'text-anchor': 'middle', 'font-family': 'JetBrains Mono, monospace',
      }, svg);
      t.textContent = txt;
    }

    // 10 real sensors matching sensor_layout.json
    const sensors = [
      { id: 'ax_T1_top',   x: X_T1, y: Y_TOWER_TOP + 2, lx: X_T1 - 10, ly: Y_TOWER_TOP + 5, anchor: 'end' },
      { id: 'ax_T2_top',   x: X_T2, y: Y_TOWER_TOP + 2, lx: X_T2 + 10, ly: Y_TOWER_TOP + 5, anchor: 'start' },
      { id: 'ay_main_1q',  x: X_1Q, y: Y_DECK + 3, lx: X_1Q, ly: Y_DECK + 21, anchor: 'middle' },
      { id: 'ay_main_mid', x: X_MID, y: Y_DECK + 3, lx: X_MID, ly: Y_DECK + 21, anchor: 'middle' },
      { id: 'ay_main_3q',  x: X_3Q, y: Y_DECK + 3, lx: X_3Q, ly: Y_DECK + 21, anchor: 'middle' },
      { id: 'ax_T1_bear',  x: X_T1, y: Y_DECK + 6, lx: X_T1 - 15, ly: Y_DECK + 19, anchor: 'end' },
      { id: 'ax_T2_bear',  x: X_T2, y: Y_DECK + 6, lx: X_T2 + 15, ly: Y_DECK + 19, anchor: 'start' },
      { id: 'ax_A2_bear',  x: X_A2, y: Y_DECK + 6, lx: X_A2 - 4, ly: Y_DECK + 21, anchor: 'end' },
      { id: 'at_cab_4020', x: (c4020_x1 + c4020_x2) / 2, y: (c4020_y1 + c4020_y2) / 2, lx: null },
      { id: 'at_cab_4030', x: (c4030_x1 + c4030_x2) / 2, y: (c4030_y1 + c4030_y2) / 2, lx: null },
    ];

    for (const s of sensors) {
      const dot = el('circle', {
        cx: s.x, cy: s.y, r: '4', fill: '#FFFFFF', stroke: '#001B44', 'stroke-width': '1.6',
      }, svg);
      this.sensorDots[s.id] = dot;
      if (s.lx !== null) {
        const lbl = el('text', {
          x: s.lx, y: s.ly, 'font-size': '9.2', fill: '#475569',
          'text-anchor': s.anchor, 'font-family': 'JetBrains Mono, monospace',
        }, svg);
        lbl.textContent = s.id;
      }
    }
  }

  updateExcitation(exc) {
    if (!exc || !this.vehicleLayer) return;

    // 1) Draw exact vehicles from FEM seed
    this.vehicleLayer.innerHTML = '';
    const vehicles = exc.vehicles || [];
    for (const v of vehicles) {
      const cx = xFromMeters(v.x_m);
      const w = v.n_axles === 3 ? 22 : 16;
      const h = 8.5;
      const x0 = cx - w / 2;
      const y0 = Y_DECK - h - 1.5;

      // Truck body
      el('rect', {
        x: x0, y: y0, width: w, height: h, rx: '1.5',
        fill: '#334155', stroke: '#0F172A', 'stroke-width': '0.8',
      }, this.vehicleLayer);

      // Tiny direction cab highlight
      const cabX = v.dir > 0 ? x0 + w - 5 : x0 + 0.5;
      el('rect', {
        x: cabX, y: y0 + 1.5, width: 4.5, height: h - 3, rx: '0.8', fill: '#94A3B8',
      }, this.vehicleLayer);

      // Weight tag
      const tag = el('text', {
        x: cx, y: y0 - 3, 'font-size': '8.2', fill: '#0F172A',
        'text-anchor': 'middle', 'font-family': 'JetBrains Mono, monospace',
      }, this.vehicleLayer);
      tag.textContent = `${Math.round(v.weight_kN)}`;
    }

    // 2) Modulate wind arrow length & opacity from real wind force
    const wMag = Math.max(Math.abs(exc.wind_deck || 0), Math.abs(exc.wind_t1 || 0));
    const dir = (exc.wind_deck || 0) >= 0 ? 1 : -1;
    const len = 22 + Math.min(36, wMag * 12);
    const op = Math.min(0.8, 0.2 + wMag * 0.22);

    this.windArrows.forEach((a) => {
      a.g.setAttribute('opacity', op.toFixed(2));
      const xEnd = dir > 0 ? a.x0 + len : a.x0 - len;
      const xBase = dir > 0 ? a.x0 : a.x0;
      a.line.setAttribute('x1', String(xBase));
      a.line.setAttribute('x2', String(xEnd));
      const tip = dir > 0 ? -5 : 5;
      a.head.setAttribute('points', `${xEnd + tip},${a.y - 3} ${xEnd},${a.y} ${xEnd + tip},${a.y + 3}`);
    });
  }

  setAlarmState(status, damageType = 'none', isCutNow = false) {
    const isRed = status === 'RED';
    const isYellow = status === 'YELLOW';

    if (this.cable4030) {
      if (isRed || isCutNow) {
        this.cable4030.setAttribute('stroke', '#B91C1C');
        this.cable4030.setAttribute('stroke-width', '2.6');
        if (damageType === 'cut' || isCutNow) {
          this.cable4030.setAttribute('stroke-dasharray', '5,4');
        } else {
          this.cable4030.removeAttribute('stroke-dasharray');
        }
        this.cable4030Label?.setAttribute('fill', '#B91C1C');
      } else if (isYellow) {
        this.cable4030.setAttribute('stroke', '#B45309');
        this.cable4030.setAttribute('stroke-width', '2.4');
        this.cable4030.removeAttribute('stroke-dasharray');
        this.cable4030Label?.setAttribute('fill', '#B45309');
      } else {
        this.cable4030.setAttribute('stroke', '#001B44');
        this.cable4030.setAttribute('stroke-width', '2.2');
        this.cable4030.removeAttribute('stroke-dasharray');
        this.cable4030Label?.setAttribute('fill', '#001B44');
      }
    }

    const cabDot = this.sensorDots['at_cab_4030'];
    if (cabDot) {
      if (isRed || isCutNow) {
        cabDot.setAttribute('fill', '#B91C1C');
        cabDot.setAttribute('stroke', '#B91C1C');
      } else if (isYellow) {
        cabDot.setAttribute('fill', '#B45309');
        cabDot.setAttribute('stroke', '#B45309');
      } else {
        cabDot.setAttribute('fill', '#FFFFFF');
        cabDot.setAttribute('stroke', '#001B44');
      }
    }
  }

  reset() {
    if (this.vehicleLayer) this.vehicleLayer.innerHTML = '';
    this.setAlarmState('GREEN', 'none', false);
  }
}
