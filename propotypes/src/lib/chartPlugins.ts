import type { Plugin } from 'chart.js';

export interface ThresholdPluginOptions {
  yValue?: number;
  label?: string;
}

export interface VLinePluginOptions {
  xIndex?: number;
  color?: string;
  label?: string;
}

export interface Wtg3ZonePluginOptions {
  splits?: string[];
}

export const thresholdPlugin: Plugin<'line'> = {
  id: 'thresholdLine',
  afterDraw(chart, _args, rawOpts) {
    const opts = rawOpts as ThresholdPluginOptions | undefined;
    if (!opts || typeof opts.yValue !== 'number') return;
    const yScale = chart.scales.y;
    if (!yScale || !chart.chartArea) return;
    const y = yScale.getPixelForValue(opts.yValue);
    if (y < chart.chartArea.top || y > chart.chartArea.bottom) return;
    const ctx = chart.ctx;
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = '#B91C1C';
    ctx.lineWidth = 1.5;
    ctx.moveTo(chart.chartArea.left, y);
    ctx.lineTo(chart.chartArea.right, y);
    ctx.stroke();
    if (opts.label) {
      ctx.fillStyle = '#B91C1C';
      ctx.font = '600 11px "IBM Plex Sans", sans-serif';
      ctx.textAlign = 'right';
      ctx.fillText(opts.label, chart.chartArea.right - 4, y - 5);
    }
    ctx.restore();
  },
};

export const vLinePlugin: Plugin<'line'> = {
  id: 'vLinePlugin',
  afterDraw(chart, _args, rawOpts) {
    const opts = rawOpts as VLinePluginOptions | undefined;
    if (!opts || opts.xIndex == null || opts.xIndex < 0) return;
    const xScale = chart.scales.x;
    if (!xScale || !chart.chartArea) return;
    const x = xScale.getPixelForValue(opts.xIndex);
    if (x < chart.chartArea.left || x > chart.chartArea.right) return;
    const ctx = chart.ctx;
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = opts.color || '#B91C1C';
    ctx.lineWidth = 1.2;
    ctx.moveTo(x, chart.chartArea.top);
    ctx.lineTo(x, chart.chartArea.bottom);
    ctx.stroke();
    if (opts.label) {
      ctx.fillStyle = opts.color || '#B91C1C';
      ctx.font = '600 11px "JetBrains Mono", monospace';
      ctx.textAlign = 'left';
      ctx.fillText(opts.label, x + 4, chart.chartArea.top + 12);
    }
    ctx.restore();
  },
};

export const wtg3ZonePlugin: Plugin<'line'> = {
  id: 'wtg3ZonePlugin',
  beforeDraw(chart, _args, rawOpts) {
    const opts = rawOpts as Wtg3ZonePluginOptions | undefined;
    if (!opts || !opts.splits || opts.splits.length === 0) return;
    const {
      ctx,
      chartArea,
      scales: { x },
    } = chart;
    if (!x || !chartArea) return;
    ctx.save();
    for (let i = 0; i < opts.splits.length; i += 1) {
      const sp = opts.splits[i];
      if (sp === 'test_normal_holdout') continue;
      const x0 = x.getPixelForValue(Math.max(0, i - 0.5));
      const x1 = x.getPixelForValue(i + 0.5);
      ctx.fillStyle =
        sp === 'field_install_shock'
          ? 'rgba(254, 226, 226, 0.45)'
          : 'rgba(241, 245, 249, 0.8)';
      ctx.fillRect(
        x0,
        chartArea.top,
        Math.max(1, x1 - x0),
        chartArea.bottom - chartArea.top,
      );
    }
    ctx.restore();
  },
};

export const COMMON_GRID = { color: 'rgba(15, 23, 42, 0.06)' };
export const COMMON_TICK = {
  color: '#64748B',
  font: { family: '"JetBrains Mono", monospace', size: 11 },
};
