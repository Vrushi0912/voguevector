"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ShoppingBag, Trash2, ExternalLink, Heart,
  Sparkles, ArrowLeft, Bell, RefreshCw
} from "lucide-react";
import Link from "next/link";
import api from "@/lib/api";
import PriceAlertModal from "@/components/PriceAlertModal";

interface WishlistItem {
  id: string;
  title: string;
  platform: string;
  price: number;
  image: string;
  product_link: string;
}

const PLATFORM_COLORS: Record<string, string> = {
  amazon: "#F59E0B",
  flipkart: "#3B82F6",
  myntra: "#A855F7",
  ajio: "#14B8A6",
  meesho: "#F97316",
};

export default function WishlistPage() {
  const [items, setItems] = useState<WishlistItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [removing, setRemoving] = useState<string | null>(null);

  const fetchWishlist = async () => {
    setLoading(true);
    try {
      const res = await api.get("/wishlist");
      setItems(res.data || []);
    } catch {}
    finally { setLoading(false); }
  };

  useEffect(() => { fetchWishlist(); }, []);

  const removeItem = async (id: string) => {
    setRemoving(id);
    try {
      await api.delete(`/wishlist/${id}`);
      setItems(prev => prev.filter(i => i.id !== id));
    } catch {}
    finally { setRemoving(null); }
  };

  return (
    <div className="relative min-h-screen bg-[#050508] text-white pt-20 pb-24 px-4 sm:px-8">
      {/* Ambient */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden z-0">
        <div className="absolute top-0 right-1/4 w-[600px] h-[400px] bg-rose-900/6 rounded-full blur-[140px]" />
        <div className="absolute bottom-0 left-1/4 w-[500px] h-[350px] bg-violet-900/5 rounded-full blur-[130px]" />
      </div>

      <div className="max-w-6xl mx-auto relative z-10">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 text-sm text-gray-500 hover:text-gray-300 mb-5 transition-colors"
          >
            <ArrowLeft className="w-4 h-4" /> Dashboard
          </Link>

          <div className="flex items-center justify-between">
            <div>
              <div className="flex items-center gap-3 mb-1">
                <div className="w-9 h-9 rounded-xl bg-rose-500/15 border border-rose-500/20 flex items-center justify-center">
                  <Heart className="w-4 h-4 text-rose-400" />
                </div>
                <h1 className="text-2xl font-black text-white">My Wishlist</h1>
              </div>
              <p className="text-sm text-gray-500 ml-12">{items.length} item{items.length !== 1 ? "s" : ""} saved</p>
            </div>
            <button
              onClick={fetchWishlist}
              className="p-2.5 rounded-xl bg-white/5 hover:bg-white/10 text-gray-400 hover:text-white transition-all"
              title="Refresh"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>
        </motion.div>

        {loading ? (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {Array.from({ length: 8 }).map((_, i) => (
              <div key={i} className="h-64 rounded-2xl skeleton" />
            ))}
          </div>
        ) : items.length === 0 ? (
          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            className="rounded-2xl border border-white/6 bg-white/2 py-24 flex flex-col items-center justify-center text-center"
          >
            <div className="w-16 h-16 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-center mb-5">
              <ShoppingBag className="w-8 h-8 text-gray-600" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Nothing saved yet</h3>
            <p className="text-gray-500 text-sm max-w-xs mb-6">
              Tap the heart icon on any product to save it for later.
            </p>
            <Link
              href="/search?q=trending"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl font-bold text-sm text-white transition-all"
              style={{ background: "linear-gradient(135deg, #7c3aed, #2563eb)" }}
            >
              <Sparkles className="w-4 h-4" /> Start Exploring
            </Link>
          </motion.div>
        ) : (
          <motion.div
            className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4"
            initial="hidden"
            animate="visible"
            variants={{ visible: { transition: { staggerChildren: 0.05 } } }}
          >
            <AnimatePresence>
              {items.map((item) => (
                <WishlistCard
                  key={item.id}
                  item={item}
                  removing={removing === item.id}
                  onRemove={removeItem}
                />
              ))}
            </AnimatePresence>
          </motion.div>
        )}
      </div>
    </div>
  );
}

function WishlistCard({
  item, removing, onRemove,
}: {
  item: WishlistItem;
  removing: boolean;
  onRemove: (id: string) => void;
}) {
  const [imgLoaded, setImgLoaded] = useState(false);
  const platformColor = PLATFORM_COLORS[item.platform?.toLowerCase()] ?? "#8B5CF6";

  return (
    <motion.div
      layout
      variants={{
        hidden: { opacity: 0, y: 16 },
        visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
      }}
      exit={{ opacity: 0, scale: 0.9 }}
      className="group relative rounded-2xl border border-white/6 bg-[#0d0d18] overflow-hidden hover:border-white/12 transition-all"
    >
      {/* Platform accent line */}
      <div className="h-0.5 w-full" style={{ background: `linear-gradient(90deg, ${platformColor}, transparent)` }} />

      {/* Image */}
      <div className="relative h-44 bg-[#0a0a12] overflow-hidden">
        {!imgLoaded && <div className="absolute inset-0 skeleton" />}
        <img
          src={item.image || "/fallback-product.png"}
          alt={item.title}
          onLoad={() => setImgLoaded(true)}
          onError={e => { (e.target as HTMLImageElement).src = "/fallback-product.png"; setImgLoaded(true); }}
          className={`w-full h-full object-cover transition-all duration-700 group-hover:scale-[1.08] ${imgLoaded ? "opacity-100" : "opacity-0"}`}
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0d0d18]/80 via-transparent to-transparent" />

        {/* Action overlay */}
        <div className="absolute top-2 right-2 flex flex-col gap-1.5 opacity-0 group-hover:opacity-100 transition-all">
          <button
            onClick={() => onRemove(item.id)}
            disabled={removing}
            className="p-1.5 rounded-full bg-black/70 backdrop-blur text-rose-400 hover:bg-rose-500/20 transition-all disabled:opacity-40"
            title="Remove from wishlist"
          >
            {removing
              ? <div className="w-3 h-3 border border-rose-400/40 border-t-rose-400 rounded-full animate-spin" />
              : <Trash2 className="w-3 h-3" />
            }
          </button>
          <a
            href={item.product_link}
            target="_blank"
            rel="noopener noreferrer"
            className="p-1.5 rounded-full bg-black/70 backdrop-blur text-gray-300 hover:text-white transition-all"
            title="View product"
          >
            <ExternalLink className="w-3 h-3" />
          </a>
        </div>
      </div>

      {/* Content */}
      <div className="p-4">
        <p
          className="text-[10px] font-black uppercase tracking-wider mb-1"
          style={{ color: platformColor }}
        >
          {item.platform}
        </p>
        <p className="text-[12px] text-gray-200 font-medium line-clamp-2 mb-3 leading-snug min-h-[34px]">
          {item.title}
        </p>

        <div className="flex items-center justify-between mb-3">
          <span className="text-lg font-black text-white">
            ₹{(item.price || 0).toLocaleString("en-IN")}
          </span>
          {/* Alert button */}
          <PriceAlertModal
            product={{ ...item, buyLink: item.product_link }}
            compact
            className="p-1.5 rounded-lg bg-white/6 hover:bg-white/12 text-violet-400 hover:text-violet-300 transition-all"
          />
        </div>

        <a
          href={item.product_link}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center justify-center gap-2 w-full py-2.5 rounded-xl text-xs font-bold text-white transition-all"
          style={{ background: `linear-gradient(135deg, #7c3aed, ${platformColor})` }}
        >
          <ShoppingBag className="w-3.5 h-3.5" /> Buy Now
        </a>
      </div>
    </motion.div>
  );
}
