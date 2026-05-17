"use client";

import { motion, AnimatePresence } from "framer-motion";
import { X, GitCompare, ExternalLink, Star, ShieldCheck, BadgePercent, Zap, Truck, Tag, TrendingDown } from "lucide-react";
import type { Product } from "./ProductCard";

interface ComparePanelProps {
  products: Product[];
  onRemove: (index: number) => void;
  onClear: () => void;
}

const FIELDS = [
  { label: "Price", key: "price", render: (v: any) => `₹${Number(v).toLocaleString('en-IN')}` },
  { label: "Discount", key: "discount", render: (v: any) => v ? `${v}%` : "—" },
  { label: "Rating", key: "rating", render: (v: any) => v ? `${Number(v).toFixed(1)} ★` : "—" },
  { label: "Reviews", key: "reviews", render: (v: any) => v ? Number(v).toLocaleString('en-IN') : "—" },
  { label: "AI Score", key: "aiScore", render: (v: any) => v ? String(v) : "—" },
  { label: "Delivery", key: "deliveryDays", render: (v: any, p: Product) => p.deliveryLabel || (v ? `${v} days` : "—") },
  { label: "Cashback", key: "cashbackLabel", render: (v: any) => v || "—" },
  { label: "Trust Score", key: "sellerTrust", render: (v: any) => v ? `${v}%` : "—" },
];

function bestIdx(products: Product[], key: keyof Product, higher = true): number {
  const vals = products.map(p => Number(p[key] ?? (higher ? -Infinity : Infinity)));
  const target = higher ? Math.max(...vals) : Math.min(...vals);
  // Only return index if it's a valid finite number
  if (!isFinite(target)) return -1;
  return vals.indexOf(target);
}

export default function CompareDrawer({ products, onRemove, onClear }: ComparePanelProps) {
  if (products.length === 0) return null;

  // Precompute best indices for highlighting
  const bestPrice = bestIdx(products, "price", false);
  const bestDisc = bestIdx(products, "discount", true);
  const bestRating = bestIdx(products, "rating", true);
  const bestScore = bestIdx(products, "aiScore", true);

  const highlights: Record<string, number> = {
    price: bestPrice, discount: bestDisc,
    rating: bestRating, aiScore: bestScore,
  };

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 z-[100] bg-black/60 backdrop-blur-sm flex justify-end"
        onClick={onClear}
      >
        <motion.div
          initial={{ x: "100%" }}
          animate={{ x: 0 }}
          exit={{ x: "100%" }}
          transition={{ type: "spring", stiffness: 300, damping: 30 }}
          className="w-full md:w-[45%] lg:w-[40%] h-full bg-[#0a0a14]/95 backdrop-blur-3xl border-l border-white/10 shadow-[-20px_0_60px_rgba(0,0,0,0.8)] flex flex-col relative"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header */}
          <div className="flex items-center justify-between px-6 py-5 border-b border-white/10 bg-gradient-to-b from-white/5 to-transparent">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg bg-purple-500/20 border border-purple-500/30">
                <GitCompare className="w-5 h-5 text-purple-400" />
              </div>
              <div>
                <h2 className="text-lg font-black text-white leading-tight">Compare</h2>
                <p className="text-xs text-gray-400 font-medium">Intelligence Dashboard</p>
              </div>
              <span className="ml-2 px-2.5 py-0.5 rounded-full bg-purple-500/20 text-purple-300 text-[10px] font-black uppercase tracking-widest">
                {products.length}/3
              </span>
            </div>
            <div className="flex items-center gap-4">
              <button onClick={onClear} className="text-[11px] text-gray-400 hover:text-rose-400 transition-colors font-bold uppercase tracking-wider">
                Clear All
              </button>
              <button onClick={onClear} className="p-2 rounded-full bg-white/5 hover:bg-white/10 border border-white/10 text-gray-400 hover:text-white transition-colors">
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Content - Scrollable */}
          <div className="flex-1 overflow-y-auto overflow-x-hidden custom-scrollbar">
            <div className="p-6">
              
              {/* Product Sticky Cards */}
              <div className="grid gap-4 mb-8" style={{ gridTemplateColumns: `repeat(${products.length}, minmax(0, 1fr))` }}>
                {products.map((p, i) => (
                  <div key={i} className="relative group flex flex-col h-full bg-white/[0.02] border border-white/10 rounded-2xl p-3 hover:bg-white/[0.04] transition-colors">
                    <button
                      onClick={() => onRemove(i)}
                      className="absolute -top-2 -right-2 p-1.5 rounded-full bg-[#12121f] border border-white/10 text-gray-500 hover:text-rose-400 hover:border-rose-500/30 transition-all z-10 opacity-0 group-hover:opacity-100 shadow-xl"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                    
                    <div className="relative w-full aspect-square rounded-xl overflow-hidden mb-3 border border-white/5 bg-black/40">
                      <img src={p.image} alt={p.title} className="w-full h-full object-cover" onError={(e: any) => { e.target.src = "/fallback-product.png"; }} />
                      <div className="absolute top-2 left-2 px-2 py-0.5 rounded bg-black/70 backdrop-blur border border-white/10 text-[9px] font-black uppercase tracking-widest text-white">
                        {p.platform}
                      </div>
                      {highlights.aiScore === i && p.aiScore && (
                        <div className="absolute bottom-2 left-2 right-2 px-2 py-1 rounded bg-gradient-to-r from-purple-600/90 to-cyan-600/90 backdrop-blur border border-white/20 text-[10px] font-black text-center text-white flex items-center justify-center gap-1 shadow-lg">
                          <Zap className="w-3 h-3" /> Best Value Winner
                        </div>
                      )}
                    </div>
                    
                    <div className="flex flex-col flex-1">
                      <p className="text-[10px] text-gray-400 font-bold uppercase tracking-wider mb-1">{p.brand || "Brand"}</p>
                      <h3 className="text-xs font-semibold text-gray-200 line-clamp-3 mb-3 leading-snug">{p.title}</h3>
                      <div className="mt-auto">
                        <p className="text-xl font-black text-white mb-2">₹{(p.price || 0).toLocaleString('en-IN')}</p>
                        <button
                          onClick={() => window.open(p.buyLink || p.product_link || "#", "_blank", "noopener,noreferrer")}
                          className="w-full py-2 rounded-lg bg-white/10 hover:bg-white/20 border border-white/10 text-white text-xs font-bold transition-colors flex items-center justify-center gap-1.5"
                        >
                          Buy Now <ExternalLink className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {/* Comparison Matrix */}
              <div className="space-y-1">
                <h4 className="text-xs font-black text-gray-500 uppercase tracking-widest mb-4 px-2">Feature Analysis</h4>
                
                {FIELDS.map(({ label, key, render }) => (
                  <div key={key} className="flex items-center rounded-xl py-3 px-4 hover:bg-white/[0.02] transition-colors border border-transparent hover:border-white/5">
                    <div className="w-24 shrink-0 text-[11px] text-gray-400 font-bold uppercase tracking-wider flex items-center gap-1.5">
                      {label}
                    </div>
                    <div className="flex-1 grid gap-4" style={{ gridTemplateColumns: `repeat(${products.length}, minmax(0, 1fr))` }}>
                      {products.map((p, i) => {
                        const val = (p as any)[key];
                        const isBest = highlights[key] === i && val !== undefined && val !== null;
                        return (
                          <div key={i} className={`text-sm font-bold flex items-center ${isBest ? 'text-cyan-400' : 'text-gray-300'}`}>
                            {isBest && <Zap className="w-3.5 h-3.5 mr-1.5 text-cyan-400 shrink-0" />}
                            <span className="truncate">{render(val, p)}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}

                {/* AI Score Bars */}
                <div className="mt-6 p-4 rounded-2xl bg-white/[0.02] border border-white/5">
                  <h4 className="text-xs font-black text-gray-500 uppercase tracking-widest mb-4">AI Recommendation Engine</h4>
                  <div className="space-y-4">
                    {products.map((p, i) => {
                      const score = p.aiScore || 0;
                      const isWinner = highlights.aiScore === i;
                      return (
                        <div key={i} className="space-y-1.5">
                          <div className="flex justify-between items-end text-[11px] font-bold">
                            <span className="text-gray-400 truncate max-w-[150px]">{p.platform} · {p.brand}</span>
                            <span className={isWinner ? "text-cyan-400" : "text-white"}>{score}/100</span>
                          </div>
                          <div className="h-2 w-full bg-black/50 rounded-full overflow-hidden border border-white/5">
                            <motion.div
                              initial={{ width: 0 }}
                              animate={{ width: `${score}%` }}
                              transition={{ duration: 1, delay: 0.2 + i * 0.1 }}
                              className={`h-full rounded-full ${isWinner ? 'bg-gradient-to-r from-cyan-600 to-cyan-400' : 'bg-gradient-to-r from-purple-600 to-purple-400'}`}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>

            </div>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}

