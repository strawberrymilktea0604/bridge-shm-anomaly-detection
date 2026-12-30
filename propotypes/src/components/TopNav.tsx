import type { TabId } from '../types/shm';

interface TopNavProps {
  activeTab: TabId;
  onSelectTab: (tab: TabId) => void;
  wsConnected?: boolean;
}

const NAV_ITEMS: Array<{ id: TabId; label: string }> = [
  { id: 'bridge', label: 'Cầu dây văng 540 m (Live)' },
  { id: 'wtg3', label: 'MEMS thực địa WTG3 (Replay)' },
  { id: 'alerts', label: 'Cảnh báo & Nhật ký' },
  { id: 'config', label: 'Cấu hình Tham số' },
  { id: 'parity', label: 'Hệ thống & Parity' },
];

export function TopNav({
  activeTab,
  onSelectTab,
  wsConnected = true,
}: TopNavProps) {
  return (
    <header className="bg-surface border-b border-border-default px-md min-h-[44px] flex items-center justify-between gap-md sticky top-0 z-20">
      <div className="flex items-center gap-sm shrink-0">
        <span
          className="w-2 h-2 rounded-sm bg-primary inline-block shrink-0"
          aria-hidden="true"
        />
        <button
          type="button"
          onClick={() => onSelectTab('bridge')}
          className="font-title text-title-bar text-ink-primary whitespace-nowrap shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong rounded-sm"
        >
          SHM Dashboard · Cầu 540 m &amp; WTG3
        </button>
      </div>

      <nav
        aria-label="Nhánh giám sát SHM"
        className="flex items-center gap-xl overflow-x-auto no-scrollbar min-w-0"
      >
        {NAV_ITEMS.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              onClick={() => onSelectTab(item.id)}
              className={`py-md px-xs border-b-2 font-title text-panel-title whitespace-nowrap shrink-0 transition-colors duration-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong ${
                isActive
                  ? 'border-primary text-primary'
                  : 'border-transparent text-ink-secondary hover:text-ink-primary'
              }`}
            >
              {item.label}
            </button>
          );
        })}
      </nav>

      <div className="hidden sm:flex items-center gap-md shrink-0">
        <button
          type="button"
          onClick={() => onSelectTab('parity')}
          role="status"
          aria-label={wsConnected ? 'WS: Connected' : 'WS: Reconnecting'}
          className="inline-flex items-center gap-xs text-ink-secondary hover:text-ink-primary whitespace-nowrap shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border-strong rounded-sm"
        >
          <span
            className={`w-2 h-2 rounded-full shrink-0 ${
              wsConnected ? 'bg-status-green' : 'bg-status-yellow'
            }`}
            aria-hidden="true"
          />
          <span className="font-mono text-mono-sm tabular-nums">
            {wsConnected ? 'WS: Connected' : 'WS: Standby'}
          </span>
        </button>
      </div>
    </header>
  );
}
