import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Chart,
  LinearScale,
  LogarithmicScale,
  CategoryScale,
  LineController,
  LineElement,
  PointElement,
  Legend,
  Tooltip,
} from 'chart.js';
import { AlarmBadge } from './AlarmBadge';
import { BridgeDiagram } from './BridgeDiagram';
import { FFT_FREQS } from '../data/shmData';
import {
  COMMON_GRID,
  COMMON_TICK,
  thresholdPlugin,
  vLinePlugin,
} from '../lib/chartPlugins';
import type {
  AlarmStatus,
  BridgeLogEntry,
  BridgeScenario,
  IncidentRecord,
  ModelConfig,
} from '../types/shm';

Chart.register(
  LinearScale,
  LogarithmicScale,
  CategoryScale,
  LineController,
  LineElement,
  PointElement,
  Legend,
  Tooltip,
);

interface BridgeLiveViewProps {
  isActive: boolean;
  config: ModelConfig;
  onOpenAlerts: () => void;
  onRecordIncident: (incident: IncidentRecord) => void;
}

const fBaseIndex = FFT_FREQS.findIndex((f) => f >= 0.89);

export function BridgeLiveView({
  isActive,
  config,
  onOpenAlerts,
  onRecordIncident,
}: BridgeLiveViewProps) {
  const [scenario, setScenario] =
    useState<BridgeScenario>('TRANS_BASE_TO_D3_CUT');
  const [speed, setSpeed] = useState<1 | 2>(1);
  const [isRunning, setIsRunning] = useState(false);
  const [hasStarted, setHasStarted] = useState(false);
  const [signalView, setSignalView] = useState<'wave' | 'fft'>('wave');
  const [showPcaPhi, setShowPcaPhi] = useState(config.pcaLogDefault);

  const [alarmStatus, setAlarmStatus] = useState<AlarmStatus>('GREEN');
  const [kmHits, setKmHits] = useState(0);
  const [simTime, setSimTime] = useState('--.-');
  const [cpuMs, setCpuMs] = useState('--');
  const [ocsvmVal, setOcsvmVal] = useState('--');
  const [f4030Val, setF4030Val] = useState('--');
  const [f4020Val, setF4020Val] = useState('--');
  const [fm1Val, setFm1Val] = useState('--');
  const [rmsVal, setRmsVal] = useState('--');
  const [logs, setLogs] = useState<BridgeLogEntry[]>([]);

  const waveCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const fftCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const scoreCanvasRef = useRef<HTMLCanvasElement | null>(null);

  const waveChartRef = useRef<Chart<'line'> | null>(null);
  const fftChartRef = useRef<Chart<'line'> | null>(null);
  const scoreChartRef = useRef<Chart<'line'> | null>(null);

  const tickRef = useRef(0);
  const kmWindowRef = useRef<number[]>([]);
  const lastStatusRef = useRef<AlarmStatus>('GREEN');
  const configRef = useRef(config);
  const scenarioRef = useRef(scenario);
  const scoreHistoryRef = useRef<Array<{ label: string; score: number }>>([]);

  configRef.current = config;
  scenarioRef.current = scenario;

  // Sync PCA log default when saved config changes
  useEffect(() => {
    setShowPcaPhi(config.pcaLogDefault);
  }, [config.pcaLogDefault]);

  // Initialize Chart.js instances
  useEffect(() => {
    if (!waveCanvasRef.current || !fftCanvasRef.current || !scoreCanvasRef.current) {
      return;
    }

    const waveChart = new Chart(waveCanvasRef.current, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'at_cab_4030 (m/s²)',
            data: [],
            borderColor: '#001B44',
            borderWidth: 2,
            pointRadius: 0,
            tension: 0.1,
          },
          {
            label: 'ay_main_mid (m/s²)',
            data: [],
            borderColor: '#64748B',
            borderWidth: 1.4,
            borderDash: [4, 3],
            pointRadius: 0,
            tension: 0.1,
          },
        ],
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'top',
            align: 'end',
            labels: {
              boxWidth: 14,
              font: { family: '"IBM Plex Sans", sans-serif', size: 11 },
            },
          },
        },
        scales: {
          x: { grid: { display: false }, ticks: { ...COMMON_TICK, maxTicksLimit: 6 } },
          y: { grid: COMMON_GRID, ticks: COMMON_TICK, min: -0.6, max: 0.6 },
        },
      },
    });

    const fftChart = new Chart(fftCanvasRef.current, {
      type: 'line',
      data: {
        labels: FFT_FREQS.map((f) => f.toFixed(2)),
        datasets: [
          {
            label: 'Dây 4030',
            data: [],
            borderColor: '#001B44',
            borderWidth: 2,
            pointRadius: 0,
            tension: 0.2,
          },
          {
            label: 'Dây chuẩn 4020',
            data: [],
            borderColor: '#64748B',
            borderWidth: 1.4,
            borderDash: [4, 3],
            pointRadius: 0,
            tension: 0.2,
          },
        ],
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'top',
            align: 'end',
            labels: {
              boxWidth: 14,
              font: { family: '"IBM Plex Sans", sans-serif', size: 11 },
            },
          },
          vLinePlugin: {
            xIndex: fBaseIndex,
            color: '#001B44',
            label: 'F_base = 0,895 Hz',
          },
        } as Record<string, unknown>,
        scales: {
          x: {
            grid: { display: false },
            ticks: { ...COMMON_TICK, maxTicksLimit: 8 },
            title: {
              display: true,
              text: 'Tần số (Hz)',
              color: '#475569',
              font: { size: 11 },
            },
          },
          y: { grid: COMMON_GRID, ticks: COMMON_TICK, min: 0, max: 1.1 },
        },
      },
      plugins: [vLinePlugin],
    });

    const scoreChart = new Chart(scoreCanvasRef.current, {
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
            tension: 0,
          },
          {
            label: 'PCA Phi',
            data: [],
            borderColor: '#64748B',
            borderWidth: 1.4,
            borderDash: [4, 3],
            pointRadius: 0,
            tension: 0,
            hidden: !configRef.current.pcaLogDefault,
          },
        ],
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'top',
            align: 'end',
            labels: {
              boxWidth: 14,
              font: { family: '"IBM Plex Sans", sans-serif', size: 11 },
            },
          },
          thresholdLine: {
            yValue: configRef.current.tau,
            label: `Ngưỡng p99 (${configRef.current.tau.toFixed(2).replace('.', ',')})`,
          },
          vLinePlugin: {
            xIndex: -1,
            color: '#B91C1C',
            label: 'Đứt dây 4030 (45,0 s)',
          },
        } as Record<string, unknown>,
        scales: {
          x: {
            grid: { display: false },
            ticks: { ...COMMON_TICK, maxTicksLimit: 10 },
            title: {
              display: true,
              text: 'Thời gian mô phỏng (s)',
              color: '#475569',
              font: { size: 11 },
            },
          },
          y: {
            type: configRef.current.pcaLogDefault ? 'logarithmic' : 'linear',
            grid: COMMON_GRID,
            ticks: COMMON_TICK,
            min: configRef.current.pcaLogDefault ? 0.1 : 0,
            max: configRef.current.pcaLogDefault ? 2000 : 3.0,
          },
        },
      },
      plugins: [thresholdPlugin, vLinePlugin],
    });

    waveChartRef.current = waveChart;
    fftChartRef.current = fftChart;
    scoreChartRef.current = scoreChart;

    return () => {
      waveChart.destroy();
      fftChart.destroy();
      scoreChart.destroy();
      waveChartRef.current = null;
      fftChartRef.current = null;
      scoreChartRef.current = null;
    };
  }, []);

  // Update PCA Phi toggle and threshold line cleanly
  useEffect(() => {
    const scoreChart = scoreChartRef.current;
    if (!scoreChart) return;
    scoreChart.data.datasets[1].hidden = !showPcaPhi;
    const yScale = scoreChart.options.scales?.y as {
      type?: string;
      min?: number;
      max?: number;
    };
    if (yScale) {
      yScale.type = showPcaPhi ? 'logarithmic' : 'linear';
      yScale.min = showPcaPhi ? 0.1 : 0;
      yScale.max = showPcaPhi ? 2000 : 3.0;
    }
    const plugins = scoreChart.options.plugins as Record<
      string,
      Record<string, unknown>
    >;
    if (plugins?.thresholdLine) {
      plugins.thresholdLine.yValue = config.tau;
      plugins.thresholdLine.label = `Ngưỡng p99 (${config.tau.toFixed(2).replace('.', ',')})`;
    }
    scoreChart.update('none');
  }, [showPcaPhi, config.tau]);

  // Auto-pause when tab is switched away, and resize charts when becoming active
  useEffect(() => {
    if (!isActive && isRunning) {
      setIsRunning(false);
    }
    if (isActive) {
      waveChartRef.current?.resize();
      fftChartRef.current?.resize();
      scoreChartRef.current?.resize();
    }
  }, [isActive, isRunning]);

  useEffect(() => {
    if (signalView === 'wave') {
      waveChartRef.current?.resize();
    } else {
      fftChartRef.current?.resize();
    }
  }, [signalView]);

  const appendLog = useCallback(
    (timeStr: string, status: AlarmStatus, desc: string) => {
      setLogs((prev) => [
        {
          id: `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          timeStr,
          status,
          desc,
        },
        ...prev,
      ].slice(0, 6));
    },
    [],
  );

  const resetSimulation = useCallback(() => {
    setIsRunning(false);
    setHasStarted(false);
    tickRef.current = 0;
    kmWindowRef.current = [];
    lastStatusRef.current = 'GREEN';
    scoreHistoryRef.current = [];

    const waveChart = waveChartRef.current;
    if (waveChart) {
      waveChart.data.labels = [];
      waveChart.data.datasets.forEach((d) => {
        d.data = [];
      });
      waveChart.update('none');
    }

    const fftChart = fftChartRef.current;
    if (fftChart) {
      fftChart.data.datasets.forEach((d) => {
        d.data = [];
      });
      fftChart.update('none');
    }

    const scoreChart = scoreChartRef.current;
    if (scoreChart) {
      scoreChart.data.labels = [];
      scoreChart.data.datasets.forEach((d) => {
        d.data = [];
      });
      const plugins = scoreChart.options.plugins as Record<
        string,
        Record<string, unknown>
      >;
      if (plugins?.vLinePlugin) {
        plugins.vLinePlugin.xIndex = -1;
      }
      scoreChart.update('none');
    }

    setAlarmStatus('GREEN');
    setKmHits(0);
    setSimTime('--.-');
    setCpuMs('--');
    setOcsvmVal('--');
    setF4030Val('--');
    setF4020Val('--');
    setFm1Val('--');
    setRmsVal('--');
    setLogs([]);
  }, []);

  // Main simulation tick loop
  useEffect(() => {
    if (!isRunning) return;

    const timer = window.setInterval(
      () => {
        const waveChart = waveChartRef.current;
        const fftChart = fftChartRef.current;
        const scoreChart = scoreChartRef.current;
        if (!waveChart || !fftChart || !scoreChart) return;

        const currentTick = tickRef.current;
        const t = +(30.0 + currentTick * 0.1).toFixed(1);
        const scen = scenarioRef.current;
        const { k, m, tau } = configRef.current;

        let f4030 = 0.895;
        let isAnomState = false;
        if (scen === 'TRANS_BASE_TO_D3_CUT' && t >= 45.0) {
          f4030 = 0.62;
          isAnomState = true;
        } else if (scen === 'D1_T20') {
          f4030 = 0.801;
          isAnomState = true;
        } else if (scen === 'D2_T45') {
          f4030 = 0.742;
          isAnomState = true;
        }

        const w4030 = +(
          Math.sin(2 * Math.PI * f4030 * t) * (isAnomState ? 0.38 : 0.16) +
          (Math.random() - 0.5) * 0.05
        ).toFixed(3);
        const wMid = +(
          Math.sin(2 * Math.PI * 0.32 * t) * 0.11 +
          (Math.random() - 0.5) * 0.04
        ).toFixed(3);

        (waveChart.data.labels as string[]).push(t.toFixed(1));
        (waveChart.data.datasets[0].data as number[]).push(w4030);
        (waveChart.data.datasets[1].data as number[]).push(wMid);
        if ((waveChart.data.labels as string[]).length > 150) {
          (waveChart.data.labels as string[]).shift();
          (waveChart.data.datasets[0].data as number[]).shift();
          (waveChart.data.datasets[1].data as number[]).shift();
        }
        waveChart.update('none');
        setSimTime(t.toFixed(1));

        // Inference every 1.0 s (10 ticks)
        if (currentTick % 10 === 0) {
          let ocsvm = 0.42 + Math.random() * 0.18;
          let pcaPhi = 0.35 + Math.random() * 0.2;

          if (scen === 'BASE_HEAVY' && t >= 40 && t <= 43) {
            ocsvm = 0.78 + Math.random() * 0.12;
          } else if (scen === 'TRANS_BASE_TO_D3_CUT') {
            if (Math.abs(t - 45.0) < 0.05) {
              appendLog(
                '45,0 s',
                'GREEN',
                'Phát hiện sự kiện đứt dây 4030 (bắt đầu cửa sổ)',
              );
              const plugins = scoreChart.options.plugins as Record<
                string,
                Record<string, unknown>
              >;
              if (plugins?.vLinePlugin) {
                plugins.vLinePlugin.xIndex = (
                  scoreChart.data.labels as string[]
                ).length;
              }
            }
            if (t >= 46.0) {
              ocsvm = 2.15 + Math.random() * 0.45;
              pcaPhi = 680 + Math.random() * 240;
            }
          } else if (scen === 'D1_T20' || scen === 'D2_T45') {
            ocsvm = 1.85 + Math.random() * 0.35;
            pcaPhi = 420 + Math.random() * 120;
          }

          kmWindowRef.current.push(ocsvm > tau ? 1 : 0);
          if (kmWindowRef.current.length > m) {
            kmWindowRef.current.shift();
          }
          const hits = kmWindowRef.current.reduce((a, b) => a + b, 0);
          const status: AlarmStatus =
            hits >= k ? 'RED' : hits >= 1 ? 'YELLOW' : 'GREEN';

          setAlarmStatus(status);
          setKmHits(hits);
          setCpuMs((0.28 + Math.random() * 0.14).toFixed(2));
          setOcsvmVal(ocsvm.toFixed(2));
          setF4030Val(f4030.toFixed(3));
          setF4020Val('0.895');
          setFm1Val('0.322');
          setRmsVal((isAnomState ? 0.241 : 0.084).toFixed(3));

          scoreHistoryRef.current.push({
            label: `${t.toFixed(0)}s`,
            score: +ocsvm.toFixed(2),
          });
          if (scoreHistoryRef.current.length > 8) {
            scoreHistoryRef.current.shift();
          }

          if (status !== lastStatusRef.current) {
            const timeLabel = `${t.toFixed(1).replace('.', ',')} s`;
            const msg =
              status === 'RED'
                ? `Cảnh báo đỏ (${hits}/${m}) — Dây 4030 bất thường`
                : status === 'YELLOW'
                  ? `Theo dõi (${hits}/${m}) — Vượt ngưỡng τ`
                  : `Trở về trạng thái bình thường (0/${m})`;
            appendLog(timeLabel, status, msg);

            if (status === 'RED' || status === 'YELLOW') {
              onRecordIncident({
                id: `LIVE-${Math.floor(t)}-${currentTick}`,
                time: `t = ${timeLabel}`,
                range: '24h',
                source: 'BRIDGE',
                sourceLabel: 'Cầu 540 m',
                status,
                channel: 'at_cab_4030',
                score: ocsvm.toFixed(2).replace('.', ','),
                title: `${status === 'RED' ? 'Cảnh báo trực tiếp' : 'Theo dõi trực tiếp'} (${scen})`,
                freq: `${f4030.toFixed(3).replace('.', ',')} Hz`,
                km: `${hits}/${m} cửa sổ vượt τ`,
                pca: pcaPhi.toFixed(1).replace('.', ','),
                series: scoreHistoryRef.current.map((p) => p.score),
                labels: scoreHistoryRef.current.map((p) => p.label),
                desc: msg,
                note: `Ghi nhận từ luồng mô phỏng trực tiếp kịch bản ${scen} với ngưỡng τ = ${tau.toFixed(2).replace('.', ',')}x và bộ lọc k/m = ${k}/${m}.`,
              });
            }
            lastStatusRef.current = status;
          }

          (scoreChart.data.labels as string[]).push(t.toFixed(1));
          (scoreChart.data.datasets[0].data as number[]).push(+ocsvm.toFixed(3));
          (scoreChart.data.datasets[1].data as number[]).push(+pcaPhi.toFixed(1));
          if ((scoreChart.data.labels as string[]).length > 60) {
            (scoreChart.data.labels as string[]).shift();
            (scoreChart.data.datasets[0].data as number[]).shift();
            (scoreChart.data.datasets[1].data as number[]).shift();
            const plugins = scoreChart.options.plugins as Record<
              string,
              Record<string, unknown>
            >;
            if (
              plugins?.vLinePlugin &&
              typeof plugins.vLinePlugin.xIndex === 'number' &&
              plugins.vLinePlugin.xIndex >= 0
            ) {
              plugins.vLinePlugin.xIndex -= 1;
            }
          }
          scoreChart.update('none');

          // Update FFT Spectrum
          fftChart.data.datasets[0].data = FFT_FREQS.map(
            (f) => +Math.exp(-Math.pow((f - f4030) / 0.04, 2)).toFixed(3),
          );
          fftChart.data.datasets[1].data = FFT_FREQS.map(
            (f) =>
              +(0.85 * Math.exp(-Math.pow((f - 0.895) / 0.04, 2))).toFixed(3),
          );
          fftChart.update('none');
        }

        tickRef.current += 1;
      },
      speed === 2 ? 50 : 100,
    );

    return () => window.clearInterval(timer);
  }, [isRunning, speed, appendLog, onRecordIncident]);

  const handleStart = () => {
    setHasStarted(true);
    setIsRunning(true);
  };

  const handleScenarioChange = (next: BridgeScenario) => {
    setScenario(next);
    resetSimulation();
  };

  return (
    <div className="flex-1 flex flex-col">
      {/* Control Strip (48px) */}
      <section className="bg-surface-subtle border-b border-border-default px-md py-sm flex flex-wrap items-center justify-between gap-sm">
        <div className="flex flex-wrap items-center gap-sm">
          <label
            htmlFor="bridge-scenario"
            className="font-label text-label-sm text-ink-secondary"
          >
            Kịch bản:
          </label>
          <select
            id="bridge-scenario"
            value={scenario}
            onChange={(e) =>
              handleScenarioChange(e.target.value as BridgeScenario)
            }
            className="font-body text-body-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
          >
            <option value="TRANS_BASE_TO_D3_CUT">
              TRANS_BASE_TO_D3_CUT (Đứt dây 4030 @ 45,0 s)
            </option>
            <option value="BASE_HEAVY">BASE_HEAVY (Xe tải nặng ≥ 1.500 kN)</option>
            <option value="D1_T20">D1_T20 (Chùng 20% lực căng dây 4030)</option>
            <option value="D2_T45">D2_T45 (Chùng 45% lực căng dây 4030)</option>
          </select>

          <button
            type="button"
            disabled={isRunning}
            onClick={handleStart}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-primary text-on-primary hover:bg-primary-hover disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong transition-colors duration-100 font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Bắt đầu
          </button>

          <button
            type="button"
            disabled={!isRunning}
            onClick={() => setIsRunning(false)}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-surface text-ink-primary border border-border-default hover:bg-surface-subtle disabled:opacity-50 disabled:cursor-not-allowed font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Tạm dừng
          </button>

          <button
            type="button"
            onClick={resetSimulation}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-surface text-ink-primary border border-border-default hover:bg-surface-subtle font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Đặt lại
          </button>

          <div
            className="inline-flex items-center border border-border-default rounded-sm overflow-hidden bg-surface"
            role="group"
            aria-label="Tốc độ phát"
          >
            {([1, 2] as const).map((s) => (
              <button
                key={s}
                type="button"
                aria-pressed={speed === s}
                onClick={() => setSpeed(s)}
                className={`px-sm py-xs font-mono text-mono-sm tabular-nums whitespace-nowrap shrink-0 ${
                  speed === s
                    ? 'bg-primary text-on-primary'
                    : 'bg-surface text-ink-primary hover:bg-surface-subtle'
                }`}
              >
                {s}x
              </button>
            ))}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-md">
          <AlarmBadge status={alarmStatus} hits={kmHits} m={config.m} />

          <span className="inline-flex items-center px-sm py-xs rounded-sm bg-surface text-ink-primary border border-border-default font-mono text-mono-sm tabular-nums whitespace-nowrap shrink-0">
            k/m: {kmHits}/{config.m}
          </span>

          <span className="font-mono text-mono-sm text-ink-secondary tabular-nums whitespace-nowrap">
            t = {simTime} s
          </span>
          <span className="font-mono text-mono-sm text-ink-secondary tabular-nums whitespace-nowrap">
            CPU: {cpuMs} ms
          </span>
        </div>
      </section>

      {/* Main Grid Tab 1 */}
      <div className="flex-1 p-md flex flex-col gap-md">
        {/* Top Row: 50% / 50% */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-md">
          {/* Left: Bridge SVG Diagram + 4 KPI Strip */}
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col justify-between gap-sm">
            <header className="flex items-center justify-between gap-sm">
              <h2 className="font-title text-panel-title text-ink-primary">
                Sơ đồ mặt đứng cầu dây văng 540 m (120 : 300 : 120 m)
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted whitespace-nowrap">
                10 kênh · 100 Hz
              </span>
            </header>

            <BridgeDiagram isAlert={alarmStatus === 'RED'} />

            <div className="grid grid-cols-2 sm:grid-cols-4 border border-border-default rounded-sm divide-y sm:divide-y-0 sm:divide-x divide-border-default bg-surface">
              <div className="px-sm py-xs">
                <div className="font-label text-label-sm text-ink-secondary">
                  f_cab_4030
                </div>
                <div className="font-metric text-metric-lg text-ink-primary tabular-nums">
                  {f4030Val}{' '}
                  <span className="font-mono text-mono-sm text-ink-muted">
                    Hz
                  </span>
                </div>
              </div>
              <div className="px-sm py-xs">
                <div className="font-label text-label-sm text-ink-secondary">
                  f_cab_4020
                </div>
                <div className="font-metric text-metric-lg text-ink-primary tabular-nums">
                  {f4020Val}{' '}
                  <span className="font-mono text-mono-sm text-ink-muted">
                    Hz
                  </span>
                </div>
              </div>
              <div className="px-sm py-xs">
                <div className="font-label text-label-sm text-ink-secondary">
                  f_m1 (nhịp chính)
                </div>
                <div className="font-metric text-metric-lg text-ink-primary tabular-nums">
                  {fm1Val}{' '}
                  <span className="font-mono text-mono-sm text-ink-muted">
                    Hz
                  </span>
                </div>
              </div>
              <div className="px-sm py-xs">
                <div className="font-label text-label-sm text-ink-secondary">
                  RMS giữa nhịp
                </div>
                <div className="font-metric text-metric-lg text-ink-primary tabular-nums">
                  {rmsVal}{' '}
                  <span className="font-mono text-mono-sm text-ink-muted">
                    m/s²
                  </span>
                </div>
              </div>
            </div>
          </article>

          {/* Right: Waveform & FFT Spectrum Card */}
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
            <header className="flex flex-wrap items-center justify-between gap-sm">
              <h2 className="font-title text-panel-title text-ink-primary">
                {signalView === 'wave'
                  ? 'Sóng gia tốc dây 4030 & giữa nhịp (10 Hz)'
                  : 'Phổ FFT dây 4030 vs đối chứng 4020 (0,10–2,50 Hz)'}
              </h2>
              <div
                className="inline-flex items-center gap-xs bg-surface-subtle p-xs rounded-sm border border-border-default"
                role="tablist"
                aria-label="Chế độ đồ thị tín hiệu"
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={signalView === 'wave'}
                  onClick={() => setSignalView('wave')}
                  className={`px-sm py-xs rounded-sm font-label text-label-sm whitespace-nowrap shrink-0 ${
                    signalView === 'wave'
                      ? 'bg-surface text-primary border border-border-default'
                      : 'text-ink-secondary hover:text-ink-primary border border-transparent'
                  }`}
                >
                  Sóng gia tốc
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={signalView === 'fft'}
                  onClick={() => setSignalView('fft')}
                  className={`px-sm py-xs rounded-sm font-label text-label-sm whitespace-nowrap shrink-0 ${
                    signalView === 'fft'
                      ? 'bg-surface text-primary border border-border-default'
                      : 'text-ink-secondary hover:text-ink-primary border border-transparent'
                  }`}
                >
                  Phổ FFT
                </button>
              </div>
            </header>

            <div className="relative flex-1 min-h-[245px] overflow-hidden">
              <div
                className={
                  signalView === 'wave' ? 'absolute inset-0' : 'hidden'
                }
              >
                <canvas ref={waveCanvasRef} />
              </div>
              <div
                className={signalView === 'fft' ? 'absolute inset-0' : 'hidden'}
              >
                <canvas ref={fftCanvasRef} />
              </div>
              {!hasStarted && (
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                  <span className="bg-surface px-md py-xs border border-border-default rounded-sm font-body text-body-sm text-ink-muted">
                    Nhấn Bắt đầu để chạy luồng mô phỏng
                  </span>
                </div>
              )}
            </div>
          </article>
        </div>

        {/* Bottom Row: 70% / 30% */}
        <div className="grid grid-cols-1 lg:grid-cols-[7fr_3fr] gap-md flex-1">
          {/* Left: Anomaly Score Chart */}
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
            <header className="flex flex-wrap items-center justify-between gap-sm">
              <div className="flex flex-wrap items-center gap-md">
                <h2 className="font-title text-panel-title text-ink-primary">
                  Điểm bất thường (norm_score vs ngưỡng p99 τ ={' '}
                  {config.tau.toFixed(2).replace('.', ',')})
                </h2>
                <span className="font-mono text-mono-sm text-ink-primary tabular-nums">
                  OCSVM: <strong>{ocsvmVal}</strong>
                </span>
              </div>
              <label className="inline-flex items-center gap-xs cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={showPcaPhi}
                  onChange={(e) => setShowPcaPhi(e.target.checked)}
                  className="rounded-sm border-border-strong text-primary focus:ring-border-strong"
                />
                <span className="font-label text-label-sm text-ink-secondary">
                  Hiện thêm PCA Phi (thang log)
                </span>
              </label>
            </header>

            <div className="relative flex-1 min-h-[250px] overflow-hidden">
              <div className="absolute inset-0">
                <canvas ref={scoreCanvasRef} />
              </div>
              {!hasStarted && (
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                  <span className="bg-surface px-md py-xs border border-border-default rounded-sm font-body text-body-sm text-ink-muted">
                    Nhấn Bắt đầu để chạy luồng mô phỏng
                  </span>
                </div>
              )}
            </div>
          </article>

          {/* Right: Event Log (6 latest rows) */}
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
            <header className="flex items-center justify-between gap-sm">
              <h2 className="font-title text-panel-title text-ink-primary">
                Nhật ký sự kiện
              </h2>
              <button
                type="button"
                onClick={onOpenAlerts}
                className="font-label text-label-sm text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong rounded-sm whitespace-nowrap shrink-0"
              >
                Xem chi tiết →
              </button>
            </header>

            <div className="flex-1 overflow-auto border border-border-default rounded-sm bg-surface">
              <table className="w-full text-left border-collapse">
                <thead className="bg-surface-subtle border-b border-border-default">
                  <tr>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[68px]"
                    >
                      Thời gian
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[82px]"
                    >
                      Trạng thái
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary"
                    >
                      Mô tả
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-default">
                  {logs.length === 0 ? (
                    <tr>
                      <td
                        colSpan={3}
                        className="py-md px-sm text-center font-body text-body-sm text-ink-muted"
                      >
                        Chưa có sự kiện. Nhấn Bắt đầu để quan trắc.
                      </td>
                    </tr>
                  ) : (
                    logs.map((row) => {
                      const badgeCls =
                        row.status === 'RED'
                          ? 'bg-status-red-bg text-on-status-red-bg'
                          : row.status === 'YELLOW'
                            ? 'bg-status-yellow-bg text-on-status-yellow-bg'
                            : 'bg-status-green-bg text-on-status-green-bg';
                      return (
                        <tr key={row.id}>
                          <td className="py-xs px-sm font-mono text-mono-sm text-ink-primary tabular-nums whitespace-nowrap">
                            {row.timeStr}
                          </td>
                          <td className="py-xs px-sm">
                            <span
                              className={`inline-block px-xs py-0.5 rounded-sm font-badge text-label-sm uppercase whitespace-nowrap ${badgeCls}`}
                            >
                              {row.status}
                            </span>
                          </td>
                          <td className="py-xs px-sm font-body text-body-sm text-ink-primary">
                            {row.desc}
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </article>
        </div>
      </div>
    </div>
  );
}
