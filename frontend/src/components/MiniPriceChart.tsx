"use client";

interface PricePoint { day: string; price: number; }

interface MiniPriceChartProps {
  data: PricePoint[];
  currentPrice: number;
}

export default function MiniPriceChart({ data, currentPrice }: MiniPriceChartProps) {
  if (!data || data.length === 0) return null;

  const prices = data.map(d => d.price);
  const minP = Math.min(...prices);
  const maxP = Math.max(...prices);
  const range = maxP - minP || 1;

  const W = 280, H = 52, PAD = 4;
  const step = (W - PAD * 2) / (data.length - 1);

  const pts = data.map((d, i) => {
    const x = PAD + i * step;
    const y = PAD + (1 - (d.price - minP) / range) * (H - PAD * 2);
    return { x, y, price: d.price, day: d.day };
  });

  const polyline = pts.map(p => `${p.x},${p.y}`).join(" ");
  // Fill area under curve
  const fillPath = `M${pts[0].x},${H} ` + pts.map(p => `L${p.x},${p.y}`).join(" ") + ` L${pts[pts.length-1].x},${H} Z`;

  const isCheaperNow = currentPrice <= minP * 1.02;
  const lineColor = isCheaperNow ? "#22d3ee" : "#a78bfa";
  const fillColor = isCheaperNow ? "rgba(34,211,238,0.10)" : "rgba(167,139,250,0.08)";

  return (
    <div className="flex items-center gap-3 py-2 w-full">
      <div className="flex-1">
        <svg width="100%" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="overflow-visible">
          <defs>
            <linearGradient id="chartGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={lineColor} stopOpacity="0.3" />
              <stop offset="100%" stopColor={lineColor} stopOpacity="0" />
            </linearGradient>
          </defs>

          {/* Fill area */}
          <path d={fillPath} fill="url(#chartGrad)" />

          {/* Price line */}
          <polyline
            points={polyline}
            fill="none"
            stroke={lineColor}
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Current price dot */}
          <circle
            cx={pts[pts.length - 1].x}
            cy={pts[pts.length - 1].y}
            r="3"
            fill={lineColor}
            filter="drop-shadow(0 0 4px currentColor)"
          />
        </svg>
      </div>

      <div className="text-right shrink-0 space-y-0.5">
        <p className="text-[9px] text-gray-500 uppercase tracking-wider">8-day low</p>
        <p className="text-[11px] font-bold text-cyan-400">₹{minP.toLocaleString('en-IN')}</p>
        {isCheaperNow && (
          <p className="text-[9px] text-green-400 font-semibold">Best time!</p>
        )}
      </div>
    </div>
  );
}
