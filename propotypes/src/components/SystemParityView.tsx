import { useState } from 'react';
import { PARITY_TESTS } from '../data/shmData';
import type { ParityTestItem, TransportMode } from '../types/shm';

interface SystemParityViewProps {
  transport: TransportMode;
  onChangeTransport: (mode: TransportMode) => void;
}

export function SystemParityView({
  transport,
  onChangeTransport,
}: SystemParityViewProps) {
  const [tests, setTests] = useState<ParityTestItem[]>(PARITY_TESTS);
  const [isRunningParity, setIsRunningParity] = useState(false);
  const [pingMs, setPingMs] = useState(2);
  const [cpuLatency, setCpuLatency] = useState('0,31 ms');

  const isLocal = transport === 'local';

  const handleCheckHealth = () => {
    setPingMs(Math.floor(1 + Math.random() * 3));
    setCpuLatency(
      `${(0.28 + Math.random() * 0.08).toFixed(2).replace('.', ',')} ms`,
    );
  };

  const handleRunParity = () => {
    if (isRunningParity) return;
    setIsRunningParity(true);
    setTests(
      PARITY_TESTS.map((t) => ({
        ...t,
        status: 'RUN',
        time: '...',
      })),
    );

    PARITY_TESTS.forEach((orig, idx) => {
      window.setTimeout(() => {
        setTests((prev) =>
          prev.map((item, i) => (i === idx ? { ...orig } : item)),
        );
        if (idx === PARITY_TESTS.length - 1) {
          setIsRunningParity(false);
        }
      }, (idx + 1) * 180);
    });
  };

  return (
    <div className="flex-1 flex flex-col">
      {/* Control & Diagnostics Strip */}
      <section className="bg-surface-subtle border-b border-border-default px-md py-sm flex flex-wrap items-center justify-between gap-sm">
        <div className="flex flex-wrap items-center gap-sm">
          <span className="font-label text-label-sm text-ink-secondary">
            Chế độ truyền tải IoT:
          </span>
          <div
            className="inline-flex items-center border border-border-default rounded-sm overflow-hidden bg-surface"
            role="group"
            aria-label="Chế độ truyền tải IoT"
          >
            <button
              type="button"
              aria-pressed={isLocal}
              onClick={() => onChangeTransport('local')}
              className={`px-sm py-xs font-mono text-mono-sm whitespace-nowrap shrink-0 ${
                isLocal
                  ? 'bg-primary text-on-primary'
                  : 'bg-surface text-ink-primary hover:bg-surface-subtle'
              }`}
            >
              local (asyncio.Queue)
            </button>
            <button
              type="button"
              aria-pressed={!isLocal}
              onClick={() => onChangeTransport('mqtt')}
              className={`px-sm py-xs font-mono text-mono-sm whitespace-nowrap shrink-0 ${
                !isLocal
                  ? 'bg-primary text-on-primary'
                  : 'bg-surface text-ink-primary hover:bg-surface-subtle'
              }`}
            >
              mqtt (Mosquitto)
            </button>
          </div>

          <span className="font-mono text-mono-sm text-ink-muted tabular-nums">
            {isLocal
              ? 'In-process Queue · 0% mất gói'
              : 'mqtt://localhost:1883 · timeout 2,0 s'}
          </span>

          <button
            type="button"
            onClick={handleCheckHealth}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-surface text-ink-primary border border-border-default hover:bg-surface-subtle focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Kiểm tra /api/health
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-sm">
          <span
            role="status"
            className={`inline-flex items-center gap-sm px-md py-xs rounded-sm border whitespace-nowrap shrink-0 ${
              isRunningParity
                ? 'bg-status-yellow-bg text-on-status-yellow-bg border-status-yellow'
                : 'bg-status-green-bg text-on-status-green-bg border-status-green'
            }`}
          >
            <span
              className={`w-2 h-2 rounded-full shrink-0 ${
                isRunningParity ? 'bg-status-yellow' : 'bg-status-green'
              }`}
              aria-hidden="true"
            />
            <span className="font-badge text-badge-status uppercase leading-none">
              {isRunningParity
                ? 'ĐANG CHẠY PYTEST...'
                : 'PARITY GĐ5: 4/4 PASS'}
            </span>
          </span>

          <button
            type="button"
            disabled={isRunningParity}
            onClick={handleRunParity}
            className="inline-flex items-center justify-center px-md py-xs rounded-sm bg-primary text-on-primary hover:bg-primary-hover disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong transition-colors duration-100 font-label text-label-sm whitespace-nowrap shrink-0"
          >
            Chạy lại pytest Parity GĐ5
          </button>
        </div>
      </section>

      <div className="flex-1 p-md flex flex-col gap-md">
        {/* Row 1: 4 System Health Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-md">
          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Truyền tải IoT
              </h2>
              <span className="font-mono text-mono-sm text-status-green whitespace-nowrap">
                ONLINE
              </span>
            </div>
            <div className="flex items-baseline gap-sm">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                {transport}
              </span>
              <span className="font-mono text-mono-sm text-ink-muted tabular-nums">
                {isLocal ? '10 Hz · 10 mẫu/gói' : 'Mosquitto · QoS 0'}
              </span>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Môi trường Python &amp; AI
              </h2>
              <span className="font-mono text-mono-sm text-status-green whitespace-nowrap">
                KHỚP GĐ4
              </span>
            </div>
            <div className="flex items-baseline gap-sm">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                sklearn 1.5.2
              </span>
              <span className="font-mono text-mono-sm text-ink-muted tabular-nums">
                numpy 1.26.4
              </span>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Artifact &amp; Dữ liệu GĐ5
              </h2>
              <span className="font-mono text-mono-sm text-status-green whitespace-nowrap">
                SẴN SÀNG
              </span>
            </div>
            <div className="flex items-baseline gap-sm">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                2 / 2 nhánh
              </span>
              <span className="font-mono text-mono-sm text-ink-muted">
                0% train-serve skew
              </span>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md px-md py-sm flex flex-col justify-between gap-xs">
            <div className="flex items-center justify-between gap-sm">
              <h2 className="font-label text-label-sm text-ink-secondary">
                Hiệu năng CPU suy luận
              </h2>
              <span className="font-mono text-mono-sm text-status-green whitespace-nowrap">
                &lt; 50 ms
              </span>
            </div>
            <div className="flex items-baseline gap-sm">
              <span className="font-metric text-metric-lg text-ink-primary tabular-nums">
                {cpuLatency}
              </span>
              <span className="font-mono text-mono-sm text-ink-muted">
                3 mô hình / cửa sổ
              </span>
            </div>
          </article>
        </div>

        {/* Row 2: Left Parity Tests (60%) + Right Endpoints (40%) */}
        <div className="grid grid-cols-1 lg:grid-cols-[6fr_4fr] gap-md flex-1">
          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
            <header className="flex flex-wrap items-center justify-between gap-sm">
              <h2 className="font-title text-panel-title text-ink-primary">
                Kiểm thử nghiệm thu đối chiếu GĐ5 (pytest
                tests/test_parity_gd5.py)
              </h2>
              <span className="font-mono text-mono-sm text-ink-muted tabular-nums whitespace-nowrap">
                Tổng thời gian: 55,5 ms
              </span>
            </header>

            <div className="flex-1 overflow-auto border border-border-default rounded-sm bg-surface">
              <table className="w-full text-left border-collapse">
                <thead className="bg-surface-subtle border-b border-border-default">
                  <tr>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[220px]"
                    >
                      Ca kiểm thử
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[84px]"
                    >
                      Kết quả
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[80px]"
                    >
                      Thời gian
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary"
                    >
                      Khẳng định đối chiếu CSV GĐ5
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-default">
                  {tests.map((r) => {
                    const badgeCls =
                      r.status === 'PASS'
                        ? 'bg-status-green-bg text-on-status-green-bg'
                        : 'bg-status-yellow-bg text-on-status-yellow-bg';
                    return (
                      <tr key={r.name}>
                        <td className="py-xs px-sm font-mono text-mono-sm text-ink-primary whitespace-nowrap">
                          {r.name}
                        </td>
                        <td className="py-xs px-sm">
                          <span
                            className={`inline-block px-xs py-0.5 rounded-sm font-badge text-label-sm uppercase whitespace-nowrap ${badgeCls}`}
                          >
                            {r.status}
                          </span>
                        </td>
                        <td className="py-xs px-sm font-mono text-mono-sm text-ink-primary tabular-nums whitespace-nowrap">
                          {r.time}
                        </td>
                        <td className="py-xs px-sm font-body text-body-sm text-ink-secondary">
                          {r.desc}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </article>

          <article className="bg-surface border border-border-default rounded-md p-md flex flex-col gap-sm">
            <header className="flex items-center justify-between gap-sm border-b border-border-default pb-xs">
              <h2 className="font-title text-panel-title text-ink-primary">
                Giao diện API, WebSocket &amp; Lõi GĐ3–GĐ4
              </h2>
              <span className="font-mono text-mono-sm text-status-green tabular-nums whitespace-nowrap">
                200 OK · {pingMs} ms
              </span>
            </header>

            <div className="border border-border-default rounded-sm overflow-hidden">
              <table className="w-full text-left border-collapse">
                <thead className="bg-surface-subtle border-b border-border-default">
                  <tr>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary"
                    >
                      Endpoint
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[96px]"
                    >
                      Giao thức
                    </th>
                    <th
                      scope="col"
                      className="py-xs px-sm font-label text-label-sm text-ink-secondary w-[88px]"
                    >
                      Trạng thái
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-default bg-surface">
                  {[
                    { ep: '/api/health', proto: 'HTTP GET', status: 'READY' },
                    { ep: '/api/control', proto: 'HTTP POST', status: 'READY' },
                    { ep: '/ws/bridge', proto: 'WebSocket', status: 'OPEN' },
                    { ep: '/ws/wtg3', proto: 'WebSocket', status: 'OPEN' },
                  ].map((row) => (
                    <tr key={row.ep}>
                      <td className="py-xs px-sm font-mono text-mono-sm text-ink-primary">
                        {row.ep}
                      </td>
                      <td className="py-xs px-sm font-mono text-mono-sm text-ink-secondary">
                        {row.proto}
                      </td>
                      <td className="py-xs px-sm">
                        <span className="inline-block px-xs py-0.5 rounded-sm bg-status-green-bg text-on-status-green-bg font-badge text-label-sm uppercase">
                          {row.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="bg-surface-subtle border border-border-default rounded-sm p-sm flex flex-col gap-xs flex-1 justify-center">
              <div className="font-label text-label-sm text-ink-primary">
                Liên kết lõi xử lý trực tiếp (0% train–serve skew)
              </div>
              <ul className="font-mono text-mono-sm text-ink-secondary space-y-0.5">
                <li>• GĐ3: 03_XuLyTinHieu_DacTrung/signal_features.py</li>
                <li>
                  • GĐ4: 04_MoHinh_PhatHienBatThuong/inference.py &amp;
                  calibration.py
                </li>
                <li>
                  • GĐ5: e1_window_scores.csv (2.350 dòng) ·
                  transition_latency.csv
                </li>
              </ul>
            </div>
          </article>
        </div>
      </div>
    </div>
  );
}
