/**
 * Bieu do Chart.js cho Tab 2 (MEMS thuc dia WTG3 Replay).
 * Ve norm_p99 thang log kem nen nhat phan tach holdout / shock / parked & vach nguong 1.0.
 */
const FONT_MONO = "'JetBrains Mono', monospace";

export class Wtg3Chart {
  constructor() {
    this.splits = [];
    this.chart = this._createChart();
  }

  _createChart() {
    const ctx = document.getElementById('chart-wtg3').getContext('2d');
    const self = this;

    const splitBgPlugin = {
      id: 'wtg3_split_bg',
      beforeDraw(chart) {
        const { ctx: c, chartArea, scales } = chart;
        if (!chartArea || !scales.x || self.splits.length === 0) return;
        const n = self.splits.length;
        c.save();
        for (let i = 0; i < n; i++) {
          const sp = self.splits[i];
          if (sp === 'test_normal_holdout') continue;
          const x0 = scales.x.getPixelForValue(Math.max(0, i - 0.5));
          const x1 = scales.x.getPixelForValue(Math.min(n - 1, i + 0.5));
          c.fillStyle = sp === 'field_install_shock'
            ? 'rgba(254, 226, 226, 0.55)'
            : 'rgba(226, 232, 240, 0.65)';
          c.fillRect(x0, chartArea.top, Math.max(1, x1 - x0), chartArea.bottom - chartArea.top);
        }
        c.restore();
      },
    };

    const thresholdPlugin = {
      id: 'wtg3_tau',
      afterDraw(chart) {
        const { ctx: c, chartArea, scales } = chart;
        if (!chartArea || !scales.y) return;
        const y = scales.y.getPixelForValue(1.0);
        if (y < chartArea.top || y > chartArea.bottom) return;
        c.save();
        c.strokeStyle = '#B91C1C';
        c.lineWidth = 1.4;
        c.setLineDash([5, 4]);
        c.beginPath();
        c.moveTo(chartArea.left, y);
        c.lineTo(chartArea.right, y);
        c.stroke();
        c.setLineDash([]);
        c.fillStyle = '#B91C1C';
        c.font = `600 10.5px ${FONT_MONO}`;
        c.textAlign = 'right';
        c.fillText('Ngưỡng p99 (1.0)', chartArea.right - 4, y - 5);
        c.restore();
      },
    };

    return new Chart(ctx, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'norm_p99',
            data: [],
            borderColor: '#001B44',
            borderWidth: 1.5,
            pointRadius: 0,
            tension: 0,
          },
        ],
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { maxTicksLimit: 10, font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
          y: {
            type: 'logarithmic',
            min: 0.1,
            grid: { color: 'rgba(15, 23, 42, 0.06)' },
            ticks: { font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
        },
      },
      plugins: [splitBgPlugin, thresholdPlugin],
    });
  }

  pushWindow(pkt) {
    const tShort = String(pkt.t_start).slice(11, 19) || pkt.t_start;
    this.splits.push(pkt.split);
    this.chart.data.labels.push(tShort);
    this.chart.data.datasets[0].data.push(Math.max(0.1, pkt.norm_p99));
    this.chart.update('none');
  }

  reset() {
    this.splits = [];
    this.chart.data.labels = [];
    this.chart.data.datasets[0].data = [];
    this.chart.update('none');
  }
}
