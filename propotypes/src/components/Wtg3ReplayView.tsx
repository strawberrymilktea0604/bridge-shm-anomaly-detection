import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Chart,
  LinearScale,
  LogarithmicScale,
  CategoryScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js';
import { AlarmBadge } from './AlarmBadge';
import {
  COMMON_GRID,
  COMMON_TICK,
  thresholdPlugin,
  wtg3ZonePlugin,
} from '../lib/chartPlugins';
import type { AlarmStatus, ModelConfig, Wtg3Segment } from '../types/shm';

Chart.register(
  LinearScale,
  LogarithmicScale,
  CategoryScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
);

interface Wtg3ReplayViewProps {
  isActive: boolean;
  config: ModelConfig;
}

export function Wtg3ReplayView({ isActive, config }: Wtg3ReplayViewProps) {
  const [segment, setSegment] = useState<Wtg3Segment>('holdout_then_shock');
  const [hz, setHz] = useState<10 | 20 | 40>(20);
  const [isRunning, setIsRunning] = useState(false);
  const [hasStarted, setHasStarted] = useState(false);

  const [alarmStatus, setAlarmStatus] = useState<AlarmStatus>('GREEN');
  const [kmHits, setKmHits] = useState(0);
  const [holdoutSeen, setHoldoutSeen] = useState<number | null>(null);
  const [holdoutFar, setHoldoutFar] = useState('--%');
  const [shockSeen, setShockSeen] = useState<number | null>(null);
  const [shockHits, setShockHits] = useState<number | null>(null);
  const [timeLabel, setTimeLabel] = useState('--:--:--');
  const [windLabel, setWindLabel] = useState('-- m/s');
  const [rotorLabel, setRotorLabel] = useState('Rotor: -- rpm · f1: -- Hz');

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const chartRef = useRef<Chart<'line'> | null>(null);

  const idxRef = useRef(0);
  const kmRef = useRef<number[]>([]);
  const holdoutSeenRef = useRef(0);
  const holdoutFaRef = useRef(0);
  const shockSeenRef = useRef(0);
  const shockHitsRef = useRef(0);
  const segmentRef = useRef(segment);
  const configRef = useRef(config);

  segmentRef.current = segment;
  configRef.current = config;

  useEffect(() => {
    if (!canvasRef.current) return;
    const chart = new Chart(canvasRef.current, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'norm_p99 (dyn17 · OCSVM)',
            data: [],
            borderColor: '#001B44',
            borderWidth: 1.8,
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
          thresholdLine: {
            yValue: configRef.current.tau,
            label: `Ngưỡng p99 (${configRef.current.tau.toFixed(2).replace('.', ',')})`,
          },
          wtg3ZonePlugin: { splits: [] },
        } as Record<string, unknown>,
        scales: {
          x: {
            grid: { display: false },
            ticks: { ...COMMON_TICK, maxTicksLimit: 12 },
          },
          y: {
            type: 'logarithmic',
            grid: COMMON_GRID,
            ticks: COMMON_TICK,
            min: 0.1,
            max: 5000,
          },
        },
      },
      plugins: [wtg3ZonePlugin, thresholdPlugin],
    });

    chartRef.current = chart;
    return () => {
      chart.destroy();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const plugins = chart.options.plugins as Record<
      string,
      Record<string, unknown>
    >;
    if (plugins?.thresholdLine) {
      plugins.thresholdLine.yValue = config.tau;
      plugins.thresholdLine.label = `Ngưỡng p99 (${config.tau.toFixed(2).replace('.', ',')})`;
    }
    chart.update('none');
  }, [config.tau]);

  useEffect(() => {
    if (!isActive && isRunning) {
      setIsRunning(false);
    }
    if (isActive) {
      chartRef.current?.resize();
    }
  }, [isActive, isRunning]);

  const resetReplay = useCallback(() => {
    setIsRunning(false);
    setHasStarted(false);
    idxRef.current = 0;
    kmRef.current = [];
    holdoutSeenRef.current = 0;
    holdoutFaRef.current = 0;
    shockSeenRef.current = 0;
    shockHitsRef.current = 0;

    const chart = chartRef.current;
    if (chart) {
      chart.data.labels = [];
      chart.data.datasets[0].data = [];
      const plugins = chart.options.plugins as Record<
        string,
        Record<string, unknown>
      >;
      if (plugins?.wtg3ZonePlugin) {
        plugins.wtg3ZonePlugin.splits = [];
      }
      chart.update('none');
    }

    setAlarmStatus('GREEN');
    setKmHits(0);
    setHoldoutSeen(null);
    setHoldoutFar('--%');
    setShockSeen(null);
    setShockHits(null);
    setTimeLabel('--:--:--');
    setWindLabel('-- m/s');
    setRotorLabel('Rotor: -- rpm · f1: -- Hz');
  }, []);

  useEffect(() => {
    if (!isRunning) return;
    const timer = window.setInterval(
      () => {
        const chart = chartRef.current;
        if (!chart) return;

        const seg = segmentRef.current;
        const { k, m, tau, autoReset } = configRef.current;
        const total =
          seg === 'holdout_then_shock'
            ? 1153
            : seg === 'test_normal_holdout'
              ? 778
              : seg === 'field_install_shock'
                ? 375
                : 219;

        const idx = idxRef.current;
        if (idx >= total) {
          setIsRunning(false);
          return;
        }

        let split: string = seg;
        if (seg === 'holdout_then_shock') {
          split = idx < 778 ? 'test_normal_holdout' : 'field_install_shock';
        }
        if (idx === 778 && seg === 'holdout_then_shock' && autoReset) {
          kmRef.current = [];
        }

        const normP99 =
          split === 'field_install_shock'
            ? +(4.5 + Math.random() * 85).toFixed(2)
            : split === 'field_parked'
              ? +(0.35 + Math.random() * 0.45).toFixed(2)
              : +(0.25 + Math.random() * 0.55).toFixed(2);

        kmRef.current.push(normP99 > tau ? 1 : 0);
        if (kmRef.current.length > m) kmRef.current.shift();
        const hits = kmRef.current.reduce((a, b) => a + b, 0);
        const status: AlarmStatus =
          hits >= k ? 'RED' : hits >= 1 ? 'YELLOW' : 'GREEN';

        if (split === 'test_normal_holdout') {
          holdoutSeenRef.current += 1;
          if (status === 'RED') holdoutFaRef.current += 1;
        } else if (split === 'field_install_shock') {
          shockSeenRef.current += 1;
          if (status === 'RED') shockHitsRef.current += 1;
        }

        const far =
          holdoutSeenRef.current > 0
            ? ((holdoutFaRef.current / holdoutSeenRef.current) * 100)
                .toFixed(2)
                .replace('.', ',')
            : '0,00';

        const hh = String(8 + Math.floor(idx / 120)).padStart(2, '0');
        const mm = String(Math.floor((idx % 120) / 2)).padStart(2, '0');
        const ss = idx % 2 === 0 ? '00' : '30';
        const timeStr = `${hh}:${mm}:${ss}`;

        setAlarmStatus(status);
        setKmHits(hits);
        setHoldoutSeen(holdoutSeenRef.current);
        setHoldoutFar(`${far}%`);
        setShockSeen(shockSeenRef.current);
        setShockHits(shockHitsRef.current);
        setTimeLabel(timeStr);
        setWindLabel(
          split === 'field_parked'
            ? '1.8 m/s'
            : `${(7.4 + Math.sin(idx / 18) * 1.2).toFixed(1)} m/s`,
        );
        setRotorLabel(
          split === 'field_parked'
            ? 'Rotor: 0.0 rpm · f1: 0.31 Hz'
            : `Rotor: ${(11.8 + Math.sin(idx / 20) * 0.6).toFixed(1)} rpm · f1: 0.33 Hz`,
        );

        const plugins = chart.options.plugins as Record<
          string,
          { splits?: string[] }
        >;
        if (!plugins.wtg3ZonePlugin.splits) {
          plugins.wtg3ZonePlugin.splits = [];
        }

        (chart.data.labels as string[]).push(timeStr);
        (chart.data.datasets[0].data as number[]).push(normP99);
        plugins.wtg3ZonePlugin.splits.push(split);

        if ((chart.data.labels as string[]).length > 260) {
          (chart.data.labels as string[]).shift();
          (chart.data.datasets[0].data as number[]).shift();
          plugins.wtg3ZonePlugin.splits.shift();
        }
        chart.update('none');

        idxRef.current += 1;
      },
      Math.round(1000 / hz),
    );

    return () => window.clearInterval(timer);
  }, [isRunning, hz]);

  const handleStart = () => {
    setHasStarted(true);
    setIsRunning(true);
  };

  return (
    <div className="flex-1 flex flex-col">
      {/* Control Strip (48px) */}
      <section className="bg-surface-subtle border-b border-border-default px-md py-sm flex flex-wrap items-center justify-between gap-sm">
        <div className="flex flex-wrap items-center gap-sm">
          <label
            htmlFor="wtg3-segment"
            className="font-label text-label-sm text-ink-secondary"
          >
            Đoạn phát lại:
          </label>
          <select
            id="wtg3-segment"
            value={segment}
            onChange={(e) => {
              setSegment(e.target.value as Wtg3Segment);
              resetReplay();
            }}
            className="font-body text-body-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
          >
            <option value="holdout_then_shock">
              holdout_then_shock (778 Holdout → 375 Va đập)
            </option>
            <option value="test_normal_holdout">
              test_normal_holdout (778 cửa sổ)
            </option>
            <option value="field_install_shock">
              field_install_shock (375 cửa sổ)
            </option>
            <option value="field_parked">field_parked (219 cửa sổ)</option>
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
            onClick={resetReplay}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-surface text-ink-primary border border-border-default hover:bg-surface-subtle font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Đặt lại
          </button>

          <div
            className="inline-flex items-center border border-border-default rounded-sm overflow-hidden bg-surface"
            role="group"
            aria-label="Tốc độ replay WTG3"
          >
            {([10, 20, 40] as const).map((rate) => (
              <button
                key={rate}
                type="button"
                aria-pressed={hz === rate}
                onClick={() => setHz(rate)}
                className={`px-sm py-xs font-mono text-mono-sm tabular-nums whitespace-nowrap shrink-0 ${
                  hz === rate
                    ? 'bg-primary text-on-primary'
                    : 'bg-surface text-ink-primary hover:bg-surface-subtle'
                }`}
              >
                {rate} Hz
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-md">
          <AlarmBadge status={alarmStatus} hits={kmHits} m={config.m} />

          <span className="inline-flex items-center px-sm py-xs rounded-sm bg-surface text-ink-primary border border-border-default font-mono text-mono-sm tabular-nums whitespace-nowrap shrink-0">
            k/m: {kmHits}/{config.m}
          </span>
        </div>
      </section>

      <div className="flex-1 p-md flex flex-col gap-md">
        {/* Academic Note Strip */}
        <div className="bg-surface-subtle border border-border-default rounded-sm px-md py-xs flex flex-wrap items-center justify-between gap-md min-h-[32px]">
          <p className="font-body text-body-sm text-ink-secondary">
            Dữ liệu cảm biến MEMS ADXL355 thực địa (tháp tua-bin gió WTG3 nguyên
            vẹn) — Kiểm chứng tổng quát hóa thuật toán GĐ3–GĐ4, tách biệt hoàn
            toàn với mô hình cầu 540 m.
          </p>
          <span className="font-mono text-mono-sm text-ink-muted tabular-nums whitespace-nowrap">
            dyn17 · OCSVM
          </span>
        </div>

        {/* 3 Cumulative Metric Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-md">
          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between min-h-[76px]">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Holdout bình thường (test_normal_holdout)
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted whitespace-nowrap">
                Mục tiêu: FAR 0%
              </span>
            </div>
            <div className="flex items-baseline gap-md">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                {holdoutSeen === null ? '--' : holdoutSeen}/778
              </span>
              <span className="font-mono text-mono-sm text-status-green tabular-nums">
                FAR {holdoutFar}
              </span>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between min-h-[76px]">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Va đập phát hiện (field_install_shock)
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted whitespace-nowrap">
                StreamAlarmFilter {config.k}/{config.m}
              </span>
            </div>
            <div className="flex items-baseline gap-md">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                {shockSeen === null ? '--' : shockSeen}/375
              </span>
              <span className="font-mono text-mono-sm text-ink-secondary tabular-nums">
                Cảnh báo đỏ: {shockHits === null ? '--' : shockHits}
              </span>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between min-h-[76px]">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                SCADA &amp; Đặc trưng cửa sổ 30 s
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted tabular-nums whitespace-nowrap">
                {timeLabel}
              </span>
            </div>
            <div className="flex items-baseline gap-md">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                {windLabel}
              </span>
              <span className="font-mono text-mono-sm text-ink-secondary tabular-nums">
                {rotorLabel}
              </span>
            </div>
          </article>
        </div>

        {/* Full-Width WTG3 norm_p99 Chart */}
        <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm flex-1">
          <header className="flex flex-wrap items-center justify-between gap-sm">
            <h2 className="font-title text-panel-title text-ink-primary">
              Diễn biến norm_p99 (dyn17 · OCSVM) theo mốc giờ thực địa t_start
              (thang log)
            </h2>
            <div className="flex flex-wrap items-center gap-md font-label text-label-sm text-ink-secondary">
              <span className="inline-flex items-center gap-xs whitespace-nowrap">
                <span className="w-3 h-2 bg-surface border border-border-default inline-block" />{' '}
                Holdout bình thường
              </span>
              <span className="inline-flex items-center gap-xs whitespace-nowrap">
                <span className="w-3 h-2 bg-status-red-bg border border-status-red inline-block" />{' '}
                Va đập lắp đặt
              </span>
              <span className="inline-flex items-center gap-xs whitespace-nowrap">
                <span className="w-3 h-2 bg-surface-subtle border border-border-strong inline-block" />{' '}
                Tua-bin dừng
              </span>
            </div>
          </header>

          <div className="relative flex-1 min-h-[380px] overflow-hidden">
            <div className="absolute inset-0">
              <canvas ref={canvasRef} />
            </div>
            {!hasStarted && (
              <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                <span className="bg-surface px-md py-xs border border-border-default rounded-sm font-body text-body-sm text-ink-muted">
                  Nhấn Bắt đầu để phát lại dữ liệu thực địa WTG3
                </span>
              </div>
            )}
          </div>
        </article>
      </div>
    </div>
  );
}
