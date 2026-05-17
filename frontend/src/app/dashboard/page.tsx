"use client";

import { motion } from "framer-motion";
import {
  FolderHeart, Bell, TrendingUp, ShoppingBag,
  Sparkles, ArrowRight, BarChart2, Clock,
  Zap, Star, ExternalLink, Trash2
} from "lucide-react";
import Link from "next/link";
import { useState, useEffect } from "react";
import api from "@/lib/api";

// ── Quick stat card ───────────────────────────────────────────────────────────
function StatCard({
  label, value, icon: Icon, color, delay = 0
}: { label: string; value: string | number; icon: any; color: string; delay?: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay }}
      className="rounded-2xl border border-white/6 bg-[#12121F]/70 p-6 flex items-center gap-4 hover:border-white/10 transition-all group"
    >
      <div
        className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0 group-hover:scale-110 transition-transform"
        style={{ background: `${color}18`, border: `1px solid ${color}30` }}
      >
        <Icon className="w-6 h-6" style={{ color }} />
      </div>
      <div>
        <p className="text-2xl font-black text-white">{value}</p>
        <p className="text-[12px] text-gray-500 mt-0.5">{label}</p>
      </div>
    </motion.div>
  );
}

// ── Nav item for sidebar ──────────────────────────────────────────────────────
function SideNavItem({
  href, icon: Icon, label, active = false, badge
}: { href: string; icon: any; label: string; active?: boolean; badge?: number }) {
  return (
    <Link
      href={href}
      className={`flex items-center gap-3 px-4 py-3 rounded-xl font-medium text-sm transition-all ${
        active
          ? "bg-violet-600/20 border border-violet-500/20 text-white"
          : "text-gray-400 hover:text-white hover:bg-white/5 border border-transparent"
      }`}
    >
      <Icon className={`w-4 h-4 ${active ? "text-violet-400" : ""}`} />
      <span className="flex-1">{label}</span>
      {badge != null && badge > 0 && (
        <span className="px-1.5 py-0.5 rounded-full bg-violet-600 text-white text-[10px] font-black min-w-[18px] text-center">
          {badge}
        </span>
      )}
    </Link>
  );
}

export default function Dashboard() {
  const [wishlistItems, setWishlistItems] = useState<any[]>([]);
  const [wishlistLoading, setWishlistLoading] = useState(true);

  useEffect(() => {
    api.get("/wishlist")
      .then(res => setWishlistItems(res.data || []))
      .catch(() => {})
      .finally(() => setWishlistLoading(false));
  }, []);

  const removeWishlistItem = async (id: string) => {
    try {
      await api.delete(`/wishlist/${id}`);
      setWishlistItems(prev => prev.filter(i => i.id !== id));
    } catch {}
  };

  return (
    <div className="relative min-h-screen bg-[#050508] text-white pt-20 pb-24">
      {/* Ambient glows */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden z-0">
        <div className="absolute top-0 right-0 w-[700px] h-[500px] bg-violet-900/6 rounded-full blur-[160px]" />
        <div className="absolute bottom-0 left-0 w-[500px] h-[400px] bg-cyan-900/5 rounded-full blur-[140px]" />
      </div>

      <div className="relative z-10 max-w-[1400px] mx-auto px-4 lg:px-8">
        <div className="flex gap-8 items-start">

          {/* ── Sidebar ──────────────────────────────────────────────────── */}
          <motion.aside
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.4 }}
            className="hidden lg:flex flex-col w-[220px] shrink-0 sticky top-24 gap-1"
          >
            {/* Logo */}
            <div className="flex items-center gap-2.5 px-4 py-3 mb-4">
              <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-violet-600 to-cyan-500 flex items-center justify-center shadow-lg">
                <span className="text-white font-black text-sm">V</span>
              </div>
              <span className="font-bold text-white tracking-tight">VogueVector</span>
            </div>

            <SideNavItem href="/dashboard" icon={BarChart2} label="Overview" active />
            <SideNavItem href="/dashboard/wishlist" icon={FolderHeart} label="Wishlist" badge={wishlistItems.length} />
            <SideNavItem href="/dashboard/alerts" icon={Bell} label="Price Alerts" />
            <div className="mt-4 pt-4 border-t border-white/5">
              <SideNavItem href="/search?q=trending" icon={Sparkles} label="Explore Products" />
            </div>
          </motion.aside>

          {/* ── Main content ──────────────────────────────────────────── */}
          <div className="flex-1 min-w-0">

            {/* Page header */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-8"
            >
              <div className="flex items-center gap-2 mb-2">
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-violet-500/10 border border-violet-500/20 text-violet-300 text-xs font-bold uppercase tracking-wider">
                  <Sparkles className="w-3 h-3" /> Intelligence Dashboard
                </span>
              </div>
              <h1 className="text-3xl font-black text-white tracking-tight">My VogueVector</h1>
              <p className="text-gray-500 text-sm mt-1">Your personal price intelligence hub.</p>
            </motion.div>

            {/* ── Stat cards ──────────────────────────────────────────── */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-10">
              <StatCard label="Saved Items" value={wishlistItems.length} icon={ShoppingBag} color="#8B5CF6" delay={0.05} />
              <StatCard label="Price Alerts" value="—" icon={Bell} color="#06B6D4" delay={0.1} />
              <StatCard label="Avg. Savings" value="—" icon={TrendingUp} color="#10B981" delay={0.15} />
              <StatCard label="Platforms Tracked" value="5" icon={Zap} color="#F59E0B" delay={0.2} />
            </div>

            {/* ── Phase 2 feature cards ─────────────────────────────── */}
            <div className="grid md:grid-cols-2 gap-4 mb-10">
              {/* Price Alerts CTA */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.25 }}
                className="rounded-2xl border border-violet-500/15 overflow-hidden relative group"
                style={{ background: "linear-gradient(135deg, rgba(124,58,237,0.08), rgba(13,13,24,0.95))" }}
              >
                <div className="absolute inset-0 bg-gradient-to-br from-violet-600/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                <div className="p-6 relative z-10">
                  <div className="w-10 h-10 rounded-xl bg-violet-600/20 border border-violet-500/20 flex items-center justify-center mb-4">
                    <Bell className="w-5 h-5 text-violet-400" />
                  </div>
                  <h3 className="text-base font-bold text-white mb-1">Price Drop Alerts</h3>
                  <p className="text-sm text-gray-400 mb-5 leading-relaxed">
                    Get instantly notified when products hit your target price. Set it once, buy at the perfect moment.
                  </p>
                  <Link
                    href="/dashboard/alerts"
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-sm font-bold transition-all"
                  >
                    Manage Alerts <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </motion.div>

              {/* Explore CTA */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="rounded-2xl border border-cyan-500/15 overflow-hidden relative group"
                style={{ background: "linear-gradient(135deg, rgba(6,182,212,0.06), rgba(13,13,24,0.95))" }}
              >
                <div className="absolute inset-0 bg-gradient-to-br from-cyan-600/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                <div className="p-6 relative z-10">
                  <div className="w-10 h-10 rounded-xl bg-cyan-600/20 border border-cyan-500/20 flex items-center justify-center mb-4">
                    <BarChart2 className="w-5 h-5 text-cyan-400" />
                  </div>
                  <h3 className="text-base font-bold text-white mb-1">Price Intelligence</h3>
                  <p className="text-sm text-gray-400 mb-5 leading-relaxed">
                    View 90-day price history charts on any product to find the historical best time to buy.
                  </p>
                  <Link
                    href="/search?q=trending"
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-cyan-600/80 hover:bg-cyan-500/80 text-white text-sm font-bold transition-all"
                  >
                    Browse Products <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </motion.div>
            </div>

            {/* ── Wishlist section ──────────────────────────────────── */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.35 }}
            >
              <div className="flex items-center justify-between mb-5">
                <h2 className="text-lg font-bold text-white flex items-center gap-2">
                  <FolderHeart className="w-5 h-5 text-rose-400" /> Saved Items
                </h2>
                {wishlistItems.length > 0 && (
                  <Link href="/dashboard/wishlist" className="text-xs text-violet-400 hover:text-violet-300 font-semibold flex items-center gap-1">
                    View all <ArrowRight className="w-3 h-3" />
                  </Link>
                )}
              </div>

              {wishlistLoading ? (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {[1, 2, 3, 4].map(i => <div key={i} className="h-48 rounded-2xl skeleton" />)}
                </div>
              ) : wishlistItems.length === 0 ? (
                <div className="rounded-2xl border border-white/5 bg-white/2 p-12 text-center">
                  <ShoppingBag className="w-10 h-10 text-gray-700 mx-auto mb-3" />
                  <p className="text-gray-400 font-medium">No saved items yet</p>
                  <p className="text-gray-600 text-sm mt-1">Heart products on search results to save them here</p>
                  <Link
                    href="/search?q=trending"
                    className="inline-flex items-center gap-2 mt-4 px-5 py-2.5 rounded-xl bg-white/8 hover:bg-white/12 text-sm font-semibold text-white transition-all"
                  >
                    <Sparkles className="w-4 h-4 text-violet-400" /> Start Exploring
                  </Link>
                </div>
              ) : (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {wishlistItems.slice(0, 8).map((item: any) => (
                    <WishlistCard key={item.id} item={item} onRemove={removeWishlistItem} />
                  ))}
                </div>
              )}
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  );
}

function WishlistCard({ item, onRemove }: { item: any; onRemove: (id: string) => void }) {
  const [imgLoaded, setImgLoaded] = useState(false);

  return (
    <motion.div
      layout
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      className="group relative rounded-2xl border border-white/6 bg-[#0d0d18] overflow-hidden hover:border-white/12 transition-all"
    >
      {/* Image */}
      <div className="relative h-36 bg-[#0a0a12] overflow-hidden">
        {!imgLoaded && <div className="absolute inset-0 skeleton" />}
        <img
          src={item.image || "/fallback-product.png"}
          alt={item.title}
          onLoad={() => setImgLoaded(true)}
          onError={e => { (e.target as HTMLImageElement).src = "/fallback-product.png"; setImgLoaded(true); }}
          className={`w-full h-full object-cover transition-all duration-700 group-hover:scale-[1.07] ${imgLoaded ? "opacity-100" : "opacity-0"}`}
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0d0d18] via-transparent to-transparent" />
        <button
          onClick={() => onRemove(item.id)}
          className="absolute top-2 right-2 p-1.5 rounded-full bg-black/60 text-gray-400 hover:text-rose-400 hover:bg-black/80 opacity-0 group-hover:opacity-100 transition-all"
        >
          <Trash2 className="w-3 h-3" />
        </button>
      </div>

      {/* Content */}
      <div className="p-3">
        <p className="text-[10px] font-black uppercase text-violet-400 mb-0.5 tracking-wider">{item.platform}</p>
        <p className="text-xs text-gray-300 font-medium line-clamp-2 mb-2 leading-snug">{item.title}</p>
        <div className="flex items-center justify-between">
          <span className="text-sm font-black text-white">₹{(item.price || 0).toLocaleString("en-IN")}</span>
          <a
            href={item.product_link}
            target="_blank"
            rel="noopener noreferrer"
            className="p-1.5 rounded-lg bg-white/8 hover:bg-white/15 text-gray-400 hover:text-white transition-all"
          >
            <ExternalLink className="w-3 h-3" />
          </a>
        </div>
      </div>
    </motion.div>
  );
}
