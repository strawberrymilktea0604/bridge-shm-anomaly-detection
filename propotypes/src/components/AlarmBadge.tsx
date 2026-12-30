import type { AlarmStatus } from '../types/shm';

interface AlarmBadgeProps {
  status: AlarmStatus;
  hits?: number;
  m?: number;
  compact?: boolean;
}

export function AlarmBadge({
  status,
  hits = 0,
  m = 3,
  compact = false,
}: AlarmBadgeProps) {
  const styles =
    status === 'RED'
      ? {
          wrap: 'bg-status-red-bg text-on-status-red-bg border-status-red',
          dot: 'bg-status-red',
          label: compact ? 'CẢNH BÁO ĐỎ' : `CẢNH BÁO ĐỎ (${hits}/${m})`,
        }
      : status === 'YELLOW'
        ? {
            wrap: 'bg-status-yellow-bg text-on-status-yellow-bg border-status-yellow',
            dot: 'bg-status-yellow',
            label: compact ? 'THEO DÕI' : `THEO DÕI (${hits}/${m})`,
          }
        : {
            wrap: 'bg-status-green-bg text-on-status-green-bg border-status-green',
            dot: 'bg-status-green',
            label: 'BÌNH THƯỜNG',
          };

  return (
    <span
      role="status"
      className={`inline-flex items-center gap-sm border rounded-sm whitespace-nowrap shrink-0 ${
        compact ? 'px-sm py-xs text-label-sm' : 'px-md py-xs text-badge-status'
      } ${styles.wrap}`}
    >
      <span
        className={`w-2 h-2 rounded-full shrink-0 ${styles.dot}`}
        aria-hidden="true"
      />
      <span className="font-badge uppercase leading-none">{styles.label}</span>
    </span>
  );
}
