import { BridgeSvg } from './bridge_svg.js';
import { BridgeCharts } from './charts_bridge.js';
import { Wtg3Chart } from './charts_wtg3.js';
import { fetchHealth, postControl, ShmWsClient } from './ws_client.js';

const $ = (id) => document.getElementById(id);

const bridgeSvg = new BridgeSvg($('bridge-svg-container'));
const bridgeCharts = new BridgeCharts();
const wtg3Chart = new Wtg3Chart();

let currentBridgeScenario = null;
let lastAlarmStatus = 'GREEN';
let cutLogged = false;
let bridgeLogs = [];
let bridgeWsConnected = false;
let wtg3WsConnected = false;

function updateWsIndicator() {
  const ok = bridgeWsConnected || wtg3WsConnected;
  const dot = $('ws-dot');
  dot.classList.toggle('connected', ok);
  dot.classList.toggle('disconnected', !ok);
  $('ws-text').textContent = ok ? 'WS: Connected' : 'WS: Reconnecting';
}

function setAlarmBadge(badgeId, textId, status, kmHits = 0) {
  const badge = $(badgeId);
  const text = $(textId);
  badge.classList.remove('status-green', 'status-yellow', 'status-red');
  if (status === 'RED') {
    badge.classList.add('status-red');
    text.textContent = `CẢNH BÁO ĐỎ (${kmHits}/3)`;
  } else if (status === 'YELLOW') {
    badge.classList.add('status-yellow');
    text.textContent = `THEO DÕI (${kmHits}/3)`;
  } else {
    badge.classList.add('status-green');
    text.textContent = 'BÌNH THƯỜNG';
  }
}

function addBridgeLog(t_s, status, desc) {
  bridgeLogs.unshift({ t_s, status, desc });
  bridgeLogs = bridgeLogs.slice(0, 6);
  const tbody = $('bridge-log-body');
  tbody.innerHTML = bridgeLogs.map((row) => {
    const cls = row.status === 'RED' ? 'status-red' : row.status === 'YELLOW' ? 'status-yellow' : 'status-green';
    return `<tr>
      <td class="mono">${row.t_s.toFixed(1)} s</td>
      <td><span class="mini-badge ${cls}">${row.status}</span></td>
      <td>${row.desc}</td>
    </tr>`;
  }).join('');
}

function clearBridgeLog() {
  bridgeLogs = [];
  $('bridge-log-body').innerHTML = '<tr class="log-empty"><td colspan="3">Chưa có sự kiện. Nhấn Bắt đầu để quan trắc.</td></tr>';
}

function handleBridgeMsg(msg) {
  if (msg.type === 'reset') {
    currentBridgeScenario = msg.scenario;
    bridgeSvg.reset();
    bridgeCharts.reset();
    bridgeCharts.setCutTime(msg.scenario?.cut_time_s ?? null);
    clearBridgeLog();
    lastAlarmStatus = 'GREEN';
    cutLogged = false;
    setAlarmBadge('bridge-alarm-badge', 'bridge-alarm-text', 'GREEN', 0);
    $('bridge-km-chip').textContent = 'k/m: 0/3';
    $('bridge-time-chip').textContent = 't = 0.0 s';
    $('bridge-cpu-chip').textContent = 'CPU: -- ms';
    $('latency-chip').textContent = 'Độ trễ: --';
    $('score-readout').textContent = 'OCSVM: --';
    $('m-fcab4030').textContent = '--';
    $('m-fcab4020').textContent = '--';
    $('m-fm1').textContent = '--';
    $('m-rms-mid').textContent = '--';
    $('wave-empty-hint').classList.remove('hidden');
    return;
  }

  if (msg.type === 'status') {
    currentBridgeScenario = msg.scenario;
    bridgeCharts.setCutTime(msg.scenario?.cut_time_s ?? null);
    if (msg.transport) $('transport-badge').textContent = msg.transport.toUpperCase();
    return;
  }

  if (msg.type === 'preroll') {
    $('wave-empty-hint').classList.add('hidden');
    bridgeCharts.pushWaveBatch(msg.waveforms || []);
    return;
  }

  if (msg.type === 'tick') {
    $('wave-empty-hint').classList.add('hidden');
    $('bridge-time-chip').textContent = `t = ${msg.t_s.toFixed(1)} s`;
    bridgeCharts.pushWavePoint(msg.t_s, msg.waveforms.at_cab_4030, msg.waveforms.ay_main_mid);

    const exc = msg.excitation;
    if (exc) {
      bridgeSvg.updateExcitation(exc);
      $('bridge-env-info').textContent =
        `Xe trên cầu: ${exc.n_active} (${Math.round(exc.active_load_kN)} kN) · Gió: ${exc.wind_rms_kN_m.toFixed(2)} kN/m · T: ${exc.temp_C.toFixed(1)} °C`;
    }

    const cutT = currentBridgeScenario?.cut_time_s;
    if (cutT !== null && cutT !== undefined && msg.t_s >= cutT && !cutLogged) {
      cutLogged = true;
      bridgeSvg.setAlarmState(lastAlarmStatus, 'cut', true);
      addBridgeLog(cutT, 'YELLOW', 'Sự kiện mô phỏng: Đứt đột ngột dây văng 4030.');
    }
    return;
  }

  if (msg.type === 'inference') {
    $('wave-empty-hint').classList.add('hidden');
    const fk = msg.features_key;
    $('m-fcab4030').textContent = fk.f_cab_4030.toFixed(3);
    $('m-fcab4020').textContent = fk.f_cab_4020.toFixed(3);
    $('m-fm1').textContent = fk.f_m1.toFixed(3);
    $('m-rms-mid').textContent = fk.rms_mid.toFixed(3);

    const ocsvm = msg.scores.ocsvm;
    const pcaPhi = msg.scores.pca_phi;
    $('score-readout').textContent = `OCSVM: ${ocsvm.norm_score.toFixed(2)} · PCA Φ: ${pcaPhi.norm_score.toFixed(2)}`;
    bridgeCharts.pushScorePoint(msg.t_s, ocsvm.norm_score, pcaPhi.norm_score);
    bridgeCharts.updateFft(msg.fft_spectrum);

    const al = msg.alarm;
    $('bridge-km-chip').textContent = `k/m: ${al.km_text}`;
    $('bridge-cpu-chip').textContent = `CPU: ${al.cpu_ms.toFixed(2)} ms`;
    setAlarmBadge('bridge-alarm-badge', 'bridge-alarm-text', al.status, al.km_hits);

    const cutT = al.cut_time_s;
    const isCutNow = cutT !== null && cutT !== undefined && msg.t_s >= cutT;
    bridgeSvg.setAlarmState(al.status, currentBridgeScenario?.damage_type || 'none', isCutNow);

    if (al.latency_s !== null && al.latency_s !== undefined) {
      $('latency-chip').textContent = `Độ trễ: ${al.latency_s.toFixed(1)} s`;
    }

    if (al.status !== lastAlarmStatus) {
      if (al.status === 'YELLOW') {
        addBridgeLog(msg.t_s, 'YELLOW', `1/3 cửa sổ vượt ngưỡng p99 (OCSVM ${ocsvm.norm_score.toFixed(2)}).`);
      } else if (al.status === 'RED') {
        const latTxt = al.latency_s !== null ? ` (trễ ${al.latency_s.toFixed(1)} s)` : '';
        addBridgeLog(msg.t_s, 'RED', `Xác nhận bất thường k=2/3${latTxt}. f_4030=${fk.f_cab_4030.toFixed(2)} Hz.`);
      } else if (al.status === 'GREEN') {
        addBridgeLog(msg.t_s, 'GREEN', 'Trạng thái ổn định trở lại trong vùng an toàn.');
      }
      lastAlarmStatus = al.status;
    }
    return;
  }

  if (msg.type === 'ended') {
    addBridgeLog(currentBridgeScenario?.duration_s || 90.0, lastAlarmStatus, 'Hoàn tất phát hết bản ghi kịch bản.');
  }
}

function handleWtg3Msg(msg) {
  if (msg.type === 'reset') {
    wtg3Chart.reset();
    $('w-holdout-seen').textContent = '0';
    $('w-holdout-far').textContent = 'FAR 0,00%';
    $('w-shock-hits').textContent = '0';
    $('w-shock-seen').textContent = 'Đã quét: 0';
    $('w-wind').textContent = '--';
    $('w-scada-sub').textContent = 'Rotor: -- rpm · f1: -- Hz';
    $('w-time-start').textContent = '--:--:--';
    setAlarmBadge('wtg3-alarm-badge', 'wtg3-alarm-text', 'GREEN', 0);
    $('wtg3-km-chip').textContent = 'k/m: 0/3';
    return;
  }

  if (msg.type === 'status') {
    const modelLabel = String(msg.model || 'ocsvm').toUpperCase();
    $('wtg3-progress-chip').textContent = `${msg.feature_set} · ${modelLabel} · ${msg.idx}/${msg.total}`;
    $('wtg3-chart-title').textContent = `Diễn biến norm_p99 (${msg.feature_set} · ${modelLabel}) theo mốc giờ thực địa t_start (thang log)`;
    return;
  }

  if (msg.type === 'wtg3_window') {
    wtg3Chart.pushWindow(msg);
    const rs = msg.running_stats;
    $('w-holdout-seen').textContent = String(rs.holdout_seen);
    $('w-holdout-far').textContent = `FAR ${rs.holdout_km_far_pct.toFixed(2).replace('.', ',')}%`;
    $('w-shock-hits').textContent = String(rs.shock_km_hits);
    $('w-shock-seen').textContent = `Đã quét: ${rs.shock_seen}`;
    $('w-time-start').textContent = String(msg.t_start).slice(11, 19);
    $('w-wind').textContent = msg.scada.wind_ms !== null ? msg.scada.wind_ms.toFixed(1) : '--';
    const rpm = msg.scada.rotor_rpm !== null ? msg.scada.rotor_rpm.toFixed(1) : '--';
    const f1 = msg.scada.f1_hz !== null ? msg.scada.f1_hz.toFixed(3) : '--';
    $('w-scada-sub').textContent = `Rotor: ${rpm} rpm · f1: ${f1} Hz`;

    setAlarmBadge('wtg3-alarm-badge', 'wtg3-alarm-text', msg.status, msg.km_hits);
    $('wtg3-km-chip').textContent = `k/m: ${msg.km_text}`;
    $('wtg3-progress-chip').textContent = `${msg.feature_set} · ${msg.model.toUpperCase()} · ${msg.idx}/${msg.total}`;
  }
}

// Wire Tabs
document.querySelectorAll('.tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.dataset.tab;
    document.querySelectorAll('.tab-btn').forEach((b) => {
      const active = b.dataset.tab === target;
      b.classList.toggle('active', active);
      b.setAttribute('aria-selected', String(active));
    });
    $('panel-bridge').classList.toggle('active', target === 'bridge');
    $('panel-wtg3').classList.toggle('active', target === 'wtg3');

    // Auto-pause hidden tab
    if (target === 'bridge') postControl({ tab: 'wtg3', action: 'pause' }).catch(() => {});
    else postControl({ tab: 'bridge', action: 'pause' }).catch(() => {});
  });
});

// Tab 1 Controls
$('bridge-scenario').addEventListener('change', (e) => {
  postControl({ tab: 'bridge', action: 'configure', scenario: e.target.value }).catch(console.error);
});
$('bridge-btn-start').addEventListener('click', () => {
  postControl({ tab: 'bridge', action: 'start', scenario: $('bridge-scenario').value }).catch(console.error);
});
$('bridge-btn-pause').addEventListener('click', () => {
  postControl({ tab: 'bridge', action: 'pause' }).catch(console.error);
});
$('bridge-btn-reset').addEventListener('click', () => {
  postControl({ tab: 'bridge', action: 'reset', scenario: $('bridge-scenario').value }).catch(console.error);
});
document.querySelectorAll('[data-speed]').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('[data-speed]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    postControl({ tab: 'bridge', action: 'configure', speed: Number(btn.dataset.speed) }).catch(console.error);
  });
});
$('toggle-pca-phi').addEventListener('change', (e) => {
  bridgeCharts.setShowPcaPhi(e.target.checked);
});

// Toggle Waveform / FFT
$('view-btn-wave').addEventListener('click', () => {
  $('view-btn-wave').classList.add('active');
  $('view-btn-fft').classList.remove('active');
  $('chart-waveform').classList.remove('hidden');
  $('chart-fft').classList.add('hidden');
  $('wave-card-title').textContent = 'Sóng gia tốc dây 4030 & giữa nhịp (10 Hz)';
});
$('view-btn-fft').addEventListener('click', () => {
  $('view-btn-fft').classList.add('active');
  $('view-btn-wave').classList.remove('active');
  $('chart-fft').classList.remove('hidden');
  $('chart-waveform').classList.add('hidden');
  $('wave-card-title').textContent = 'Phổ FFT dây 4030 vs dây lành 4020 (0,10–2,50 Hz)';
});

// Tab 2 Controls
$('wtg3-segment').addEventListener('change', (e) => {
  postControl({ tab: 'wtg3', action: 'configure', segment: e.target.value, model: $('wtg3-model').value }).catch(console.error);
});
$('wtg3-model').addEventListener('change', (e) => {
  postControl({ tab: 'wtg3', action: 'configure', segment: $('wtg3-segment').value, model: e.target.value }).catch(console.error);
});
$('wtg3-btn-start').addEventListener('click', () => {
  postControl({ tab: 'wtg3', action: 'start', segment: $('wtg3-segment').value, model: $('wtg3-model').value }).catch(console.error);
});
$('wtg3-btn-pause').addEventListener('click', () => {
  postControl({ tab: 'wtg3', action: 'pause' }).catch(console.error);
});
$('wtg3-btn-reset').addEventListener('click', () => {
  postControl({ tab: 'wtg3', action: 'reset', segment: $('wtg3-segment').value, model: $('wtg3-model').value }).catch(console.error);
});
document.querySelectorAll('[data-rate]').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('[data-rate]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    postControl({ tab: 'wtg3', action: 'configure', rate_hz: Number(btn.dataset.rate) }).catch(console.error);
  });
});

// Connect WebSockets
const wsBridge = new ShmWsClient('/ws/bridge', handleBridgeMsg, (ok) => {
  bridgeWsConnected = ok;
  updateWsIndicator();
});
const wsWtg3 = new ShmWsClient('/ws/wtg3', handleWtg3Msg, (ok) => {
  wtg3WsConnected = ok;
  updateWsIndicator();
});
wsBridge.connect();
wsWtg3.connect();

fetchHealth()
  .then((h) => {
    if (h.transport_active) $('transport-badge').textContent = h.transport_active.toUpperCase();
  })
  .catch(() => {});
