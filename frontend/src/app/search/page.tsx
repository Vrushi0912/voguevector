"use client";

import { useState, useEffect, Suspense, useCallback, useRef } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import dynamic from "next/dynamic";
import ProductCard, { type Product } from "@/components/ProductCard";
const CompareDrawer = dynamic(() => import("@/components/CompareDrawer"), { ssr: false });
import SkeletonCard from "@/components/common/SkeletonCard";
import { motion, AnimatePresence } from "framer-motion";
import {
  SlidersHorizontal, SearchX, Sparkles, X, Filter, ChevronDown,
  ChevronUp, LayoutGrid, List, ArrowUpDown, Star, Truck, Tag, Zap
} from "lucide-react";
import api from "@/lib/api";

// ── Types ─────────────────────────────────────────────────────────────────────
interface Filters {
  brand: string;
  platform: string;
  category: string;
  sortBy: string;
  maxPrice: number;
  minRating: number;
  minDiscount: number;
  fastDelivery: boolean;
  hasCoupon: boolean;
}

interface FilterMeta {
  brands: string[];
  platforms: string[];
  categories: string[];
  price_range: { min: number; max: number };
  max_discount: number;
}

// ── Collapsible Section ─────────────────────────────────────────────────────
function FilterSection({ title, children, defaultOpen = true }: { title: string; children: React.ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border-b border-white/5 pb-4">
      <button
        onClick={() => setOpen(v => !v)}
        className="w-full flex items-center justify-between py-2 text-xs font-bold text-gray-400 uppercase tracking-wider hover:text-gray-200 transition-colors"
      >
        {title}
        {open ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="pt-2">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

// ── Sidebar ──────────────────────────────────────────────────────────────────
function Sidebar({
  filters, meta, setFilters, onClear
}: {
  filters: Filters;
  meta: FilterMeta;
  setFilters: React.Dispatch<React.SetStateAction<Filters>>;
  onClear: () => void;
}) {
  const set = <K extends keyof Filters>(k: K, v: Filters[K]) =>
    setFilters(f => ({ ...f, [k]: v }));

  const ratingOptions = [4.5, 4.0, 3.5, 3.0];
  const discountOptions = [10, 25, 40, 50];

  // Sort options matching backend sort_map keys
  const sortOptions = [
    { value: "lowest_price",      label: "Price: Low → High" },
    { value: "price_desc",        label: "Price: High → Low" },
    { value: "highest_ai_score",  label: "Highest AI Score" },
    { value: "highest_discount",  label: "Biggest Discount" },
    { value: "rating",            label: "Top Rated" },
    { value: "reviews",           label: "Most Reviews" },
  ];

  return (
    <div className="flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between py-1">
        <h3 className="text-base font-black text-white flex items-center gap-2">
          <Filter className="w-4 h-4 text-cyan-400" /> Filters
        </h3>
        <button onClick={onClear} className="text-xs text-purple-400 hover:text-purple-300 font-bold underline">
          Reset All
        </button>
      </div>

      {/* Sort */}
      <FilterSection title="Sort By">
        <select
          value={filters.sortBy}
          onChange={e => set("sortBy", e.target.value)}
          className="w-full bg-[#12121f] border border-white/10 rounded-xl px-3 py-2.5 text-sm text-white outline-none focus:border-purple-500/60 transition-colors cursor-pointer"
        >
          {sortOptions.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      </FilterSection>

      {/* Price Range */}
      <FilterSection title="Max Price">
        <div className="space-y-3">
          <div className="flex justify-between items-center">
            <span className="text-xs text-gray-500">Up to</span>
            <span className="text-sm font-black text-white font-mono">
              ₹{filters.maxPrice.toLocaleString("en-IN")}
            </span>
          </div>
          <input
            type="range"
            min={meta.price_range.min || 0}
            max={meta.price_range.max || 50000}
            step={100}
            value={filters.maxPrice}
            onChange={e => set("maxPrice", Number(e.target.value))}
          />
          <div className="flex justify-between text-[10px] text-gray-600 font-mono">
            <span>₹{(meta.price_range.min || 0).toLocaleString("en-IN")}</span>
            <span>₹{(meta.price_range.max || 50000).toLocaleString("en-IN")}</span>
          </div>
        </div>
      </FilterSection>

      {/* Min Rating */}
      <FilterSection title="Minimum Rating">
        <div className="flex flex-wrap gap-2">
          {ratingOptions.map(r => (
            <button
              key={r}
              onClick={() => set("minRating", filters.minRating === r ? 0 : r)}
              className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-bold border transition-all ${
                filters.minRating === r
                  ? "bg-amber-500/20 border-amber-500/40 text-amber-300"
                  : "bg-transparent border-white/10 text-gray-400 hover:border-white/20 hover:text-gray-200"
              }`}
            >
              <Star className="w-3 h-3" /> {r}+
            </button>
          ))}
        </div>
      </FilterSection>

      {/* Min Discount */}
      <FilterSection title="Min Discount">
        <div className="flex flex-wrap gap-2">
          {discountOptions.map(d => (
            <button
              key={d}
              onClick={() => set("minDiscount", filters.minDiscount === d ? 0 : d)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition-all ${
                filters.minDiscount === d
                  ? "bg-rose-500/20 border-rose-500/40 text-rose-300"
                  : "bg-transparent border-white/10 text-gray-400 hover:border-white/20 hover:text-gray-200"
              }`}
            >
              {d}%+
            </button>
          ))}
        </div>
      </FilterSection>

      {/* Platforms */}
      {meta.platforms.length > 0 && (
        <FilterSection title="Platform">
          <div className="flex flex-wrap gap-2">
            {["All", ...meta.platforms].map(pl => (
              <button
                key={pl}
                onClick={() => set("platform", pl)}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition-all ${
                  filters.platform === pl
                    ? "bg-white/10 border-white/30 text-white"
                    : "bg-transparent border-white/8 text-gray-500 hover:border-white/15 hover:text-gray-300"
                }`}
              >
                {pl}
              </button>
            ))}
          </div>
        </FilterSection>
      )}

      {/* Brands */}
      {meta.brands.length > 0 && (
        <FilterSection title="Brand" defaultOpen={false}>
          <div className="space-y-1.5 max-h-52 overflow-y-auto pr-1">
            {["All", ...meta.brands].map(b => {
              const isActive = filters.brand === b;
              return (
                <div
                  key={b}
                  role="button"
                  tabIndex={0}
                  onClick={() => set("brand", b)}
                  onKeyDown={(e) => e.key === "Enter" && set("brand", b)}
                  className="flex items-center gap-3 cursor-pointer group py-1 px-1.5 rounded-lg transition-colors hover:bg-white/5"
                >
                  <div className={`w-4 h-4 rounded border flex-shrink-0 flex items-center justify-center transition-all ${
                    isActive
                      ? "bg-purple-600 border-purple-500 shadow-[0_0_6px_rgba(147,51,234,0.4)]"
                      : "border-white/20 group-hover:border-purple-500/50"
                  }`}>
                    {isActive && (
                      <svg className="w-2.5 h-2.5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                        <polyline points="20 6 9 17 4 12" />
                      </svg>
                    )}
                  </div>
                  <span className={`text-sm truncate transition-colors select-none ${
                    isActive ? "text-white font-semibold" : "text-gray-400 group-hover:text-gray-200"
                  }`}>{b}</span>
                </div>
              );
            })}
          </div>
        </FilterSection>
      )}

      {/* Categories */}
      {meta.categories.length > 0 && (
        <FilterSection title="Category" defaultOpen={false}>
          <div className="space-y-1.5 max-h-44 overflow-y-auto pr-1">
            {["All", ...meta.categories].map(c => {
              const isActive = filters.category === c;
              return (
                <div
                  key={c}
                  role="button"
                  tabIndex={0}
                  onClick={() => set("category", c)}
                  onKeyDown={(e) => e.key === "Enter" && set("category", c)}
                  className="flex items-center gap-3 cursor-pointer group py-1 px-1.5 rounded-lg transition-colors hover:bg-white/5"
                >
                  <div className={`w-4 h-4 rounded border flex-shrink-0 flex items-center justify-center transition-all ${
                    isActive
                      ? "bg-cyan-600 border-cyan-500 shadow-[0_0_6px_rgba(6,182,212,0.4)]"
                      : "border-white/20 group-hover:border-cyan-500/50"
                  }`}>
                    {isActive && (
                      <svg className="w-2.5 h-2.5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                        <polyline points="20 6 9 17 4 12" />
                      </svg>
                    )}
                  </div>
                  <span className={`text-sm truncate transition-colors select-none ${
                    isActive ? "text-white font-semibold" : "text-gray-400 group-hover:text-gray-200"
                  }`}>{c}</span>
                </div>
              );
            })}
          </div>
        </FilterSection>
      )}

      {/* Quick Toggles */}
      <FilterSection title="Extras">
        <div className="space-y-3">
          {[
            { key: "fastDelivery", label: "Fast Delivery (≤2 days)", icon: Truck, color: "text-green-400" },
            { key: "hasCoupon",    label: "Has Coupon Code",          icon: Tag,   color: "text-purple-400" },
          ].map(({ key, label, icon: Icon, color }) => (
            <label key={key} className="flex items-center gap-3 cursor-pointer group">
              <div
                onClick={() => set(key as keyof Filters, !filters[key as keyof Filters] as any)}
                className={`w-9 h-5 rounded-full border transition-all flex items-center relative ${
                  filters[key as keyof Filters]
                    ? "bg-purple-600 border-purple-500"
                    : "bg-transparent border-white/20"
                }`}
              >
                <div className={`absolute w-3.5 h-3.5 rounded-full bg-white transition-all ${
                  filters[key as keyof Filters] ? "left-[18px]" : "left-[2px]"
                }`} />
              </div>
              <div className="flex items-center gap-1.5">
                <Icon className={`w-3.5 h-3.5 ${color}`} />
                <span className="text-xs text-gray-300 group-hover:text-white transition-colors">{label}</span>
              </div>
            </label>
          ))}
        </div>
      </FilterSection>
    </div>
  );
}

// ── Main Search Page ─────────────────────────────────────────────────────────
function SearchResultsContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const query = searchParams.get("q") || "";

  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [filtering, setFiltering] = useState(false);
  const [cacheHit, setCacheHit] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [aiStatus, setAiStatus] = useState("Initializing intelligence engines...");
  const [meta, setMeta] = useState<FilterMeta>({
    brands: [], platforms: [], categories: [],
    price_range: { min: 0, max: 50000 }, max_discount: 0
  });
  const [gridView, setGridView] = useState<"grid" | "list">("grid");
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);
  const [compareList, setCompareList] = useState<Product[]>([]);
  const [isComparePanelOpen, setIsComparePanelOpen] = useState(false);

  const initMaxPrice = useRef<null | number>(null);
  const hasInitialData = useRef(false);

  const [filters, setFilters] = useState<Filters>({
    brand: "All", platform: "All", category: "All",
    sortBy: "lowest_price", maxPrice: 50000,
    minRating: 0, minDiscount: 0,
    fastDelivery: false, hasCoupon: false,
  });

  // AI loading status cycling
  useEffect(() => {
    if (!loading) return;
    const msgs = [
      "Querying Amazon & Flipkart simultaneously...",
      "Extracting pricing metadata...",
      "Normalizing product schemas...",
      "Running Value Engineering model...",
      "Applying predictive analytics...",
      "Deduplicating results...",
      "Assigning AI scores...",
      "Almost there — finalizing...",
    ];
    let i = 0;
    const t = setInterval(() => { i++; if (i < msgs.length) setAiStatus(msgs[i]); }, 1400);
    return () => clearInterval(t);
  }, [loading]);

  // Elapsed timer while loading
  useEffect(() => {
    if (!loading) { setElapsed(0); return; }
    setElapsed(0);
    const t = setInterval(() => setElapsed(s => s + 1), 1000);
    return () => clearInterval(t);
  }, [loading]);

  const fetchResults = useCallback(async () => {
    if (!query) { setLoading(false); return; }

    // First load shows skeletons, subsequent filter changes show subtle indicator
    const isInitial = !hasInitialData.current;
    if (isInitial) {
      setLoading(true);
      setCacheHit(false);
    } else {
      setFiltering(true);
    }

    const startTime = performance.now();

    try {
      const params = new URLSearchParams({ query, sort_by: filters.sortBy });
      if (filters.brand !== "All")    params.append("brand",    filters.brand);
      if (filters.platform !== "All") params.append("platform", filters.platform);
      if (filters.category !== "All") params.append("category", filters.category.toLowerCase());
      // Only send max_price if user has explicitly moved the slider below ceiling
      const ceiling = initMaxPrice.current || 50000;
      if (filters.maxPrice < ceiling) {
        params.append("max_price", String(filters.maxPrice));
      }
      if (filters.minRating > 0)      params.append("min_rating",  String(filters.minRating));
      if (filters.minDiscount > 0)    params.append("min_discount", String(filters.minDiscount));
      if (filters.fastDelivery)       params.append("fast_delivery", "true");
      if (filters.hasCoupon)          params.append("has_coupon", "true");

      const res = await api.get(`/search?${params}`);
      if (res.data.status === "success") {
        const roundtrip = performance.now() - startTime;
        // If response came back in < 3s it was likely a cache hit
        if (isInitial && roundtrip < 3000) setCacheHit(true);
        setProducts(res.data.data || res.data.results || []);
        const fm: FilterMeta = res.data.filters;
        if (fm) {
          setMeta(fm);
          // Set max price slider ceiling once on first successful fetch
          if (initMaxPrice.current === null && fm.price_range.max > 0) {
            initMaxPrice.current = fm.price_range.max;
            setFilters(f => ({ ...f, maxPrice: fm.price_range.max }));
          }
        }
        hasInitialData.current = true;
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
      setFiltering(false);
    }
  }, [query, filters.brand, filters.platform, filters.category, filters.sortBy,
      filters.maxPrice, filters.minRating, filters.minDiscount, filters.fastDelivery, filters.hasCoupon]);

  // Debounced re-fetch on filter change
  useEffect(() => {
    const t = setTimeout(fetchResults, 380);
    return () => clearTimeout(t);
  }, [fetchResults]);

  const clearFilters = () => {
    const ceiling = initMaxPrice.current || meta.price_range.max || 50000;
    setFilters({
      brand: "All", platform: "All", category: "All",
      sortBy: "lowest_price", maxPrice: ceiling,
      minRating: 0, minDiscount: 0, fastDelivery: false, hasCoupon: false,
    });
  };

  // Compare logic (max 3)
  const handleCompare = (p: Product) => {
    setCompareList(prev => {
      const exists = prev.findIndex(x => x.title === p.title && x.platform === p.platform);
      if (exists !== -1) {
        const newList = prev.filter((_, i) => i !== exists);
        if (newList.length === 0) setIsComparePanelOpen(false);
        return newList;
      }
      if (prev.length >= 3) return prev;
      const newList = [...prev, p];
      if (newList.length === 3) setIsComparePanelOpen(true);
      return newList;
    });
  };

  // Active filter count
  const activeFilterCount = [
    filters.brand !== "All", filters.platform !== "All", filters.category !== "All",
    filters.minRating > 0, filters.minDiscount > 0,
    filters.fastDelivery, filters.hasCoupon,
    initMaxPrice.current !== null && filters.maxPrice < (initMaxPrice.current || 50000),
  ].filter(Boolean).length;

  return (
    <div className="relative min-h-screen bg-[#050508] pb-32">
      {/* Background */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none z-0">
        <div className="absolute top-0 right-0 w-[700px] h-[500px] bg-purple-900/5 rounded-full blur-[180px]" />
        <div className="absolute bottom-0 left-0 w-[600px] h-[500px] bg-cyan-900/5 rounded-full blur-[160px]" />
      </div>

      <div className="relative z-10 max-w-[1440px] mx-auto px-4 lg:px-8 pt-6">

        {/* ── Header ─────────────────────────────────────────── */}
        <div className="flex items-start justify-between mb-6 gap-4 pb-5 border-b border-white/5">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-purple-500/10 border border-purple-500/20 text-purple-300 text-xs font-bold uppercase tracking-wider">
                <Sparkles className="w-3 h-3" /> AI Engine Active
              </span>
              {!loading && (
                <span className="text-xs text-gray-500">
                  {products.length} result{products.length !== 1 ? "s" : ""}
                </span>
              )}
            </div>
            <h1 className="text-2xl md:text-3xl font-black text-white tracking-tight">
              Results for{" "}
              <span className="gradient-text-primary">&quot;{query}&quot;</span>
            </h1>
          </div>

          <div className="flex items-center gap-2 mt-1 shrink-0">
            {/* Grid/List toggle */}
            <div className="hidden sm:flex items-center bg-white/5 border border-white/10 rounded-xl p-1">
              <button
                onClick={() => setGridView("grid")}
                className={`p-1.5 rounded-lg transition-colors ${gridView === "grid" ? "bg-white/10 text-white" : "text-gray-500 hover:text-gray-300"}`}
              >
                <LayoutGrid className="w-4 h-4" />
              </button>
              <button
                onClick={() => setGridView("list")}
                className={`p-1.5 rounded-lg transition-colors ${gridView === "list" ? "bg-white/10 text-white" : "text-gray-500 hover:text-gray-300"}`}
              >
                <List className="w-4 h-4" />
              </button>
            </div>

            {/* Mobile filter button */}
            <button
              onClick={() => setMobileFiltersOpen(true)}
              className="lg:hidden flex items-center gap-2 px-4 py-2 bg-white/5 border border-white/10 rounded-xl text-sm font-semibold text-white"
            >
              <SlidersHorizontal className="w-4 h-4" />
              Filters
              {activeFilterCount > 0 && (
                <span className="ml-1 px-1.5 py-0 rounded-full bg-purple-600 text-white text-[10px] font-black">
                  {activeFilterCount}
                </span>
              )}
            </button>
          </div>
        </div>

        <div className="flex gap-8 items-start">

          {/* ── Desktop Sidebar ──────────────────────────────── */}
          <div className="hidden lg:block w-[240px] shrink-0 sticky top-24">
            <div className="glass-card p-5">
              <Sidebar filters={filters} meta={meta} setFilters={setFilters} onClear={clearFilters} />
            </div>
          </div>

          {/* ── Mobile Sidebar Drawer ──────────────────────── */}
          <AnimatePresence>
            {mobileFiltersOpen && (
              <>
                <motion.div
                  initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                  className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 lg:hidden"
                  onClick={() => setMobileFiltersOpen(false)}
                />
                <motion.div
                  initial={{ x: "-100%" }} animate={{ x: 0 }} exit={{ x: "-100%" }}
                  transition={{ type: "spring", bounce: 0, duration: 0.35 }}
                  className="fixed left-0 top-0 bottom-0 w-[300px] bg-[#0d0d18] border-r border-white/10 z-50 p-5 overflow-y-auto"
                >
                  <div className="flex justify-end mb-4">
                    <button
                      onClick={() => setMobileFiltersOpen(false)}
                      className="p-2 bg-white/5 rounded-full text-gray-400 hover:text-white"
                    >
                      <X className="w-5 h-5" />
                    </button>
                  </div>
                  <Sidebar filters={filters} meta={meta} setFilters={setFilters} onClear={clearFilters} />
                  <div className="pt-4">
                    <button
                      onClick={() => setMobileFiltersOpen(false)}
                      className="btn-primary w-full py-3 text-sm font-bold relative z-10"
                    >
                      View {products.length} Results
                    </button>
                  </div>
                </motion.div>
              </>
            )}
          </AnimatePresence>

          {/* ── Product Grid ─────────────────────────────────── */}
          <div className="flex-1 min-w-0">

            {/* AI Status Banner */}
            {(loading || filtering) && (
              <motion.div
                initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}
                className="flex items-center gap-3 px-5 py-3.5 rounded-2xl bg-gradient-to-r from-purple-900/20 to-[#12121f] border border-purple-500/20 mb-6"
              >
                <span className="relative flex h-3 w-3">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-3 w-3 bg-cyan-500" />
                </span>
                <span className="text-sm text-purple-200 font-medium">{loading ? aiStatus : "Applying filters..."}</span>
                {loading && elapsed > 0 && (
                  <span className="ml-1 text-xs text-purple-400/70 font-mono">{elapsed}s</span>
                )}
                <span className="ml-auto text-[10px] text-purple-400/60 font-black uppercase tracking-widest hidden sm:block">
                  VogueVector AI
                </span>
              </motion.div>
            )}

            {/* Cache-hit instant badge */}
            {!loading && cacheHit && products.length > 0 && (
              <motion.div
                initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/20 mb-4 w-fit"
              >
                <Zap className="w-3.5 h-3.5 text-emerald-400" />
                <span className="text-xs font-bold text-emerald-300">Instant results from cache</span>
              </motion.div>
            )}

            {loading ? (
              <div className={`grid gap-4 ${gridView === "grid"
                ? "grid-cols-1 sm:grid-cols-2 xl:grid-cols-3"
                : "grid-cols-1"}`}
              >
                {Array.from({ length: 9 }).map((_, i) => <SkeletonCard key={i} />)}
              </div>
            ) : products.length === 0 ? (
              <motion.div
                initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }}
                className="glass-card flex flex-col items-center justify-center py-28 text-center"
              >
                <div className="p-5 rounded-full bg-white/5 border border-white/10 mb-5">
                  <SearchX className="w-10 h-10 text-gray-500" />
                </div>
                <h3 className="text-xl font-bold text-white mb-2">No products found</h3>
                <p className="text-sm text-gray-400 max-w-xs">
                  Broaden your filters or try a different query.
                </p>
                <button
                  onClick={clearFilters}
                  className="mt-6 px-6 py-2.5 rounded-xl bg-white/10 hover:bg-white/15 text-sm font-semibold text-white transition-colors"
                >
                  Reset Filters
                </button>
              </motion.div>
            ) : (
              <motion.div
                className={`grid gap-4 ${gridView === "grid"
                  ? "grid-cols-1 sm:grid-cols-2 xl:grid-cols-3"
                  : "grid-cols-1"}`}
                initial="hidden"
                animate="visible"
                variants={{ visible: { transition: { staggerChildren: 0.04 } } }}
              >
                {products.map((product, idx) => (
                  <motion.div
                    key={`${product.title}-${product.platform}-${idx}`}
                    variants={{
                      hidden: { opacity: 0, y: 16 },
                      visible: { opacity: 1, y: 0, transition: { duration: 0.3 } }
                    }}
                  >
                    <ProductCard
                      product={product}
                      onCompare={handleCompare}
                      isInCompare={compareList.some(p => p.title === product.title && p.platform === product.platform)}
                    />
                  </motion.div>
                ))}
              </motion.div>
            )}
          </div>
        </div>
      </div>

      {/* ── Floating Compare Bar ─────────────────────────────────── */}
      <AnimatePresence>
        {compareList.length > 0 && !isComparePanelOpen && (
          <motion.div
            initial={{ y: 100, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 100, opacity: 0 }}
            className="fixed bottom-6 left-1/2 -translate-x-1/2 z-[60] bg-[#12121e]/95 backdrop-blur-xl border border-white/10 rounded-3xl shadow-[0_20px_40px_rgba(0,0,0,0.5)] p-2.5 flex items-center gap-4"
          >
            <div className="flex -space-x-3 px-2">
              {compareList.map((p, i) => (
                <div key={i} className="relative w-10 h-10 rounded-full border-2 border-[#12121e] overflow-hidden bg-black/50 z-10" style={{ zIndex: 10 - i }}>
                  <img src={p.image || "/fallback-product.png"} alt={p.title} className="w-full h-full object-cover" />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/40 to-transparent" />
                </div>
              ))}
              {Array.from({ length: 3 - compareList.length }).map((_, i) => (
                <div key={`empty-${i}`} className="w-10 h-10 rounded-full border-2 border-[#12121e] bg-white/5 border-dashed flex items-center justify-center" style={{ zIndex: 0 }}>
                  <span className="text-[10px] text-gray-500 font-bold">?</span>
                </div>
              ))}
            </div>
            
            <div className="flex flex-col">
              <span className="text-xs font-bold text-white">Compare Products</span>
              <span className="text-[10px] font-semibold text-purple-400">{compareList.length}/3 Selected</span>
            </div>

            <div className="flex items-center gap-2 ml-2">
              <button
                onClick={() => { setCompareList([]); setIsComparePanelOpen(false); }}
                className="px-3 py-1.5 rounded-lg text-xs font-bold text-gray-400 hover:text-rose-400 hover:bg-white/5 transition-colors"
              >
                Clear
              </button>
              <button
                onClick={() => setIsComparePanelOpen(true)}
                className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-purple-600 to-cyan-600 text-white text-xs font-black shadow-lg hover:shadow-cyan-500/25 transition-all flex items-center gap-1.5"
              >
                Compare Now <ArrowUpDown className="w-3.5 h-3.5" />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Compare Panel (Slideover) ─────────────────────────────────── */}
      {isComparePanelOpen && compareList.length > 0 && (
        <CompareDrawer
          products={compareList}
          onRemove={(i) => {
            setCompareList(prev => {
              const newList = prev.filter((_, idx) => idx !== i);
              if (newList.length === 0) setIsComparePanelOpen(false);
              return newList;
            });
          }}
          onClear={() => {
            setCompareList([]);
            setIsComparePanelOpen(false);
          }}
        />
      )}
    </div>
  );
}

export default function SearchResults() {
  return (
    <Suspense fallback={
      <div className="min-h-screen bg-[#050508] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 border-2 border-purple-500/30 border-t-purple-500 rounded-full animate-spin" />
          <p className="text-gray-500 text-sm font-medium animate-pulse">Loading AI Engine...</p>
        </div>
      </div>
    }>
      <SearchResultsContent />
    </Suspense>
  );
}
