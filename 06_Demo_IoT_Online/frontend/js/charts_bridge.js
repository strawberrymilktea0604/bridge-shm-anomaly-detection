/**
 * 3 bieu do Chart.js cho Tab 1 (Cau day vang 540 m):
 * 1) Song gia toc cuon 15 s (10 Hz)
 * 2) Pho FFT (0.10 - 2.50 Hz) + vach dung F_base = 0.8955 Hz
 * 3) Anomaly Score (norm_score vs nguong p99 = 1.00) + tuy chon bat PCA Phi (thang log)
 */
const FONT_MONO = "'JetBrains Mono', monospace";
const GRID_COLOR = 'rgba(15, 23, 42, 0.06)';

function makeThresholdLinePlugin(value, labelText, color = '#B91C1C') {
  return {
    id: `hline_${labelText}`,
    afterDraw(chart) {
      const { ctx, chartArea, scales } = chart;
      if (!chartArea || !scales.y) return;
      const y = scales.y.getPixelForValue(value);
      if (y < chartArea.top || y > chartArea.bottom) return;
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.4;
      ctx.setLineDash([5, 4]);
      ctx.beginPath();
      ctx.moveTo(chartArea.left, y);
      ctx.lineTo(chartArea.right, y);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = color;
      ctx.font = `600 10.5px ${FONT_MONO}`;
      ctx.textAlign = 'right';
      ctx.fillText(labelText, chartArea.right - 4, y - 5);
      ctx.restore();
    },
  };
}

function makeVerticalLinePlugin(getValueFn, labelText, color = '#64748B', dash = [4, 4]) {
  return {
    id: `vline_${labelText}`,
    afterDraw(chart) {
      const val = getValueFn();
      if (val === null || val === undefined) return;
      const { ctx, chartArea, scales } = chart;
      if (!chartArea || !scales.x) return;
      const labels = chart.data.labels;
      if (!labels || !labels.length) return;
      // Find closest label index
      let bestIdx = -1;
      let bestDiff = Infinity;
      for (let i = 0; i < labels.length; i++) {
        const d = Math.abs(Number(labels[i]) - val);
        if (d < bestDiff) { bestDiff = d; bestIdx = i; }
      }
      if (bestIdx < 0 || bestDiff > 0.6) return;
      const x = scales.x.getPixelForValue(bestIdx);
      if (x < chartArea.left || x > chartArea.right) return;
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.2;
      ctx.setLineDash(dash);
      ctx.beginPath();
      ctx.moveTo(x, chartArea.top);
      ctx.lineTo(x, chartArea.bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = color;
      ctx.font = `600 10px ${FONT_MONO}`;
      ctx.textAlign = 'left';
      const tx = x + 4 > chartArea.right - 75 ? x - 4 : x + 4;
      if (tx < x) ctx.textAlign = 'right';
      ctx.fillText(labelText, tx, chartArea.top + 11);
      ctx.restore();
    },
  };
}

export class BridgeCharts {
  constructor() {
    this.cutTimeS = 45.0;
    this.fBaseCab = 0.8955;
    this.showPcaPhi = false;
    this.maxWavePts = 150; // 15 s @ 10 Hz

    this.waveChart = this._createWaveChart();
    this.fftChart = this._createFftChart();
    this.scoreChart = this._createScoreChart();
  }

  _createWaveChart() {
    const ctx = document.getElementById('chart-waveform').getContext('2d');
    return new Chart(ctx, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'at_cab_4030 (m/s²)',
            data: [],
            borderColor: '#001B44',
            borderWidth: 1.8,
            pointRadius: 0,
            tension: 0,
          },
          {
            label: 'ay_main_mid (m/s²)',
            data: [],
            borderColor: '#64748B',
            borderWidth: 1.2,
            borderDash: [4, 3],
            pointRadius: 0,
            tension: 0,
          },
        ],
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            position: 'top',
            align: 'end',
            labels: { boxWidth: 12, boxHeight: 2, font: { family: FONT_MONO, size: 10.5 }, color: '#475569' },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { maxTicksLimit: 7, font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
          y: {
            grid: { color: GRID_COLOR },
            ticks: { maxTicksLimit: 6, font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
        },
      },
    });
  }

  _createFftChart() {
    const ctx = document.getElementById('chart-fft').getContext('2d');
    return new Chart(ctx, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'at_cab_4030',
            data: [],
            borderColor: '#001B44',
            borderWidth: 2,
            pointRadius: 0,
            tension: 0.15,
          },
          {
            label: 'at_cab_4020 (chuẩn)',
            data: [],
            borderColor: '#64748B',
            borderWidth: 1.3,
            borderDash: [4, 3],
            pointRadius: 0,
            tension: 0.15,
          },
        ],
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            position: 'top',
            align: 'end',
            labels: { boxWidth: 12, boxHeight: 2, font: { family: FONT_MONO, size: 10.5 }, color: '#475569' },
          },
        },
        scales: {
          x: {
            title: { display: true, text: 'Tần số (Hz)', font: { size: 10.5 }, color: '#64748B' },
            grid: { display: false },
            ticks: { maxTicksLimit: 8, font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
          y: {
            beginAtZero: true,
            grid: { color: GRID_COLOR },
            ticks: { maxTicksLimit: 5, font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
        },
      },
      plugins: [makeVerticalLinePlugin(() => this.fBaseCab, 'F_base 0.895 Hz', '#B91C1C', [4, 3])],
    });
  }

  _createScoreChart() {
    const ctx = document.getElementById('chart-score').getContext('2d');
    return new Chart(ctx, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'OCSVM (chính)',
            data: [],
            borderColor: '#001B44',
            borderWidth: 2,
            pointRadius: 0,
            pointHoverRadius: 3,
            tension: 0,
            yAxisID: 'y',
          },
          {
            label: 'PCA Phi (thang log)',
            data: [],
            borderColor: '#64748B',
            borderWidth: 1.4,
            borderDash: [4, 3],
            pointRadius: 0,
            tension: 0,
            yAxisID: 'yLog',
            hidden: true,
          },
        ],
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            position: 'top',
            align: 'end',
            labels: { boxWidth: 12, boxHeight: 2, font: { family: FONT_MONO, size: 10.5 }, color: '#475569' },
          },
        },
        scales: {
          x: {
            title: { display: true, text: 'Thời gian mô phỏng (s)', font: { size: 10.5 }, color: '#64748B' },
            grid: { display: false },
            ticks: { maxTicksLimit: 10, font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
          y: {
            type: 'linear',
            min: -1.0,
            suggestedMax: 2.5,
            grid: { color: GRID_COLOR },
            ticks: { font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
          yLog: {
            type: 'logarithmic',
            position: 'right',
            display: false,
            min: 0.1,
            grid: { drawOnChartArea: false },
            ticks: { font: { family: FONT_MONO, size: 10 }, color: '#64748B' },
          },
        },
      },
      plugins: [
        makeThresholdLinePlugin(1.0, 'Ngưỡng p99 (1.0)', '#B91C1C'),
        makeVerticalLinePlugin(() => this.cutTimeS, 'Đứt dây t=45s', '#475569', [4, 3]),
      ],
    });
  }

  setCutTime(cutTimeS) {
    this.cutTimeS = cutTimeS;
    this.scoreChart.update('none');
  }

  setShowPcaPhi(show) {
    this.showPcaPhi = Boolean(show);
    this.scoreChart.data.datasets[1].hidden = !this.showPcaPhi;
    this.scoreChart.options.scales.yLog.display = this.showPcaPhi;
    this.scoreChart.update('none');
  }

  pushWavePoint(t_s, cab4030, ayMid) {
    const c = this.waveChart;
    c.data.labels.push(t_s.toFixed(1));
    c.data.datasets[0].data.push(cab4030);
    c.data.datasets[1].data.push(ayMid);
    if (c.data.labels.length > this.maxWavePts) {
      c.data.labels.shift();
      c.data.datasets[0].data.shift();
      c.data.datasets[1].data.shift();
    }
    c.update('none');
  }

  pushWaveBatch(ticks) {
    const c = this.waveChart;
    for (const pkt of ticks) {
      c.data.labels.push(pkt.t_s.toFixed(1));
      c.data.datasets[0].data.push(pkt.waveforms.at_cab_4030);
      c.data.datasets[1].data.push(pkt.waveforms.ay_main_mid);
    }
    while (c.data.labels.length > this.maxWavePts) {
      c.data.labels.shift();
      c.data.datasets[0].data.shift();
      c.data.datasets[1].data.shift();
    }
    c.update('none');
  }

  updateFft(fft) {
    if (!fft || !fft.freqs) return;
    if (fft.f_base && fft.f_base.f_cab_4030) this.fBaseCab = fft.f_base.f_cab_4030;
    const c = this.fftChart;
    c.data.labels = fft.freqs.map((f) => f.toFixed(2));
    c.data.datasets[0].data = fft.cab_4030;
    c.data.datasets[1].data = fft.cab_4020;
    c.update('none');
  }

  pushScorePoint(t_s, ocsvmNorm, pcaPhiNorm) {
    const c = this.scoreChart;
    c.data.labels.push(t_s.toFixed(1));
    c.data.datasets[0].data.push(ocsvmNorm);
    // Logarithmic scale requires strictly positive values
    c.data.datasets[1].data.push(Math.max(0.1, pcaPhiNorm));
    c.update('none');
  }

  reset() {
    for (const c of [this.waveChart, this.fftChart, this.scoreChart]) {
      c.data.labels = [];
      c.data.datasets.forEach((ds) => { ds.data = []; });
      c.update('none');
    }
  }
}
