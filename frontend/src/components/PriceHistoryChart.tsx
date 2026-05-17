"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine, Legend,
} from "recharts";
import { motion, AnimatePresence } from "framer-motion";
import { TrendingDown, BarChart2, Minus, AlertCircle } from "lucide-react";
import api from "@/lib/api";

// ── Platform colors (Premium Neon palette) ──────────────────────────────────────────
const PLATFORM_COLORS: Record<string, string> = {
  Amazon:   "#F59E0B", // Amber
  Flipkart: "#3B82F6", // Blue
  Myntra:   "#A855F7", // Purple
  Ajio:     "#14B8A6", // Teal
  Meesho:   "#FF6B6B", // Coral
};

type HistoryEntry = { price: number; date: string; scraped_at?: string };
type HistoryByPlatform = Record<string, HistoryEntry[]>;

interface Summary {
  lowest_ever: number;
  lowest_platform: string;
  highest_ever: number;
  average: number;
  price_drop_pct: number;
}

interface PriceHistoryData {
  product_id: string;
  title: string;
  current_price: number;
  history: HistoryByPlatform;
  summary: Summary;
}

interface Props {
  productId: string;
  currentPrice: number;
  title?: string;
}

type Range = "7D" | "30D" | "90D";
const RANGE_DAYS: Record<Range, number> = { "7D": 7, "30D": 30, "90D": 90 };

// ── Custom Tooltip ────────────────────────────────────────────────────────────
function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  
  let formattedDate = "";
  try {
    if (label) {
      formattedDate = new Date(label).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
    }
  } catch (e) {
    formattedDate = label;
  }

  // Sort payload by price descending
  const sortedPayload = [...payload].sort((a, b) => b.value - a.value);

  return (
    <div className="bg-[#0f0f1a]/95 backdrop-blur-xl border border-white/10 rounded-xl p-4 shadow-[0_10px_40px_rgba(0,0,0,0.8)] min-w-[180px]">
      <p className="text-[11px] font-bold text-gray-400 mb-3 uppercase tracking-wider border-b border-white/5 pb-2">
        {formattedDate}
      </p>
      <div className="space-y-2">
        {sortedPayload.map((entry: any) => (
          <div key={entry.dataKey} className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full shadow-inner" style={{ backgroundColor: entry.color }} />
              <span className="text-[12px] font-semibold text-gray-300">{entry.dataKey}</span>
            </div>
            <span className="text-[13px] font-black text-white">₹{entry.value?.toLocaleString("en-IN")}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function PriceHistoryChart({ productId, currentPrice, title }: Props) {
  const [data, setData] = useState<PriceHistoryData | null>(null);
  const [range, setRange] = useState<Range>("30D");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  const fetchHistory = useCallback(async (days: number) => {
    setLoading(true);
    setError(false);
    try {
      const res = await api.get(`/products/price-history?title=${encodeURIComponent(title)}&days=${days}`);
      if (res.data?.status === "success" && res.data?.data) {
        setData(res.data.data);
      } else if (res.data?.history) {
        setData(res.data);
      } else {
        throw new Error("Invalid format");
      }
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }, [productId]);

  useEffect(() => {
    fetchHistory(RANGE_DAYS[range]);
  }, [range, fetchHistory]);

  // ── Merge all platforms into a single time-series for the chart ────────────
  const chartData = useMemo(() => {
    if (!data?.history) return [];
    const dateMap: Record<string, Record<string, number>> = {};

    Object.entries(data.history).forEach(([platform, entries]) => {
      entries.forEach((entry) => {
        // Handle variations in date field
        const rawDate = entry.date || entry.scraped_at;
        if (!rawDate) return;
        const day = String(rawDate).slice(0, 10);
        if (!dateMap[day]) dateMap[day] = {};
        dateMap[day][platform] = entry.price;
      });
    });

    const sortedData = Object.entries(dateMap)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([date, prices]) => ({ date, ...prices }));

    // SMART FALLBACK: If we only have 1 data point, duplicate it 1 day prior so Recharts draws a flat baseline line
    if (sortedData.length === 1) {
      const point = sortedData[0];
      const prevDay = new Date(new Date(point.date).getTime() - 86400000).toISOString().slice(0, 10);
      return [{ ...point, date: prevDay }, point];
    }
    
    // If absolutely no history, but we have a current price, create a baseline
    if (sortedData.length === 0 && currentPrice > 0) {
      const today = new Date().toISOString().slice(0, 10);
      const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
      // Create a generic 'Tracked' line
      return [
        { date: yesterday, Tracked: currentPrice },
        { date: today, Tracked: currentPrice }
      ];
    }

    return sortedData;
  }, [data, currentPrice]);

  const platforms = useMemo(() => {
    if (data?.history && Object.keys(data.history).length > 0) return Object.keys(data.history);
    if (chartData.length > 0 && currentPrice > 0) return ["Tracked"];
    return [];
  }, [data, chartData, currentPrice]);

  const lowestEver = data?.summary?.lowest_ever || currentPrice;
  const hasDrop = data?.summary && data.summary.price_drop_pct > 0;

  const isRecentTracking = chartData.length <= 2; // Our fallback creates exactly 2 points

  return (
    <motion.div
      className="rounded-2xl border border-white/10 overflow-hidden shadow-2xl relative"
      style={{ background: "linear-gradient(145deg, #11111e, #0a0a12)" }}
      initial={{ opacity: 0, scale: 0.95, y: 10 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      transition={{ duration: 0.4, type: "spring", stiffness: 200, damping: 20 }}
    >
      {/* Subtle ambient glow behind the chart */}
      <div className="absolute top-0 right-0 w-64 h-64 bg-purple-600/10 rounded-full blur-[80px] pointer-events-none" />
      <div className="absolute bottom-0 left-0 w-64 h-64 bg-cyan-600/10 rounded-full blur-[80px] pointer-events-none" />

      {/* ── Header ──────────────────────────────────────────────────────── */}
      <div className="relative z-10 flex items-center justify-between px-6 pt-5 pb-4 border-b border-white/5">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-purple-500/20 border border-purple-500/30 flex items-center justify-center shadow-[0_0_15px_rgba(168,85,247,0.2)]">
            <BarChart2 className="w-5 h-5 text-purple-400" />
          </div>
          <div>
            <h3 className="text-sm font-black text-white uppercase tracking-wide">Price Intelligence</h3>
            {isRecentTracking ? (
              <p className="text-[11px] font-bold text-amber-400 flex items-center gap-1">
                <AlertCircle className="w-3 h-3" /> Tracking started recently
              </p>
            ) : (
              <p className="text-[11px] font-medium text-gray-500">Cross-platform analytics</p>
            )}
          </div>
        </div>

        {/* Range toggle */}
        <div className="flex items-center gap-1 p-1 rounded-lg bg-black/40 border border-white/10">
          {(["7D", "30D", "90D"] as Range[]).map(r => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`px-3 py-1.5 rounded-md text-[11px] font-bold transition-all duration-200 ${
                range === r
                  ? "bg-gradient-to-r from-purple-600 to-indigo-600 text-white shadow-lg"
                  : "text-gray-400 hover:text-white hover:bg-white/5"
              }`}
            >
              {r}
            </button>
          ))}
        </div>
      </div>

      {/* ── Summary stats ────────────────────────────────────────────────── */}
      {data?.summary && !loading && !error && (
        <div className="relative z-10 grid grid-cols-3 divide-x divide-white/5 border-b border-white/5 bg-black/20">
          <div className="px-5 py-4 text-center group">
            <p className="text-[10px] text-gray-500 mb-1 font-bold uppercase tracking-widest">Lowest Ever</p>
            <p className="text-lg font-black text-emerald-400 group-hover:scale-105 transition-transform">
              ₹{lowestEver?.toLocaleString("en-IN")}
            </p>
            <p className="text-[10px] font-semibold text-gray-400 uppercase tracking-wider">{data?.summary?.lowest_platform || "Current"}</p>
          </div>
          <div className="px-5 py-4 text-center group">
            <p className="text-[10px] text-gray-500 mb-1 font-bold uppercase tracking-widest">Current Best</p>
            <p className="text-lg font-black text-white group-hover:scale-105 transition-transform">
              ₹{currentPrice?.toLocaleString("en-IN")}
            </p>
            {hasDrop && (
              <p className="text-[10px] font-bold text-emerald-400 flex items-center justify-center gap-1 mt-0.5">
                <TrendingDown className="w-3 h-3" /> {data.summary.price_drop_pct}% below avg
              </p>
            )}
          </div>
          <div className="px-5 py-4 text-center group">
            <p className="text-[10px] text-gray-500 mb-1 font-bold uppercase tracking-widest">{range} Average</p>
            <p className="text-lg font-black text-cyan-400 group-hover:scale-105 transition-transform">
              ₹{(data?.summary?.average || currentPrice)?.toLocaleString("en-IN")}
            </p>
          </div>
        </div>
      )}

      {/* Fallback Summary for items with no history yet */}
      {(!data?.summary || isRecentTracking) && !loading && !error && (
        <div className="relative z-10 grid grid-cols-2 divide-x divide-white/5 border-b border-white/5 bg-black/20">
          <div className="px-5 py-3 text-center">
            <p className="text-[10px] text-gray-500 mb-1 font-bold uppercase tracking-widest">Current Tracked Price</p>
            <p className="text-lg font-black text-white">₹{currentPrice?.toLocaleString("en-IN")}</p>
          </div>
          <div className="px-5 py-3 text-center flex flex-col items-center justify-center">
            <p className="text-[10px] text-gray-500 mb-1 font-bold uppercase tracking-widest">Status</p>
            <p className="text-xs font-bold text-amber-400 bg-amber-400/10 px-2 py-1 rounded">Active Intelligence</p>
          </div>
        </div>
      )}

      {/* ── Chart ────────────────────────────────────────────────────────── */}
      <div className="relative z-10 px-4 pt-6 pb-6 h-[260px]">
        <AnimatePresence mode="wait">
          {loading ? (
            <motion.div
              key="loader"
              className="absolute inset-0 flex flex-col items-center justify-center p-6"
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            >
              {/* Premium Skeleton */}
              <div className="w-full h-full flex items-end justify-between gap-2 opacity-20">
                {Array.from({ length: 12 }).map((_, i) => (
                  <div key={i} className="w-full bg-gradient-to-t from-purple-500 to-transparent rounded-t-sm" style={{ height: `${20 + Math.random() * 80}%` }} />
                ))}
              </div>
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-3">
                <div className="w-8 h-8 border-2 border-purple-500/30 border-t-purple-500 rounded-full animate-spin" />
                <p className="text-xs font-semibold text-purple-300 animate-pulse">Aggregating timeline...</p>
              </div>
            </motion.div>
          ) : error || chartData.length === 0 ? (
            <motion.div
              key="empty"
              className="absolute inset-0 flex items-center justify-center"
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            >
              <div className="text-center bg-black/40 backdrop-blur-sm p-6 rounded-2xl border border-white/5">
                <AlertCircle className="w-8 h-8 text-rose-500/50 mx-auto mb-3" />
                <p className="text-sm font-bold text-gray-300 mb-1">Intelligence Unavailable</p>
                <p className="text-xs text-gray-500 max-w-[200px]">Failed to retrieve analytics data for this product.</p>
              </div>
            </motion.div>
          ) : (
            <motion.div
              key={`chart-${range}`}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.5 }}
              className="w-full h-full"
            >
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                  <XAxis
                    dataKey="date"
                    tickFormatter={v => {
                      try { return new Date(v).toLocaleDateString("en-IN", { day: "numeric", month: "short" }); }
                      catch { return v; }
                    }}
                    tick={{ fill: "#6B7280", fontSize: 10, fontWeight: 600 }}
                    axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
                    tickLine={false}
                    tickMargin={10}
                    interval="preserveStartEnd"
                    minTickGap={30}
                  />
                  <YAxis
                    tickFormatter={v => `₹${(v / 1000).toFixed(1)}k`}
                    tick={{ fill: "#6B7280", fontSize: 10, fontWeight: 600 }}
                    axisLine={false}
                    tickLine={false}
                    tickMargin={10}
                  />
                  <Tooltip content={<CustomTooltip />} cursor={{ stroke: "rgba(255,255,255,0.1)", strokeWidth: 1, strokeDasharray: "3 3" }} />
                  <Legend
                    iconType="circle"
                    iconSize={8}
                    wrapperStyle={{ fontSize: 11, fontWeight: 600, color: "#9CA3AF", paddingTop: 15 }}
                  />

                  {/* Lowest-ever dashed reference line */}
                  {lowestEver > 0 && (
                    <ReferenceLine
                      y={lowestEver}
                      stroke="#10B981"
                      strokeDasharray="5 5"
                      strokeWidth={1}
                      label={{ value: "All-time Low", fill: "#10B981", fontSize: 10, fontWeight: "bold", position: "insideTopRight" }}
                    />
                  )}

                  {platforms.map(platform => (
                    <Line
                      key={platform}
                      type="monotone"
                      dataKey={platform}
                      stroke={PLATFORM_COLORS[platform] ?? "#8B5CF6"}
                      strokeWidth={3}
                      dot={isRecentTracking ? { r: 5, fill: PLATFORM_COLORS[platform] ?? "#8B5CF6", strokeWidth: 2, stroke: "#11111e" } : false}
                      activeDot={{ r: 6, strokeWidth: 0, fill: PLATFORM_COLORS[platform] ?? "#8B5CF6", className: "drop-shadow-lg" }}
                      connectNulls={true}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.div>
  );
}
