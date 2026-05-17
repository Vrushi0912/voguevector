"use client";

import { useState, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Bell, BellOff, Trash2, Target, ExternalLink,
  RefreshCw, AlertCircle, CheckCircle2, Sparkles
} from "lucide-react";
import api from "@/lib/api";

interface Alert {
  id: string;
  user_email: string;
  product_title: string;
  target_price: number;
  current_price: number;
  platform: string;
  product_link: string;
  is_active: boolean;
  created_at: string;
  last_triggered_at: string | null;
}

const PLATFORM_COLORS: Record<string, string> = {
  amazon: "#F59E0B",
  flipkart: "#3B82F6",
  myntra: "#A855F7",
  ajio: "#14B8A6",
  meesho: "#F97316",
};

export default function AlertsPage() {
  const [email, setEmail] = useState("");
  const [emailInput, setEmailInput] = useState("");
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const fetchAlerts = useCallback(async (userEmail: string) => {
    if (!userEmail) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.get(`/alerts/?email=${encodeURIComponent(userEmail)}`);
      setAlerts(res.data.alerts || []);
    } catch {
      setError("Failed to load alerts. Check your email and try again.");
    } finally {
      setLoading(false);
    }
  }, []);

  const handleEmailSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailInput.includes("@")) {
      setError("Enter a valid email address.");
      return;
    }
    setEmail(emailInput);
    fetchAlerts(emailInput);
  };

  const handleDelete = async (id: string) => {
    setDeletingId(id);
    try {
      await api.delete(`/alerts/${id}`);
      setAlerts(prev => prev.filter(a => a.id !== id));
    } catch {
      // ignore
    } finally {
      setDeletingId(null);
    }
  };

  const activeAlerts = alerts.filter(a => a.is_active);
  const triggeredAlerts = alerts.filter(a => !a.is_active);

  return (
    <div className="min-h-screen bg-[#050508] text-white pt-20 pb-24 px-4 sm:px-8">
      {/* Ambient */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute top-0 right-1/4 w-[600px] h-[400px] bg-violet-900/8 rounded-full blur-[140px]" />
        <div className="absolute bottom-0 left-1/4 w-[500px] h-[400px] bg-cyan-900/6 rounded-full blur-[130px]" />
      </div>

      <div className="max-w-3xl mx-auto relative z-10">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-10"
        >
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-xl bg-violet-600/20 border border-violet-500/20 flex items-center justify-center">
              <Bell className="w-5 h-5 text-violet-400" />
            </div>
            <div>
              <h1 className="text-2xl font-black text-white">Price Alerts</h1>
              <p className="text-sm text-gray-500">Track price drops across all platforms</p>
            </div>
          </div>

          {/* Stats */}
          {email && !loading && alerts.length > 0 && (
            <div className="grid grid-cols-3 gap-3 mt-6">
              {[
                { label: "Active Alerts", value: activeAlerts.length, color: "text-violet-400" },
                { label: "Triggered", value: triggeredAlerts.length, color: "text-emerald-400" },
                { label: "Total Tracking", value: alerts.length, color: "text-cyan-400" },
              ].map(stat => (
                <div key={stat.label} className="rounded-xl bg-white/4 border border-white/6 p-4 text-center">
                  <p className={`text-2xl font-black ${stat.color}`}>{stat.value}</p>
                  <p className="text-[11px] text-gray-500 mt-0.5">{stat.label}</p>
                </div>
              ))}
            </div>
          )}
        </motion.div>

        {/* Email lookup form */}
        {!email && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="rounded-2xl border border-white/8 bg-[#12121F]/80 backdrop-blur p-8 mb-8"
          >
            <div className="flex items-center gap-2 mb-5">
              <Sparkles className="w-4 h-4 text-violet-400" />
              <p className="text-sm font-semibold text-gray-300">Enter your email to view your alerts</p>
            </div>
            <form onSubmit={handleEmailSubmit} className="flex gap-3">
              <input
                type="email"
                value={emailInput}
                onChange={e => setEmailInput(e.target.value)}
                placeholder="you@example.com"
                className="flex-1 px-4 py-3 rounded-xl bg-white/5 border border-white/10 text-white placeholder-gray-600 text-sm focus:outline-none focus:border-violet-500/50 focus:ring-2 focus:ring-violet-500/10 transition-all"
              />
              <button
                type="submit"
                className="px-6 py-3 rounded-xl font-bold text-sm text-white transition-all"
                style={{ background: "linear-gradient(135deg, #7c3aed, #2563eb)" }}
              >
                View Alerts
              </button>
            </form>
            {error && (
              <div className="mt-3 flex items-center gap-2 text-rose-400 text-sm">
                <AlertCircle className="w-4 h-4" /> {error}
              </div>
            )}
          </motion.div>
        )}

        {/* Alerts list */}
        {email && (
          <>
            {/* Re-search bar */}
            <div className="flex items-center gap-3 mb-6">
              <p className="text-sm text-gray-400">Showing alerts for <span className="text-violet-400 font-semibold">{email}</span></p>
              <button
                onClick={() => fetchAlerts(email)}
                className="ml-auto p-2 rounded-lg bg-white/5 hover:bg-white/10 text-gray-400 hover:text-white transition-all"
                title="Refresh"
              >
                <RefreshCw className="w-4 h-4" />
              </button>
              <button
                onClick={() => { setEmail(""); setEmailInput(""); setAlerts([]); }}
                className="text-xs text-gray-500 hover:text-gray-300 transition-colors"
              >
                Change email
              </button>
            </div>

            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3].map(i => (
                  <div key={i} className="h-24 rounded-2xl skeleton" />
                ))}
              </div>
            ) : alerts.length === 0 ? (
              <motion.div
                initial={{ opacity: 0, scale: 0.97 }}
                animate={{ opacity: 1, scale: 1 }}
                className="rounded-2xl border border-white/6 bg-white/2 p-16 text-center"
              >
                <BellOff className="w-10 h-10 text-gray-600 mx-auto mb-4" />
                <p className="text-gray-400 font-medium">No alerts found for this email</p>
                <p className="text-gray-600 text-sm mt-1">Set alerts on any product card to start tracking</p>
              </motion.div>
            ) : (
              <div className="space-y-4">
                {/* Active alerts */}
                {activeAlerts.length > 0 && (
                  <>
                    <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2">Active Tracking</p>
                    <AnimatePresence>
                      {activeAlerts.map((alert, i) => (
                        <AlertCard
                          key={alert.id}
                          alert={alert}
                          index={i}
                          onDelete={handleDelete}
                          deletingId={deletingId}
                        />
                      ))}
                    </AnimatePresence>
                  </>
                )}

                {/* Triggered alerts */}
                {triggeredAlerts.length > 0 && (
                  <>
                    <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mt-6 mb-2">Triggered</p>
                    <AnimatePresence>
                      {triggeredAlerts.map((alert, i) => (
                        <AlertCard
                          key={alert.id}
                          alert={alert}
                          index={i}
                          onDelete={handleDelete}
                          deletingId={deletingId}
                          triggered
                        />
                      ))}
                    </AnimatePresence>
                  </>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

function AlertCard({
  alert, index, onDelete, deletingId, triggered = false
}: {
  alert: Alert;
  index: number;
  onDelete: (id: string) => void;
  deletingId: string | null;
  triggered?: boolean;
}) {
  const platformColor = PLATFORM_COLORS[alert.platform?.toLowerCase()] ?? "#8B5CF6";
  const savingPct = alert.current_price > 0
    ? Math.round((alert.current_price - alert.target_price) / alert.current_price * 100)
    : 0;
  const reached = alert.current_price <= alert.target_price;

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, x: -20 }}
      transition={{ delay: index * 0.05 }}
      className={`relative rounded-2xl border overflow-hidden transition-all ${
        triggered
          ? "border-white/5 bg-white/2 opacity-60"
          : "border-white/8 bg-[#12121F]/70 hover:border-white/12"
      }`}
    >
      {/* Gradient top bar */}
      <div className="h-0.5 w-full" style={{ background: `linear-gradient(90deg, #7c3aed, ${platformColor})` }} />

      <div className="flex items-center gap-4 p-4">
        {/* Status icon */}
        <div
          className="w-10 h-10 rounded-xl flex-shrink-0 flex items-center justify-center"
          style={{ background: `${platformColor}18`, border: `1px solid ${platformColor}30` }}
        >
          {triggered
            ? <CheckCircle2 className="w-5 h-5" style={{ color: platformColor }} />
            : <Bell className="w-5 h-5" style={{ color: platformColor }} />
          }
        </div>

        {/* Info */}
        <div className="flex-1 min-w-0">
          <p className="text-[13px] font-semibold text-gray-200 line-clamp-1 mb-0.5">{alert.product_title}</p>
          <div className="flex items-center gap-3 flex-wrap">
            <span className="text-[10px] font-bold text-gray-500 uppercase">{alert.platform}</span>
            <span className="text-[11px] text-gray-400">
              Target: <span className="text-white font-bold">₹{alert.target_price.toLocaleString("en-IN")}</span>
            </span>
            {alert.current_price > 0 && (
              <span className="text-[11px] text-gray-400">
                Current: <span className={`font-bold ${reached ? "text-emerald-400" : "text-white"}`}>
                  ₹{alert.current_price.toLocaleString("en-IN")}
                </span>
              </span>
            )}
            {savingPct > 0 && !triggered && (
              <span className="text-[10px] font-bold text-rose-400 bg-rose-500/10 border border-rose-500/20 px-2 py-0.5 rounded-full">
                −{savingPct}% to go
              </span>
            )}
            {triggered && (
              <span className="text-[10px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded-full">
                ✓ Alert triggered
              </span>
            )}
          </div>
          {alert.last_triggered_at && (
            <p className="text-[10px] text-gray-600 mt-0.5">
              Triggered {new Date(alert.last_triggered_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}
            </p>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 flex-shrink-0">
          {alert.product_link && (
            <a
              href={alert.product_link}
              target="_blank"
              rel="noopener noreferrer"
              className="p-2 rounded-lg bg-white/5 hover:bg-white/10 text-gray-400 hover:text-white transition-all"
              title="View product"
            >
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          )}
          <button
            onClick={() => onDelete(alert.id)}
            disabled={deletingId === alert.id}
            className="p-2 rounded-lg bg-rose-500/5 hover:bg-rose-500/15 text-rose-400/60 hover:text-rose-400 transition-all disabled:opacity-40"
            title="Delete alert"
          >
            {deletingId === alert.id
              ? <div className="w-3.5 h-3.5 border border-rose-400/40 border-t-rose-400 rounded-full animate-spin" />
              : <Trash2 className="w-3.5 h-3.5" />
            }
          </button>
        </div>
      </div>
    </motion.div>
  );
}
