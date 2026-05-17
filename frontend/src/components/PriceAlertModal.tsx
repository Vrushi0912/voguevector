"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Bell, X, Mail, Target, CheckCircle, AlertCircle, Loader2 } from "lucide-react";
import api from "@/lib/api";

interface Product {
  title: string;
  price: number;
  platform: string;
  product_link?: string;
  buyLink?: string;
  image?: string;
  // We use product_link as the product_id stub — backends with _id should pass it separately
  _id?: string;
}

interface Props {
  product: Product;
  /** Optional extra classNames for the trigger button */
  className?: string;
  /** Compact icon-only mode (used on product cards) */
  compact?: boolean;
}

type AlertState = "idle" | "loading" | "success" | "error";

const PLATFORM_COLORS: Record<string, string> = {
  amazon: "#F59E0B",
  flipkart: "#3B82F6",
  myntra: "#A855F7",
  ajio: "#14B8A6",
  meesho: "#F97316",
};

export default function PriceAlertModal({ product, className = "", compact = false }: Props) {
  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [targetPrice, setTargetPrice] = useState(Math.round(product.price * 0.9));
  const [state, setState] = useState<AlertState>("idle");
  const [errorMsg, setErrorMsg] = useState("");
  const overlayRef = useRef<HTMLDivElement>(null);

  const currentPrice = product.price || 0;
  const minPrice = Math.round(currentPrice * 0.4);
  const maxPrice = Math.round(currentPrice * 1.0);
  const savingPct = currentPrice > 0 ? Math.round((currentPrice - targetPrice) / currentPrice * 100) : 0;
  const platformColor = PLATFORM_COLORS[product.platform?.toLowerCase() ?? ""] ?? "#8B5CF6";

  // Reset state when modal opens
  useEffect(() => {
    if (open) {
      setState("idle");
      setErrorMsg("");
      setTargetPrice(Math.round(currentPrice * 0.9));
    }
  }, [open, currentPrice]);

  // Close on overlay click
  const handleOverlayClick = useCallback((e: React.MouseEvent) => {
    if (e.target === overlayRef.current) setOpen(false);
  }, []);

  // Escape key
  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    if (open) window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [open]);

  const handleSubmit = useCallback(async () => {
    if (!email || !email.includes("@")) {
      setErrorMsg("Please enter a valid email address.");
      return;
    }
    if (targetPrice >= currentPrice) {
      setErrorMsg("Target price must be below the current price.");
      return;
    }
    setState("loading");
    setErrorMsg("");
    try {
      await api.post("/alerts/", {
        user_email: email,
        product_id: product._id ?? product.product_link ?? product.title,
        product_title: product.title,
        target_price: targetPrice,
        platform: product.platform,
        product_link: product.buyLink ?? product.product_link ?? "",
        current_price: currentPrice,
      });
      setState("success");
    } catch (err: any) {
      const msg = err?.response?.data?.detail ?? "Failed to set alert. Try again.";
      setErrorMsg(msg);
      setState("error");
    }
  }, [email, targetPrice, currentPrice, product]);

  return (
    <>
      {/* ── Trigger button ────────────────────────────────────────────── */}
      <button
        id={`alert-btn-${product.title?.slice(0, 20).replace(/\s/g, "-")}`}
        onClick={(e) => { e.stopPropagation(); setOpen(true); }}
        title="Set price alert"
        className={`flex items-center gap-1.5 transition-all duration-200 hover:scale-105 ${className}`}
      >
        <Bell className={compact ? "w-3.5 h-3.5" : "w-4 h-4"} />
        {!compact && <span className="text-[12px] font-semibold">Alert</span>}
      </button>

      {/* ── Modal Portal ──────────────────────────────────────────────── */}
      <AnimatePresence>
        {open && (
          <motion.div
            ref={overlayRef}
            onClick={handleOverlayClick}
            className="fixed inset-0 z-[9999] flex items-center justify-center p-4"
            style={{ background: "rgba(0,0,0,0.75)", backdropFilter: "blur(8px)" }}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
          >
            <motion.div
              className="relative w-full max-w-md rounded-2xl overflow-hidden shadow-2xl"
              style={{
                background: "linear-gradient(145deg, #1A1A2E, #12121F)",
                border: "1px solid rgba(255,255,255,0.08)",
              }}
              initial={{ scale: 0.9, opacity: 0, y: 20 }}
              animate={{ scale: 1, opacity: 1, y: 0 }}
              exit={{ scale: 0.92, opacity: 0, y: 12 }}
              transition={{ type: "spring", stiffness: 340, damping: 28 }}
              onClick={e => e.stopPropagation()}
            >
              {/* Gradient top bar */}
              <div className="h-1 w-full" style={{ background: `linear-gradient(90deg, #7c3aed, ${platformColor})` }} />

              {/* Close button */}
              <button
                onClick={() => setOpen(false)}
                className="absolute top-4 right-4 p-1.5 rounded-full bg-white/5 hover:bg-white/10 text-gray-400 hover:text-white transition-all"
              >
                <X className="w-4 h-4" />
              </button>

              <div className="p-6">
                {/* Header */}
                <div className="flex items-center gap-3 mb-5">
                  <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: `${platformColor}20`, border: `1px solid ${platformColor}30` }}>
                    <Bell className="w-5 h-5" style={{ color: platformColor }} />
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-white">Price Drop Alert</h2>
                    <p className="text-[11px] text-gray-500">We'll notify when the price drops</p>
                  </div>
                </div>

                {/* Product preview */}
                <div className="flex gap-3 p-3 rounded-xl bg-white/4 border border-white/6 mb-5">
                  {product.image && (
                    <img src={product.image} alt="" className="w-12 h-12 rounded-lg object-cover bg-white/5 flex-shrink-0" />
                  )}
                  <div className="min-w-0">
                    <p className="text-[12px] text-gray-300 font-medium line-clamp-2 leading-snug">{product.title}</p>
                    <p className="text-[11px] text-gray-500 mt-1">{product.platform} · Current: <span className="text-white font-bold">₹{currentPrice.toLocaleString("en-IN")}</span></p>
                  </div>
                </div>

                <AnimatePresence mode="wait">
                  {state === "success" ? (
                    <motion.div
                      key="success"
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      className="text-center py-8"
                    >
                      <motion.div
                        initial={{ scale: 0 }}
                        animate={{ scale: 1 }}
                        transition={{ type: "spring", stiffness: 300, delay: 0.1 }}
                        className="w-16 h-16 rounded-full bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center mx-auto mb-4"
                      >
                        <CheckCircle className="w-8 h-8 text-emerald-400" />
                      </motion.div>
                      <h3 className="text-lg font-bold text-white mb-1">Alert Set! 🎯</h3>
                      <p className="text-[13px] text-gray-400">
                        We'll email <span className="text-violet-400">{email}</span> when the price drops below{" "}
                        <span className="text-white font-bold">₹{targetPrice.toLocaleString("en-IN")}</span>
                      </p>
                      <button
                        onClick={() => setOpen(false)}
                        className="mt-6 px-6 py-2.5 rounded-xl bg-emerald-600/20 border border-emerald-500/30 text-emerald-400 text-sm font-semibold hover:bg-emerald-600/30 transition-all"
                      >
                        Done
                      </button>
                    </motion.div>
                  ) : (
                    <motion.div key="form" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                      {/* Email input */}
                      <div className="mb-4">
                        <label className="block text-[11px] font-semibold text-gray-400 uppercase tracking-wider mb-1.5">
                          <Mail className="w-3 h-3 inline mr-1" /> Email Address
                        </label>
                        <input
                          type="email"
                          value={email}
                          onChange={e => setEmail(e.target.value)}
                          placeholder="you@example.com"
                          className="w-full px-4 py-2.5 rounded-xl bg-white/5 border border-white/10 text-white placeholder-gray-600 text-sm focus:outline-none focus:border-violet-500/50 focus:ring-2 focus:ring-violet-500/10 transition-all"
                        />
                      </div>

                      {/* Target price slider */}
                      <div className="mb-5">
                        <div className="flex items-center justify-between mb-2">
                          <label className="text-[11px] font-semibold text-gray-400 uppercase tracking-wider">
                            <Target className="w-3 h-3 inline mr-1" /> Target Price
                          </label>
                          <div className="flex items-center gap-2">
                            <span className="text-lg font-black text-white">₹{targetPrice.toLocaleString("en-IN")}</span>
                            {savingPct > 0 && (
                              <span className="text-[10px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded-full">
                                −{savingPct}%
                              </span>
                            )}
                          </div>
                        </div>
                        <input
                          type="range"
                          min={minPrice}
                          max={maxPrice}
                          step={Math.max(1, Math.round(currentPrice / 100))}
                          value={targetPrice}
                          onChange={e => setTargetPrice(Number(e.target.value))}
                          className="w-full accent-violet-500"
                        />
                        <div className="flex justify-between text-[10px] text-gray-600 mt-1">
                          <span>₹{minPrice.toLocaleString("en-IN")}</span>
                          <span>₹{maxPrice.toLocaleString("en-IN")}</span>
                        </div>
                      </div>

                      {/* Error */}
                      {errorMsg && (
                        <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-rose-500/10 border border-rose-500/20 mb-4">
                          <AlertCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
                          <p className="text-[12px] text-rose-300">{errorMsg}</p>
                        </div>
                      )}

                      {/* Submit */}
                      <button
                        onClick={handleSubmit}
                        disabled={state === "loading"}
                        className="w-full py-3 rounded-xl font-bold text-sm text-white transition-all duration-300 disabled:opacity-60 flex items-center justify-center gap-2"
                        style={{ background: `linear-gradient(135deg, #7c3aed, ${platformColor})` }}
                      >
                        {state === "loading" ? (
                          <><Loader2 className="w-4 h-4 animate-spin" /> Setting Alert…</>
                        ) : (
                          <><Bell className="w-4 h-4" /> Set Price Alert</>
                        )}
                      </button>

                      <p className="text-center text-[10px] text-gray-600 mt-3">
                        Alert auto-disables after first trigger · Free forever
                      </p>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
