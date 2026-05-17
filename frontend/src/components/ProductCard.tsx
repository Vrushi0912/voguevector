"use client";

import { motion, AnimatePresence } from "framer-motion";
import {
  ExternalLink, Heart, Star, ShoppingBag, Zap,
  Truck, Tag, BadgePercent, ShieldCheck, CheckSquare, Square,
  TrendingDown, Gift
} from "lucide-react";
import { useState, useCallback, useMemo } from "react";
import { useAuth } from "@/lib/auth";
import api from "@/lib/api";
import dynamic from "next/dynamic";
import Image from "next/image";

const PriceHistoryChart = dynamic(() => import("./PriceHistoryChart"), { ssr: false });
const PriceAlertModal = dynamic(() => import("./PriceAlertModal"), { ssr: false });

/**
 * Product interface matching the orchestrator output schema.
 * Field names: price, originalPrice, discount, rating, reviews, image, product_link, aiScore
 */
export interface Product {
  title: string;
  brand: string;
  platform: string;
  price: number;
  originalPrice?: number;
  image: string;
  product_link?: string;
  buyLink?: string;
  isBestValue?: boolean;
  rating?: number;
  reviews?: number;
  discount?: number;
  aiScore?: number;
  badge?: string;
  badgeColor?: string;
  deliveryDays?: number;
  deliveryLabel?: string;
  sellerTrust?: number;
  hasCoupon?: boolean;
  couponCode?: string;
  cashback?: number;
  cashbackLabel?: string;
  priceHistory?: { day: string; price: number }[];
  price_history?: { price: number; platform: string; scraped_at: string }[];
  prices_by_platform?: Record<string, { price: number; url: string; discount: number }>;
  isSponsored?: boolean;
  inStock?: boolean;
}

interface ProductCardProps {
  product: Product;
  onCompare?: (product: Product) => void;
  isInCompare?: boolean;
}

const PLATFORM_STYLES: Record<string, string> = {
  amazon:   "badge-amazon",
  flipkart: "badge-flipkart",
  myntra:   "badge-myntra",
  ajio:     "badge-ajio",
  meesho:   "badge-meesho",
  puma:     "badge-puma",
  nike:     "badge-nike",
  adidas:   "badge-adidas",
};

/**
 * Compute AI score on the frontend for display.
 * ai_score = (discount * 0.4) + (rating * 10 * 0.35) + (review_normalized * 0.25)
 * Clamped 0-100.
 */
function computeAiScore(product: Product): number {
  const discount = product.discount || 0;
  const rating = product.rating || 0;
  const reviewCount = product.reviews || 0;
  const reviewNormalized = Math.min(reviewCount / 1000, 1.0) * 100;
  let raw = (discount * 0.4) + (rating * 10 * 0.35) + (reviewNormalized * 0.25);

  const brand = (product.brand || "").toLowerCase();
  const premiumBrands = ["nike", "adidas", "puma", "levi's", "zara", "h&m", "under armour", "reebok", "mango", "guess", "tommy hilfiger", "calvin klein"];
  const goodBrands = ["roadster", "hrx", "wrogn", "jack & jones", "only", "vero moda", "biba", "w"];
  
  if (premiumBrands.includes(brand)) {
    raw += 15;
  } else if (goodBrands.includes(brand)) {
    raw += 8;
  }

  return Math.max(0, Math.min(100, Math.round(raw)));
}

export default function ProductCard({ product, onCompare, isInCompare }: ProductCardProps) {
  const { isAuthenticated } = useAuth();
  const [isSaved, setIsSaved] = useState(false);
  const [imgLoaded, setImgLoaded] = useState(false);
  const [imgError, setImgError] = useState(false);
  const [isRedirecting, setIsRedirecting] = useState(false);
  const [couponCopied, setCouponCopied] = useState(false);
  const [showPriceHistory, setShowPriceHistory] = useState(false);

  const checkoutUrl = product.buyLink || product.product_link || "#";
  const platformKey = product.platform?.toLowerCase() || "default";
  const platformClass = PLATFORM_STYLES[platformKey] || "badge-default";

  // Use backend aiScore or compute client-side
  const aiScore = useMemo(() => {
    return product.aiScore || computeAiScore(product);
  }, [product]);

  // Convert price_history to chart format
  const chartData = useMemo(() => {
    if (product.priceHistory && product.priceHistory.length > 0) {
      return product.priceHistory;
    }
    if (product.price_history && product.price_history.length > 0) {
      return product.price_history.map((entry, i) => ({
        day: entry.platform || `Day ${i + 1}`,
        price: entry.price,
      }));
    }
    return null;
  }, [product.priceHistory, product.price_history]);

  const handleSave = useCallback(async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isAuthenticated) return alert("Please sign in to save items.");
    try {
      await api.post("/wishlist", {
        title: product.title, platform: product.platform,
        price: product.price, image: product.image,
        product_link: checkoutUrl,
      });
      setIsSaved(true);
    } catch (err: any) {
      if (err.response?.status === 400) setIsSaved(true);
    }
  }, [isAuthenticated, product, checkoutUrl]);

  const handleBuyClick = useCallback(() => {
    if (!checkoutUrl || checkoutUrl === "#") return;
    setIsRedirecting(true);
    setTimeout(() => {
      window.open(checkoutUrl, "_blank", "noopener,noreferrer");
      setIsRedirecting(false);
    }, 350);
  }, [checkoutUrl]);

  const handleCopyCoupon = useCallback((e: React.MouseEvent) => {
    e.stopPropagation();
    if (product.couponCode) {
      navigator.clipboard.writeText(product.couponCode);
      setCouponCopied(true);
      setTimeout(() => setCouponCopied(false), 2000);
    }
  }, [product.couponCode]);

  const scoreColor = aiScore >= 85 ? "text-cyan-400" :
                     aiScore >= 70 ? "text-green-400" : "text-amber-400";

  // Platform count badge
  const platformCount = product.prices_by_platform
    ? Object.keys(product.prices_by_platform).length
    : 1;

  return (
    <motion.div
      className="group relative flex flex-col glass-card overflow-hidden"
      style={{ minHeight: 520 }}
      whileHover={{ y: -4 }}
      transition={{ type: "spring", stiffness: 250, damping: 28 }}
      layout
    >
      {/* Ambient hover glow */}
      <div className="absolute inset-0 bg-gradient-to-br from-purple-600/5 to-cyan-600/5 opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none rounded-[20px]" />

      {/* ── Top Badges Row ─────────────────────────────────── */}
      <div className="absolute top-3 left-3 right-3 z-20 flex justify-between items-start pointer-events-none">
        <div className="flex flex-col gap-1.5">
          {/* Platform count badge */}
          {platformCount > 1 && (
            <motion.div
              initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-gradient-to-r from-emerald-600 to-teal-600 text-white text-[10px] font-black tracking-widest uppercase shadow-lg border border-white/20"
            >
              <Zap className="w-2.5 h-2.5" /> {platformCount} Platforms
            </motion.div>
          )}

          {/* AI Badge */}
          {product.badge && product.badgeColor && (
            <motion.div
              initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-gradient-to-r ${product.badgeColor} text-white text-[10px] font-black tracking-widest uppercase shadow-lg border border-white/20`}
            >
              <Zap className="w-2.5 h-2.5" /> {product.badge}
            </motion.div>
          )}

          {/* Sponsored */}
          {product.isSponsored && (
            <span className="px-2 py-0.5 rounded-full bg-amber-500/20 border border-amber-500/30 text-amber-400 text-[9px] font-bold uppercase tracking-wider">
              Sponsored
            </span>
          )}

          {/* AI Score pill */}
          <div className="flex items-center gap-1.5 px-2 py-1 rounded-md bg-black/70 backdrop-blur border border-white/10 w-fit">
            <span className="relative flex h-2 w-2">
              <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${aiScore >= 80 ? 'bg-cyan-400' : 'bg-purple-400'}`} />
              <span className={`relative inline-flex rounded-full h-2 w-2 ${aiScore >= 80 ? 'bg-cyan-500' : 'bg-purple-500'}`} />
            </span>
            <span className="text-[10px] font-semibold text-white/70">AI</span>
            <span className={`text-[11px] font-black ${scoreColor}`}>{aiScore}</span>
          </div>
        </div>

        {/* Right action buttons */}
        <div className="flex flex-col gap-2 pointer-events-auto">
          {/* Wishlist */}
          <button
            onClick={handleSave}
            className={`p-2 rounded-full bg-black/50 backdrop-blur border border-white/10 transition-all hover:bg-black/80 shadow-lg ${isSaved ? 'text-rose-400 border-rose-500/30' : 'text-white/70 hover:text-rose-400'}`}
          >
            <Heart className={`w-3.5 h-3.5 ${isSaved ? 'fill-rose-500 text-rose-500' : ''}`} />
          </button>

          {/* Price Alert */}
          <PriceAlertModal 
            product={product} 
            compact={true} 
            className="p-2 rounded-full bg-black/50 backdrop-blur border border-white/10 transition-all hover:bg-black/80 shadow-lg text-white/70 hover:text-emerald-400" 
          />

          {/* Compare */}
          {onCompare && (
            <button
              onClick={(e) => { e.stopPropagation(); onCompare(product); }}
              className={`p-2 rounded-full bg-black/50 backdrop-blur border transition-all hover:bg-black/80 shadow-lg ${isInCompare ? 'text-purple-400 border-purple-500/40 bg-purple-900/20' : 'text-white/60 border-white/10 hover:text-purple-400'}`}
              title={isInCompare ? "Remove from compare" : "Add to compare"}
            >
              {isInCompare ? <CheckSquare className="w-3.5 h-3.5" /> : <Square className="w-3.5 h-3.5" />}
            </button>
          )}
        </div>
      </div>

      {/* ── Product Image ─────────────────────────────────── */}
      <div className="relative h-[200px] bg-[#0a0a12] overflow-hidden flex-shrink-0">
        {!imgLoaded && !imgError && <div className="skeleton absolute inset-0" />}
        <img
          src={product.image || "/fallback-product.png"}
          alt={product.title}
          onLoad={() => setImgLoaded(true)}
          onError={(e) => {
             const target = e.target as HTMLImageElement;
             target.src = "/fallback-product.png";
             setImgError(true);
             setImgLoaded(true);
          }}
          className={`w-full h-full object-cover transition-all duration-700 group-hover:scale-[1.08] ${imgLoaded ? 'opacity-100' : 'opacity-0'}`}
          loading="lazy"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0d0d18] via-[#0d0d18]/10 to-transparent" />

        {/* Out of stock overlay */}
        {product.inStock === false && (
          <div className="absolute inset-0 bg-black/70 flex items-center justify-center">
            <span className="text-white font-bold text-sm px-4 py-2 rounded-lg bg-white/10 border border-white/20">
              Out of Stock
            </span>
          </div>
        )}
      </div>

      {/* ── Price History Modal ─────────────────────── */}
      <AnimatePresence>
        {showPriceHistory && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-[100] flex items-center justify-center bg-black/80 backdrop-blur-md p-4"
            onClick={(e) => { e.stopPropagation(); setShowPriceHistory(false); }}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 20 }}
              className="relative w-full max-w-2xl"
              onClick={(e) => e.stopPropagation()}
            >
              <button 
                onClick={() => setShowPriceHistory(false)}
                className="absolute -top-10 right-0 p-2 text-white hover:text-cyan-400 bg-white/10 rounded-full backdrop-blur-lg border border-white/20 transition-colors"
              >
                ✕
              </button>
              <PriceHistoryChart 
                productId={encodeURIComponent(product.buyLink || product.product_link || product.title)}
                currentPrice={product.price}
                title={product.title}
              />
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Content ────────────────────────────────────────── */}
      <div className="flex flex-col flex-1 p-4 gap-3">

        {/* Platform + Discount Row */}
        <div className="flex items-center justify-between">
          <span className={`px-2 py-0.5 rounded text-[10px] font-black uppercase tracking-wider ${platformClass}`}>
            {product.platform}
          </span>
          {(product.discount || 0) > 0 && (
            <span className="text-[11px] font-bold text-rose-400 flex items-center gap-0.5">
              <BadgePercent className="w-3 h-3" /> {product.discount}% off
            </span>
          )}
        </div>

        {/* Brand */}
        <p className="text-[11px] text-gray-500 font-medium -mb-1 truncate">{product.brand}</p>

        {/* Title */}
        <h3 className="text-[13px] text-gray-200 font-semibold leading-snug line-clamp-2 group-hover:text-white transition-colors" style={{ minHeight: 36 }}>
          {product.title}
        </h3>

        {/* Price Row */}
        <div className="flex items-end gap-2">
          <span className="text-2xl font-black text-white tracking-tight">
            ₹{(product.price || 0).toLocaleString('en-IN')}
          </span>
          {product.originalPrice && product.originalPrice > product.price && (
            <span className="text-xs text-gray-500 line-through mb-0.5">
              ₹{product.originalPrice.toLocaleString('en-IN')}
            </span>
          )}
        </div>

        {/* Platform Prices Breakdown */}
        {product.prices_by_platform && Object.keys(product.prices_by_platform).length > 1 && (
          <div className="flex flex-wrap gap-1.5">
            {Object.entries(product.prices_by_platform).map(([plat, info]) => (
              <a
                key={plat}
                href={info.url || "#"}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-white/5 border border-white/10 text-[10px] font-semibold text-gray-400 hover:text-white hover:border-white/20 transition-colors"
              >
                {plat}: ₹{(info.price || 0).toLocaleString('en-IN')}
              </a>
            ))}
          </div>
        )}

        {/* Ratings */}
        <div className="flex items-center gap-2">
          {(product.rating || 0) > 0 ? (
            <>
              <div className="flex items-center gap-1">
                <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
                <span className="text-xs font-bold text-white">{(product.rating || 0).toFixed(1)}</span>
              </div>
              <span className="w-1 h-1 rounded-full bg-gray-600" />
              <span className="text-[11px] text-gray-500">{(product.reviews || 0).toLocaleString('en-IN')} reviews</span>
            </>
          ) : (
            <div className="flex items-center gap-1">
              <Star className="w-3.5 h-3.5 text-gray-600" />
              <span className="text-[11px] text-gray-500 italic">No ratings yet</span>
            </div>
          )}
        </div>

        {/* Trust & Delivery Badges */}
        <div className="flex flex-wrap gap-1.5">
          {product.deliveryLabel && (
            <div className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-green-900/20 border border-green-500/20 text-green-400 text-[10px] font-semibold">
              <Truck className="w-3 h-3" /> {product.deliveryLabel}
            </div>
          )}
          {product.cashbackLabel && (
            <div className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-cyan-900/20 border border-cyan-500/20 text-cyan-400 text-[10px] font-semibold">
              <Gift className="w-3 h-3" /> {product.cashbackLabel}
            </div>
          )}
        </div>

        {/* Coupon Strip */}
        {product.hasCoupon && product.couponCode && (
          <button
            onClick={handleCopyCoupon}
            className="flex items-center justify-between px-3 py-1.5 rounded-lg border border-dashed border-purple-500/40 bg-purple-900/10 hover:bg-purple-900/20 transition-colors group/coupon"
          >
            <div className="flex items-center gap-2">
              <Tag className="w-3.5 h-3.5 text-purple-400" />
              <span className="text-[11px] text-purple-300 font-mono font-bold tracking-wider">
                {product.couponCode}
              </span>
            </div>
            <span className="text-[10px] text-purple-400/70 group-hover/coupon:text-purple-300 transition-colors font-semibold">
              {couponCopied ? "✓ Copied!" : "Tap to copy"}
            </span>
          </button>
        )}

        {/* ── Action Buttons ─────────────────────────────────── */}
        <div className="mt-auto pt-3 border-t border-white/5 space-y-2">
          {chartData && chartData.length > 0 && (
            <button
              onClick={(e) => { e.stopPropagation(); setShowPriceHistory(true); }}
              className="w-full py-2.5 rounded-lg bg-indigo-900/20 hover:bg-indigo-900/40 border border-indigo-500/30 text-indigo-300 text-xs font-bold transition-colors flex items-center justify-center gap-1.5"
            >
              <TrendingDown className="w-3.5 h-3.5" /> View Full Price Intelligence
            </button>
          )}
          
          <button
            onClick={handleBuyClick}
            disabled={isRedirecting || !checkoutUrl || checkoutUrl === "#"}
            className="btn-primary w-full py-2.5 flex items-center justify-center gap-2 text-sm disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isRedirecting ? (
              <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin relative z-10" />
            ) : (
              <>
                <ShoppingBag className="w-4 h-4 relative z-10" />
                <span className="relative z-10 font-bold">Buy Now</span>
                <ExternalLink className="w-3.5 h-3.5 relative z-10 opacity-70" />
              </>
            )}
          </button>
        </div>
      </div>
    </motion.div>
  );
}
