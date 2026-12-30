interface BridgeDiagramProps {
  isAlert: boolean;
}

export function BridgeDiagram({ isAlert }: BridgeDiagramProps) {
  return (
    <div className="w-full flex items-center justify-center bg-surface-subtle border border-border-default rounded-sm px-sm py-xs">
      <svg
        viewBox="0 0 640 210"
        className="w-full h-[185px]"
        role="img"
        aria-label="Sơ đồ mặt đứng cầu dây văng 540 m với 10 điểm cảm biến"
      >
        {/* Ground / Pier baseline */}
        <line
          x1="20"
          y1="168"
          x2="620"
          y2="168"
          stroke="#94A3B8"
          strokeWidth="1"
          strokeDasharray="3 3"
        />
        {/* Left & Right Abutments */}
        <rect
          x="44"
          y="142"
          width="12"
          height="26"
          fill="#DDE3EC"
          stroke="#475569"
          strokeWidth="1"
        />
        <rect
          x="584"
          y="142"
          width="12"
          height="26"
          fill="#DDE3EC"
          stroke="#475569"
          strokeWidth="1"
        />

        {/* Semi-fan stay cables Tower 1 */}
        <g stroke="#94A3B8" strokeWidth="1">
          <line x1="170" y1="46" x2="68" y2="142" />
          <line x1="170" y1="54" x2="96" y2="142" />
          <line x1="170" y1="62" x2="124" y2="142" />
          <line x1="170" y1="54" x2="216" y2="142" />
          <line x1="170" y1="46" x2="246" y2="142" />
          <line x1="170" y1="42" x2="276" y2="142" />
        </g>

        {/* Semi-fan stay cables Tower 2 */}
        <g stroke="#94A3B8" strokeWidth="1">
          <line x1="470" y1="42" x2="364" y2="142" />
          <line x1="470" y1="46" x2="394" y2="142" />
          <line x1="470" y1="54" x2="424" y2="142" />
          <line x1="470" y1="62" x2="516" y2="142" />
          <line x1="470" y1="54" x2="544" y2="142" />
          <line x1="470" y1="46" x2="572" y2="142" />
        </g>

        {/* Highlighted Reference Cable 4020 (T1) */}
        <line
          x1="170"
          y1="42"
          x2="294"
          y2="142"
          stroke="#334155"
          strokeWidth="1.8"
        />
        <text
          x="234"
          y="82"
          fill="#334155"
          fontFamily="JetBrains Mono, monospace"
          fontSize="10.5"
          fontWeight="600"
        >
          4020 (chuẩn)
        </text>

        {/* Highlighted Monitored Cable 4030 (T2) */}
        <line
          x1="470"
          y1="42"
          x2="346"
          y2="142"
          stroke={isAlert ? '#B91C1C' : '#001B44'}
          strokeWidth={isAlert ? '2.5' : '2'}
          strokeDasharray={isAlert ? '5 3' : undefined}
        />
        <text
          x="382"
          y="82"
          fill={isAlert ? '#B91C1C' : '#001B44'}
          fontFamily="JetBrains Mono, monospace"
          fontSize="10.5"
          fontWeight="600"
        >
          4030
        </text>

        {/* Towers T1 & T2 */}
        <rect
          x="165"
          y="34"
          width="10"
          height="134"
          fill="#FFFFFF"
          stroke="#001B44"
          strokeWidth="1.6"
        />
        <rect
          x="465"
          y="34"
          width="10"
          height="134"
          fill="#FFFFFF"
          stroke="#001B44"
          strokeWidth="1.6"
        />
        <text
          x="163"
          y="26"
          fill="#0F172A"
          fontFamily="IBM Plex Sans, sans-serif"
          fontSize="11"
          fontWeight="600"
        >
          T1
        </text>
        <text
          x="463"
          y="26"
          fill="#0F172A"
          fontFamily="IBM Plex Sans, sans-serif"
          fontSize="11"
          fontWeight="600"
        >
          T2
        </text>

        {/* Bridge Deck */}
        <rect
          x="50"
          y="139"
          width="540"
          height="6"
          fill="#FFFFFF"
          stroke="#001B44"
          strokeWidth="1.5"
        />

        {/* 10 Sensor Nodes */}
        <g fontFamily="JetBrains Mono, monospace" fontSize="10.5" fill="#475569">
          <circle
            cx="110"
            cy="142"
            r="4"
            fill="#FFFFFF"
            stroke="#001B44"
            strokeWidth="1.5"
          />
          <text x="82" y="162">
            ay_side_L
          </text>

          <circle
            cx="170"
            cy="38"
            r="4"
            fill="#FFFFFF"
            stroke="#001B44"
            strokeWidth="1.5"
          />
          <text x="180" y="34">
            ax/ay_T1
          </text>

          <circle
            cx="232"
            cy="92"
            r="4"
            fill="#FFFFFF"
            stroke="#001B44"
            strokeWidth="1.5"
          />

          <circle
            cx="245"
            cy="142"
            r="4"
            fill="#FFFFFF"
            stroke="#001B44"
            strokeWidth="1.5"
          />
          <text x="218" y="162">
            ay_Q1
          </text>

          <circle
            cx="320"
            cy="142"
            r="4"
            fill="#FFFFFF"
            stroke="#001B44"
            strokeWidth="1.5"
          />
          <text x="292" y="162">
            ay_mid
          </text>

          <circle
            cx="395"
            cy="142"
            r="4"
            fill="#FFFFFF"
            stroke="#001B44"
            strokeWidth="1.5"
          />
          <text x="372" y="162">
            ay_Q3
          </text>

          <circle
            cx="408"
            cy="92"
            r="4"
            fill={isAlert ? '#B91C1C' : '#FFFFFF'}
            stroke="#001B44"
            strokeWidth="1.5"
          />

          <circle
            cx="470"
            cy="38"
            r="4"
            fill="#FFFFFF"
            stroke="#001B44"
            strokeWidth="1.5"
          />
          <text x="480" y="34">
            ax/ay_T2
          </text>

          <circle
            cx="530"
            cy="142"
            r="4"
            fill="#FFFFFF"
            stroke="#001B44"
            strokeWidth="1.5"
          />
          <text x="502" y="162">
            ay_side_R
          </text>
        </g>

        {/* Span dimension labels */}
        <text
          x="95"
          y="186"
          fill="#64748B"
          fontFamily="JetBrains Mono, monospace"
          fontSize="10"
        >
          120 m
        </text>
        <text
          x="304"
          y="186"
          fill="#64748B"
          fontFamily="JetBrains Mono, monospace"
          fontSize="10"
        >
          300 m
        </text>
        <text
          x="515"
          y="186"
          fill="#64748B"
          fontFamily="JetBrains Mono, monospace"
          fontSize="10"
        >
          120 m
        </text>
      </svg>
    </div>
  );
}
