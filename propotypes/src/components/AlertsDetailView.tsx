import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Chart,
  LinearScale,
  CategoryScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js';
import { AlarmBadge } from './AlarmBadge';
import { COMMON_GRID, COMMON_TICK, thresholdPlugin } from '../lib/chartPlugins';
import type { IncidentRecord, ModelConfig } from '../types/shm';

Chart.register(
  LinearScale,
  CategoryScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
);

interface AlertsDetailViewProps {
  incidents: IncidentRecord[];
  config: ModelConfig;
  onOpenConfig: () => void;
}

export function AlertsDetailView({
  incidents,
  config,
  onOpenConfig,
}: AlertsDetailViewProps) {
  const [rangeFilter, setRangeFilter] = useState<'all' | '24h' | '7d' | '30d'>(
    'all',
  );
  const [severityFilter, setSeverityFilter] = useState<'ALL' | 'RED' | 'YELLOW'>(
    'ALL',
  );
  const [sourceFilter, setSourceFilter] = useState<'ALL' | 'BRIDGE' | 'WTG3'>(
    'ALL',
  );
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedId, setSelectedId] = useState<string>(
    incidents[0]?.id ?? 'INC-2026-047',
  );
  const [exportMessage, setExportMessage] = useState<string | null>(null);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const chartRef = useRef<Chart<'line'> | null>(null);

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return incidents.filter((item) => {
      if (rangeFilter === '24h' && item.range !== '24h') return false;
      if (rangeFilter === '7d' && item.range === '30d') return false;
      if (severityFilter !== 'ALL' && item.status !== severityFilter) {
        return false;
      }
      if (sourceFilter !== 'ALL' && item.source !== sourceFilter) return false;
      if (
        q &&
        !`${item.channel} ${item.title} ${item.desc}`.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [incidents, rangeFilter, severityFilter, sourceFilter, searchQuery]);

  const selectedIncident =
    incidents.find((i) => i.id === selectedId) ?? filtered[0] ?? incidents[0];

  const redTotal = incidents.filter((i) => i.status === 'RED').length;
  const redBridge = incidents.filter(
    (i) => i.status === 'RED' && i.source === 'BRIDGE',
  ).length;
  const redWtg3 = incidents.filter(
    (i) => i.status === 'RED' && i.source === 'WTG3',
  ).length;
  const yellowTotal = incidents.filter((i) => i.status === 'YELLOW').length;

  useEffect(() => {
    if (!canvasRef.current) return;
    const chart = new Chart(canvasRef.current, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'norm_p99',
            data: [],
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
          thresholdLine: { yValue: config.tau },
        } as Record<string, unknown>,
        scales: {
          x: { grid: { display: false }, ticks: COMMON_TICK },
          y: { grid: COMMON_GRID, ticks: COMMON_TICK, min: 0 },
        },
      },
      plugins: [thresholdPlugin],
    });

    chartRef.current = chart;
    return () => {
      chart.destroy();
      chartRef.current = null;
    };
  }, [config.tau]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart || !selectedIncident) return;
    chart.data.labels = selectedIncident.labels;
    chart.data.datasets[0].data = selectedIncident.series;
    const plugins = chart.options.plugins as Record<
      string,
      Record<string, unknown>
    >;
    if (plugins?.thresholdLine) {
      plugins.thresholdLine.yValue = config.tau;
    }
    chart.update('none');
  }, [selectedIncident, config.tau]);

  const handleExportCsv = () => {
    const header = [
      'MaSuKien',
      'ThoiDiem',
      'Nguon',
      'TrangThai',
      'Kenh',
      'norm_p99',
      'TanSo',
      'BoLoc',
      'PCA_Phi',
      'MoTa',
    ];
    const escapeCell = (val: string) => `"${val.replace(/"/g, '""')}"`;
    const rows = filtered.map((r) =>
      [
        r.id,
        r.time,
        r.sourceLabel,
        r.status,
        r.channel,
        r.score,
        r.freq,
        r.km,
        r.pca,
        r.desc,
      ]
        .map(escapeCell)
        .join(','),
    );
    const csvContent = `\uFEFF${[header.join(','), ...rows].join('\n')}`;
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'bao_cao_su_co_shm.csv';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);

    setExportMessage(`Đã lập biên bản sự cố kết cấu (${filtered.length} bản ghi)`);
    window.setTimeout(() => setExportMessage(null), 3500);
  };

  return (
    <div className="flex-1 flex flex-col">
      {/* Filter & Report Export Strip */}
      <section className="bg-surface-subtle border-b border-border-default px-md py-sm flex flex-wrap items-center justify-between gap-sm">
        <div className="flex flex-wrap items-center gap-sm">
          <label
            htmlFor="filter-range"
            className="font-label text-label-sm text-ink-secondary"
          >
            Khoảng thời gian:
          </label>
          <select
            id="filter-range"
            value={rangeFilter}
            onChange={(e) =>
              setRangeFilter(e.target.value as 'all' | '24h' | '7d' | '30d')
            }
            className="font-body text-body-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
          >
            <option value="all">Toàn bộ phiên (GĐ5)</option>
            <option value="24h">24 giờ gần nhất</option>
            <option value="7d">7 ngày qua</option>
            <option value="30d">30 ngày qua</option>
          </select>

          <label
            htmlFor="filter-severity"
            className="font-label text-label-sm text-ink-secondary"
          >
            Mức độ:
          </label>
          <select
            id="filter-severity"
            value={severityFilter}
            onChange={(e) =>
              setSeverityFilter(e.target.value as 'ALL' | 'RED' | 'YELLOW')
            }
            className="font-body text-body-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
          >
            <option value="ALL">Tất cả mức độ</option>
            <option value="RED">CẢNH BÁO ĐỎ (RED)</option>
            <option value="YELLOW">THEO DÕI (YELLOW)</option>
          </select>

          <label
            htmlFor="filter-source"
            className="font-label text-label-sm text-ink-secondary"
          >
            Nguồn:
          </label>
          <select
            id="filter-source"
            value={sourceFilter}
            onChange={(e) =>
              setSourceFilter(e.target.value as 'ALL' | 'BRIDGE' | 'WTG3')
            }
            className="font-body text-body-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
          >
            <option value="ALL">Tất cả nhánh</option>
            <option value="BRIDGE">Cầu dây văng 540 m</option>
            <option value="WTG3">MEMS thực địa WTG3</option>
          </select>

          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Tìm mã dây / cảm biến..."
            aria-label="Tìm mã dây hoặc cảm biến"
            className="font-body text-body-sm bg-surface text-ink-primary border border-border-default rounded-sm px-sm py-xs w-48 focus:outline-none focus:border-border-strong focus-visible:ring-2 focus-visible:ring-primary"
          />
        </div>

        <div className="flex flex-wrap items-center gap-sm">
          {exportMessage && (
            <span className="font-mono text-mono-sm text-status-green bg-status-green-bg border border-status-green px-sm py-xs rounded-sm">
              {exportMessage}
            </span>
          )}
          <button
            type="button"
            onClick={onOpenConfig}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-surface text-ink-primary border border-border-default hover:bg-surface-subtle focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Điều chỉnh ngưỡng →
          </button>
          <button
            type="button"
            onClick={handleExportCsv}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-primary text-on-primary hover:bg-primary-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong transition-colors duration-100 font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Xuất báo cáo sự cố
          </button>
        </div>
      </section>

      {/* Main Content */}
      <div className="flex-1 p-md flex flex-col gap-md">
        {/* 4 Summary Metric Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-md">
          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Tổng cảnh báo ĐỎ
              </h2>
              <span className="font-mono text-mono-sm text-status-red whitespace-nowrap">
                k/m ≥ {config.k}/{config.m}
              </span>
            </div>
            <div className="flex items-baseline gap-sm">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                {redTotal}
              </span>
              <span className="font-mono text-mono-sm text-ink-muted tabular-nums">
                Cầu 540 m: {redBridge} · WTG3: {redWtg3}
              </span>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Sự kiện THEO DÕI
              </h2>
              <span className="font-mono text-mono-sm text-status-yellow whitespace-nowrap">
                1/{config.m} cửa sổ
              </span>
            </div>
            <div className="flex items-baseline gap-sm">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                {yellowTotal}
              </span>
              <span className="font-mono text-mono-sm text-ink-muted tabular-nums">
                Lọc nhiễu tức thời
              </span>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Độ trễ phát hiện TB
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted whitespace-nowrap">
                TRANS_D3_CUT
              </span>
            </div>
            <div className="flex items-baseline gap-sm">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                {config.k.toFixed(1).replace('.', ',')} s
              </span>
              <span className="font-mono text-mono-sm text-status-green tabular-nums">
                FAR Holdout 0,00%
              </span>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Kênh trọng điểm
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted whitespace-nowrap">
                Tháp T2
              </span>
            </div>
            <div className="flex items-baseline gap-sm">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                at_cab_4030
              </span>
              <span className="font-mono text-mono-sm text-status-red tabular-nums">
                0,620 Hz
              </span>
            </div>
          </article>
        </div>

        {/* Split Grid: Left History Table (60%) + Right Incident Detail (40%) */}
        <div className="grid grid-cols-1 lg:grid-cols-[6fr_4fr] gap-md flex-1">
          {/* Left: Incident History Table */}
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
            <header className="flex items-center justify-between gap-sm">
              <h2 className="font-title text-panel-title text-ink-primary">
                Lịch sử cảnh báo &amp; Nhật ký sự cố kết cấu
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted tabular-nums whitespace-nowrap">
                {filtered.length} bản ghi
              </span>
            </header>

            <div className="flex-1 overflow-auto border border-border-default rounded-sm bg-surface">
              <table className="w-full text-left border-collapse">
                <thead className="bg-surface-subtle border-b border-border-default">
                  <tr>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[96px]"
                    >
                      Thời điểm
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[108px]"
                    >
                      Nguồn
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[96px]"
                    >
                      Trạng thái
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[112px]"
                    >
                      Kênh / Dây
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[84px]"
                    >
                      norm_p99
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary"
                    >
                      Mô tả sự cố
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-default">
                  {filtered.length === 0 ? (
                    <tr>
                      <td
                        colSpan={6}
                        className="py-md px-sm text-center font-body text-body-sm text-ink-muted"
                      >
                        Không có sự cố phù hợp với bộ lọc hiện tại.
                      </td>
                    </tr>
                  ) : (
                    filtered.map((item) => {
                      const isSel = selectedIncident?.id === item.id;
                      const badgeCls =
                        item.status === 'RED'
                          ? 'bg-status-red-bg text-on-status-red-bg'
                          : 'bg-status-yellow-bg text-on-status-yellow-bg';
                      return (
                        <tr
                          key={item.id}
                          aria-selected={isSel}
                          onClick={() => setSelectedId(item.id)}
                          className={`cursor-pointer transition-colors duration-100 ${
                            isSel
                              ? 'bg-surface-subtle'
                              : 'bg-surface hover:bg-surface-subtle'
                          }`}
                        >
                          <td className="py-xs px-sm font-mono text-mono-sm text-ink-primary tabular-nums whitespace-nowrap">
                            {item.time}
                          </td>
                          <td className="py-xs px-sm font-body text-body-sm text-ink-secondary whitespace-nowrap">
                            {item.sourceLabel}
                          </td>
                          <td className="py-xs px-sm">
                            <span
                              className={`inline-block px-xs py-0.5 rounded-sm font-badge text-label-sm uppercase whitespace-nowrap ${badgeCls}`}
                            >
                              {item.status}
                            </span>
                          </td>
                          <td className="py-xs px-sm font-mono text-mono-sm text-ink-primary whitespace-nowrap">
                            {item.channel}
                          </td>
                          <td className="py-xs px-sm font-mono text-mono-sm text-ink-primary tabular-nums whitespace-nowrap">
                            {item.score}
                          </td>
                          <td className="py-xs px-sm font-body text-body-sm text-ink-primary">
                            {item.desc}
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </article>

          {/* Right: Selected Incident Detail Panel */}
          {selectedIncident && (
            <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
              <header className="flex flex-wrap items-start justify-between gap-sm border-b border-border-default pb-sm">
                <div>
                  <h2 className="font-title text-panel-title text-ink-primary">
                    {selectedIncident.title}
                  </h2>
                  <p className="font-mono text-mono-sm text-ink-muted tabular-nums">
                    Mã sự kiện: {selectedIncident.id} · {selectedIncident.time}
                  </p>
                </div>
                <AlarmBadge status={selectedIncident.status} compact />
              </header>

              {/* 4 Telemetry Cells */}
              <div className="grid grid-cols-2 border border-border-default rounded-sm divide-x divide-y divide-border-default bg-surface-subtle">
                <div className="p-sm">
                  <div className="font-label text-label-sm text-ink-secondary">
                    Tần số mục tiêu
                  </div>
                  <div className="font-metric text-metric-lg text-ink-primary tabular-nums">
                    {selectedIncident.freq}
                  </div>
                </div>
                <div className="p-sm">
                  <div className="font-label text-label-sm text-ink-secondary">
                    Độ lệch chuẩn hóa
                  </div>
                  <div
                    className={`font-metric text-metric-lg tabular-nums ${
                      selectedIncident.status === 'RED'
                        ? 'text-status-red'
                        : 'text-status-yellow'
                    }`}
                  >
                    {selectedIncident.score}
                  </div>
                </div>
                <div className="p-sm">
                  <div className="font-label text-label-sm text-ink-secondary">
                    Bộ lọc StreamAlarm
                  </div>
                  <div className="font-mono text-mono-sm text-ink-primary tabular-nums">
                    {selectedIncident.km}
                  </div>
                </div>
                <div className="p-sm">
                  <div className="font-label text-label-sm text-ink-secondary">
                    PCA Phi (đối chiếu)
                  </div>
                  <div className="font-mono text-mono-sm text-ink-primary tabular-nums">
                    {selectedIncident.pca}
                  </div>
                </div>
              </div>

              {/* Mini Incident Timeline Chart */}
              <div className="flex flex-col gap-xs flex-1 min-h-[190px]">
                <div className="flex items-center justify-between">
                  <span className="font-label text-label-sm text-ink-secondary">
                    Diễn biến norm_p99 quanh thời điểm sự cố
                  </span>
                  <span className="font-mono text-mono-sm text-status-red">
                    τ = {config.tau.toFixed(2).replace('.', ',')}
                  </span>
                </div>
                <div className="relative flex-1 min-h-[180px] border border-border-default rounded-sm bg-surface overflow-hidden">
                  <div className="absolute inset-1">
                    <canvas ref={canvasRef} />
                  </div>
                </div>
              </div>

              {/* Engineering Action Note */}
              <div className="bg-surface-subtle border border-border-default rounded-sm p-sm">
                <div className="font-label text-label-sm text-ink-primary mb-xs">
                  Khuyến nghị kỹ thuật
                </div>
                <p className="font-body text-body-sm text-ink-secondary">
                  {selectedIncident.note}
                </p>
              </div>
            </article>
          )}
        </div>
      </div>
    </div>
  );
}
