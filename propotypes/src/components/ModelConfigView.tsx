import { useEffect, useRef, useState } from 'react';
import {
  Chart,
  LinearScale,
  CategoryScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js';
import {
  DEFAULT_MODEL_CONFIG,
  PREVIEW_LABELS,
  PREVIEW_SCORES,
} from '../data/shmData';
import { COMMON_GRID, COMMON_TICK, thresholdPlugin } from '../lib/chartPlugins';
import type { ModelConfig } from '../types/shm';

Chart.register(
  LinearScale,
  CategoryScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
);

interface ModelConfigViewProps {
  config: ModelConfig;
  onSaveConfig: (next: ModelConfig) => void;
  onOpenParity: () => void;
}

export function ModelConfigView({
  config,
  onSaveConfig,
  onOpenParity,
}: ModelConfigViewProps) {
  const [draft, setDraft] = useState<ModelConfig>(config);
  const [savedNotice, setSavedNotice] = useState(false);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const chartRef = useRef<Chart<'line'> | null>(null);

  useEffect(() => {
    setDraft(config);
  }, [config]);

  const farVal =
    draft.k === 1 || draft.tau < 0.9
      ? draft.k === 1 && draft.tau < 0.9
        ? '1,28%'
        : '0,38%'
      : '0,00%';
  const latSec = draft.k.toFixed(1).replace('.', ',');
  const redTime = (45 + draft.k).toFixed(1).replace('.', ',');

  useEffect(() => {
    if (!canvasRef.current) return;
    const chart = new Chart(canvasRef.current, {
      type: 'line',
      data: {
        labels: PREVIEW_LABELS,
        datasets: [
          {
            label: 'OCSVM norm_score',
            data: PREVIEW_SCORES,
            borderColor: '#001B44',
            borderWidth: 2,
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
          legend: { display: false },
          thresholdLine: {
            yValue: draft.tau,
            label: `Ngưỡng τ = ${draft.tau.toFixed(2)}`,
          },
        } as Record<string, unknown>,
        scales: {
          x: { grid: { display: false }, ticks: COMMON_TICK },
          y: { grid: COMMON_GRID, ticks: COMMON_TICK, min: 0, max: 3.0 },
        },
      },
      plugins: [thresholdPlugin],
    });

    chartRef.current = chart;
    return () => {
      chart.destroy();
      chartRef.current = null;
    };
    // Only mount once; threshold updates happen in the next effect
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const plugins = chart.options.plugins as Record<
      string,
      Record<string, unknown>
    >;
    if (plugins?.thresholdLine) {
      plugins.thresholdLine.yValue = draft.tau;
      plugins.thresholdLine.label = `Ngưỡng τ = ${draft.tau.toFixed(2)}`;
    }
    chart.update('none');
  }, [draft.tau]);

  const handleKChange = (nextK: number) => {
    setDraft((prev) => ({
      ...prev,
      k: nextK,
      m: nextK > prev.m ? nextK : prev.m,
    }));
  };

  const handleMChange = (nextM: number) => {
    setDraft((prev) => ({
      ...prev,
      m: Math.max(nextM, prev.k),
    }));
  };

  const handleReset = () => {
    setDraft(DEFAULT_MODEL_CONFIG);
  };

  const handleSave = () => {
    onSaveConfig(draft);
    setSavedNotice(true);
    window.setTimeout(() => setSavedNotice(false), 3500);
  };

  return (
    <div className="flex-1 flex flex-col">
      {/* Control & Save Strip */}
      <section className="bg-surface-subtle border-b border-border-default px-md py-sm flex flex-wrap items-center justify-between gap-sm">
        <div className="flex flex-wrap items-center gap-sm">
          <label
            htmlFor="cfg-artifact"
            className="font-label text-label-sm text-ink-secondary"
          >
            Tập đặc trưng:
          </label>
          <select
            id="cfg-artifact"
            value={draft.artifact}
            onChange={(e) =>
              setDraft((prev) => ({
                ...prev,
                artifact: e.target.value as 'bridge_60' | 'wtg3_dyn17',
              }))
            }
            className="font-body text-body-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
          >
            <option value="bridge_60">
              traffic_invariant_no_redundant (60 đặc trưng · Cầu 540 m)
            </option>
            <option value="wtg3_dyn17">
              dyn17 (17 đặc trưng · MEMS WTG3 ADXL355)
            </option>
          </select>

          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-surface text-ink-primary border border-border-default hover:bg-surface-subtle focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Khôi phục mặc định GĐ4–GĐ5
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-sm">
          {savedNotice && (
            <span className="font-mono text-mono-sm text-status-green bg-status-green-bg border border-status-green px-sm py-xs rounded-sm">
              Đã áp dụng cấu hình tham số mới
            </span>
          )}
          <button
            type="button"
            onClick={onOpenParity}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-surface text-ink-primary border border-border-default hover:bg-surface-subtle focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Kiểm tra Parity →
          </button>
          <button
            type="button"
            onClick={handleSave}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-primary text-on-primary hover:bg-primary-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong transition-colors duration-100 font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Lưu &amp; Áp dụng tham số
          </button>
        </div>
      </section>

      {/* Main Content Grid (60% / 40%) */}
      <div className="flex-1 p-md grid grid-cols-1 lg:grid-cols-[6fr_4fr] gap-md">
        {/* Left Column: 3 Configuration Cards */}
        <div className="flex flex-col gap-md">
          {/* Card 1: OCSVM */}
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
            <header className="flex items-center justify-between gap-sm border-b border-border-default pb-xs">
              <h2 className="font-title text-panel-title text-ink-primary">
                1. One-Class SVM (OCSVM) — Mô hình phát hiện chính
              </h2>
              <span className="font-mono text-mono-sm text-primary whitespace-nowrap">
                RBF Kernel
              </span>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-md pt-xs">
              <div className="flex flex-col gap-xs">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="ocsvm-nu"
                    className="font-label text-label-sm text-ink-secondary"
                  >
                    Tham số nu (ν)
                  </label>
                  <span className="font-mono text-mono-sm text-ink-primary tabular-nums">
                    {draft.nu.toFixed(3)}
                  </span>
                </div>
                <input
                  id="ocsvm-nu"
                  type="range"
                  min={0.005}
                  max={0.05}
                  step={0.005}
                  value={draft.nu}
                  onChange={(e) =>
                    setDraft((prev) => ({
                      ...prev,
                      nu: parseFloat(e.target.value),
                    }))
                  }
                  className="w-full accent-primary cursor-pointer"
                />
                <span className="font-body text-body-sm text-ink-muted">
                  Tỷ lệ biên ngoại lai huấn luyện
                </span>
              </div>

              <div className="flex flex-col gap-xs">
                <label
                  htmlFor="ocsvm-gamma"
                  className="font-label text-label-sm text-ink-secondary"
                >
                  Hệ số gamma (γ)
                </label>
                <select
                  id="ocsvm-gamma"
                  value={draft.gamma}
                  onChange={(e) =>
                    setDraft((prev) => ({
                      ...prev,
                      gamma: e.target.value as 'scale' | 'auto' | '0.05',
                    }))
                  }
                  className="font-mono text-mono-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <option value="scale">scale (1 / (n_features · Var))</option>
                  <option value="auto">auto (1 / n_features)</option>
                  <option value="0.05">0.05 (cố định)</option>
                </select>
                <span className="font-body text-body-sm text-ink-muted">
                  Độ rộng nhân RBF
                </span>
              </div>

              <div className="flex flex-col gap-xs">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="tau-mult"
                    className="font-label text-label-sm text-ink-secondary"
                  >
                    Ngưỡng chuẩn hóa τ
                  </label>
                  <span className="font-mono text-mono-sm text-status-red tabular-nums">
                    {draft.tau.toFixed(2).replace('.', ',')}x
                  </span>
                </div>
                <input
                  id="tau-mult"
                  type="range"
                  min={0.8}
                  max={1.5}
                  step={0.05}
                  value={draft.tau}
                  onChange={(e) =>
                    setDraft((prev) => ({
                      ...prev,
                      tau: parseFloat(e.target.value),
                    }))
                  }
                  className="w-full accent-primary cursor-pointer"
                />
                <span className="font-body text-body-sm text-ink-muted">
                  Hiệu chuẩn trên phân vị p99
                </span>
              </div>
            </div>
          </article>

          {/* Card 2: PCA */}
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
            <header className="flex items-center justify-between gap-sm border-b border-border-default pb-xs">
              <h2 className="font-title text-panel-title text-ink-primary">
                2. Phân tích thành phần chính (PCA Phi &amp; SPE Q) — Đối chiếu
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted whitespace-nowrap">
                Phụ trợ chẩn đoán
              </span>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-md pt-xs items-start">
              <div className="flex flex-col gap-xs">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="pca-var"
                    className="font-label text-label-sm text-ink-secondary"
                  >
                    Phương sai giữ lại
                  </label>
                  <span className="font-mono text-mono-sm text-ink-primary tabular-nums">
                    {draft.pcaVar}%
                  </span>
                </div>
                <input
                  id="pca-var"
                  type="range"
                  min={85}
                  max={99}
                  step={1}
                  value={draft.pcaVar}
                  onChange={(e) =>
                    setDraft((prev) => ({
                      ...prev,
                      pcaVar: parseInt(e.target.value, 10),
                    }))
                  }
                  className="w-full accent-primary cursor-pointer"
                />
                <span className="font-body text-body-sm text-ink-muted">
                  Số chiều không gian con chuẩn
                </span>
              </div>

              <div className="flex flex-col gap-xs">
                <label
                  htmlFor="pca-quantile"
                  className="font-label text-label-sm text-ink-secondary"
                >
                  Mốc phân vị hiệu chuẩn
                </label>
                <select
                  id="pca-quantile"
                  value={draft.pcaQuantile}
                  onChange={(e) =>
                    setDraft((prev) => ({
                      ...prev,
                      pcaQuantile: e.target.value as 'p99' | 'p95',
                    }))
                  }
                  className="font-mono text-mono-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <option value="p99">p99 (Khuyến nghị GĐ4)</option>
                  <option value="p95">p95 (Nhạy cao hơn)</option>
                </select>
                <span className="font-body text-body-sm text-ink-muted">
                  Khóa phân vị tập normal_val
                </span>
              </div>

              <div className="flex flex-col gap-xs pt-md">
                <label className="inline-flex items-center gap-xs cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={draft.pcaLogDefault}
                    onChange={(e) =>
                      setDraft((prev) => ({
                        ...prev,
                        pcaLogDefault: e.target.checked,
                      }))
                    }
                    className="rounded-sm border-border-strong text-primary focus:ring-border-strong"
                  />
                  <span className="font-label text-label-sm text-ink-primary">
                    Mặc định bật thang log cho PCA Phi
                  </span>
                </label>
                <span className="font-body text-body-sm text-ink-muted">
                  Tránh ép bẹp đường OCSVM khi đứt dây
                </span>
              </div>
            </div>
          </article>

          {/* Card 3: StreamAlarmFilter(k, m) */}
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm flex-1">
            <header className="flex items-center justify-between gap-sm border-b border-border-default pb-xs">
              <h2 className="font-title text-panel-title text-ink-primary">
                3. Bộ lọc cảnh báo luồng StreamAlarmFilter(k, m) &amp; Cửa sổ
                trích xuất
              </h2>
              <span className="font-mono text-mono-sm text-primary tabular-nums whitespace-nowrap">
                k/m = {draft.k}/{draft.m}
              </span>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-md pt-xs">
              <div className="flex flex-col gap-xs">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="filter-k"
                    className="font-label text-label-sm text-ink-secondary"
                  >
                    Ngưỡng kích hoạt k
                  </label>
                  <span className="font-mono text-mono-sm text-ink-primary tabular-nums">
                    {draft.k}
                  </span>
                </div>
                <input
                  id="filter-k"
                  type="range"
                  min={1}
                  max={5}
                  step={1}
                  value={draft.k}
                  onChange={(e) => handleKChange(parseInt(e.target.value, 10))}
                  className="w-full accent-primary cursor-pointer"
                />
                <span className="font-body text-body-sm text-ink-muted">
                  Số cửa sổ vượt τ để bật RED
                </span>
              </div>

              <div className="flex flex-col gap-xs">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="filter-m"
                    className="font-label text-label-sm text-ink-secondary"
                  >
                    Cửa sổ trượt m
                  </label>
                  <span className="font-mono text-mono-sm text-ink-primary tabular-nums">
                    {draft.m}
                  </span>
                </div>
                <input
                  id="filter-m"
                  type="range"
                  min={2}
                  max={7}
                  step={1}
                  value={draft.m}
                  onChange={(e) => handleMChange(parseInt(e.target.value, 10))}
                  className="w-full accent-primary cursor-pointer"
                />
                <span className="font-body text-body-sm text-ink-muted">
                  Độ dài hàng đợi lịch sử gần nhất
                </span>
              </div>

              <div className="flex flex-col gap-xs">
                <span className="font-label text-label-sm text-ink-secondary">
                  Cửa sổ tín hiệu (W / step)
                </span>
                <div className="font-mono text-mono-sm text-ink-primary bg-surface-subtle border border-border-default rounded-sm px-sm py-xs tabular-nums">
                  W = 30 s (3.000 mẫu) · 1,0 s
                </div>
                <label className="inline-flex items-center gap-xs cursor-pointer select-none pt-xs">
                  <input
                    type="checkbox"
                    checked={draft.autoReset}
                    onChange={(e) =>
                      setDraft((prev) => ({
                        ...prev,
                        autoReset: e.target.checked,
                      }))
                    }
                    className="rounded-sm border-border-strong text-primary focus:ring-border-strong"
                  />
                  <span className="font-label text-label-sm text-ink-primary">
                    Tự reset() khi đổi filename WTG3
                  </span>
                </label>
              </div>
            </div>
          </article>
        </div>

        {/* Right Column: Live Impact Preview */}
        <div className="flex flex-col gap-md">
          <div className="grid grid-cols-2 gap-md">
            <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
              <div className="flex items-center justify-between gap-sm">
                <h3 className="font-label text-label-sm text-ink-secondary">
                  FAR Holdout dự kiến
                </h3>
                <span className="font-mono text-mono-sm text-ink-muted whitespace-nowrap">
                  778 cửa sổ
                </span>
              </div>
              <div className="flex items-baseline gap-sm">
                <span
                  className={`font-metric text-metric-lg tabular-nums ${
                    farVal === '0,00%'
                      ? 'text-status-green'
                      : 'text-status-yellow'
                  }`}
                >
                  {farVal}
                </span>
                <span className="font-mono text-mono-sm text-ink-muted">
                  {farVal === '0,00%' ? 'Đạt chuẩn GĐ5' : 'Nguy cơ nhiễu xe nặng'}
                </span>
              </div>
            </article>

            <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
              <div className="flex items-center justify-between gap-sm">
                <h3 className="font-label text-label-sm text-ink-secondary">
                  Độ trễ TRANS_D3_CUT
                </h3>
                <span className="font-mono text-mono-sm text-ink-muted whitespace-nowrap">
                  Đứt dây 4030
                </span>
              </div>
              <div className="flex items-baseline gap-sm">
                <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                  {latSec} s
                </span>
                <span className="font-mono text-mono-sm text-ink-muted tabular-nums">
                  Khớp t = {redTime} s
                </span>
              </div>
            </article>
          </div>

          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm flex-1">
            <header className="flex items-center justify-between gap-sm">
              <h2 className="font-title text-panel-title text-ink-primary">
                Mô phỏng điểm chuyển trạng thái (TRANS_BASE_TO_D3_CUT)
              </h2>
              <span className="font-mono text-mono-sm text-status-red tabular-nums whitespace-nowrap">
                RED @ {redTime} s
              </span>
            </header>

            <div className="relative flex-1 min-h-[240px] overflow-hidden">
              <div className="absolute inset-0">
                <canvas ref={canvasRef} />
              </div>
            </div>

            <div className="bg-surface-subtle border border-border-default rounded-sm p-sm">
              <p className="font-body text-body-sm text-ink-secondary">
                Với cấu hình <strong>k/m = {draft.k}/{draft.m}</strong> và ngưỡng{' '}
                <strong>τ = {draft.tau.toFixed(2).replace('.', ',')}x</strong>, tỷ
                lệ báo động giả Holdout dự kiến là <strong>{farVal}</strong> và
                cảnh báo đỏ kích hoạt sau <strong>{latSec} s</strong> kể từ mốc
                đứt dây 45,0 s.
              </p>
            </div>
          </article>
        </div>
      </div>
    </div>
  );
}
