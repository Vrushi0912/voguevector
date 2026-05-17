"use client";

import { Search, Sparkles, TrendingUp, ShieldCheck, Zap, ArrowRight, Activity, Clock } from 'lucide-react';
import { motion } from 'framer-motion';
import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import api from '@/lib/api';

export default function Home() {
  const [searchQuery, setSearchQuery] = useState('');
  const [trending, setTrending] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const router = useRouter();

  useEffect(() => {
    // Fetch generic trending items
    api.get('/search/trending').then(res => {
      if (res.data?.data) {
        setTrending(res.data.data.slice(0, 4));
      }
    }).catch(console.error);
  }, []);

  useEffect(() => {
    if (searchQuery.length > 2) {
      const delay = setTimeout(() => {
        api.get(`/search/suggestions?q=${encodeURIComponent(searchQuery)}`).then(res => {
          if (res.data?.suggestions) {
            setSuggestions(res.data.suggestions);
            setShowSuggestions(true);
          }
        }).catch(console.error);
      }, 300);
      return () => clearTimeout(delay);
    } else {
      setSuggestions([]);
      setShowSuggestions(false);
    }
  }, [searchQuery]);

  const handleSearch = (e: React.FormEvent, queryOverride?: string) => {
    if (e) e.preventDefault();
    const q = queryOverride || searchQuery;
    if (q.trim()) {
      router.push(`/search?q=${encodeURIComponent(q)}`);
    }
  };

  return (
    <div className="relative min-h-screen mesh-bg flex flex-col items-center pt-16 md:pt-28 pb-20">
      
      {/* Background Decorators */}
      <div className="absolute inset-0 z-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-1/4 w-[400px] h-[400px] bg-purple-600/10 rounded-full blur-[120px] animate-blob mix-blend-screen" />
        <div className="absolute top-1/3 right-1/4 w-[500px] h-[500px] bg-cyan-600/10 rounded-full blur-[120px] animate-blob mix-blend-screen" style={{ animationDelay: '2s' }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] border border-white/5 rounded-full opacity-20" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[1200px] h-[1200px] border border-white/5 rounded-full opacity-10" />
      </div>

      <div className="max-w-6xl mx-auto px-4 sm:px-6 w-full relative z-10 flex flex-col items-center text-center">
        
        {/* Status Badge */}
        <motion.div 
           initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}
           className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/5 border border-white/10 text-xs font-semibold text-gray-300 mb-8 backdrop-blur-md"
        >
           <span className="relative flex h-2 w-2">
             <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
             <span className="relative inline-flex rounded-full h-2 w-2 bg-cyan-500"></span>
           </span>
           AI Aggregation Engine Live
        </motion.div>

        {/* Hero Title */}
        <motion.h1 
          className="text-5xl md:text-7xl font-black tracking-tight mb-6 leading-tight text-white max-w-4xl"
          initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}
        >
          Discover Fashion with <br />
          <span className="gradient-text-primary">Machine Intelligence.</span>
        </motion.h1>
        
        <motion.p 
          className="text-lg md:text-xl text-gray-400 mb-12 max-w-2xl font-medium"
          initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}
        >
          Stop browsing 5 different apps. We aggregate, analyze, and rank products across all major platforms to find you the best deal instantly.
        </motion.p>

        {/* Search Bar */}
        <motion.div 
          className="w-full max-w-3xl relative mb-16"
          initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}
        >
          <form onSubmit={(e) => handleSearch(e)} className="relative group">
            <div className="absolute -inset-1 bg-gradient-to-r from-purple-600 via-cyan-500 to-purple-600 rounded-2xl blur-lg opacity-30 group-hover:opacity-50 transition duration-1000 group-hover:duration-200"></div>
            <div className="relative flex items-center bg-[#0d0d18]/90 border border-white/10 rounded-2xl shadow-2xl backdrop-blur-xl focus-within:border-cyan-500/50 transition-colors">
              <div className="pl-6 pr-3 py-4 flex items-center justify-center">
                 <Search className="text-gray-400 w-6 h-6" />
              </div>
              <input 
                type="text" 
                placeholder="Search for 'Nike Air Max' or 'Urban Black Dress'..." 
                className="flex-1 bg-transparent border-none outline-none text-white text-lg placeholder:text-gray-500 py-5 w-full"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onFocus={() => { if(suggestions.length > 0) setShowSuggestions(true); }}
                onBlur={() => setTimeout(() => setShowSuggestions(false), 200)}
                required
              />
              <div className="pr-3 pl-2 py-3">
                <button type="submit" className="bg-white hover:bg-gray-200 text-gray-950 px-6 py-3 rounded-xl font-bold transition-all flex items-center gap-2 group/btn">
                  <span className="hidden sm:inline">Search</span>
                  <ArrowRight className="w-5 h-5 group-hover/btn:translate-x-1 transition-transform" />
                </button>
              </div>
            </div>
          </form>

          {/* Autocomplete Dropdown */}
          {showSuggestions && suggestions.length > 0 && (
            <motion.div 
              initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
              className="absolute top-full left-0 right-0 mt-3 bg-[#12121f]/95 backdrop-blur-xl border border-white/10 rounded-2xl overflow-hidden shadow-[0_20px_50px_rgba(0,0,0,0.5)] z-50 text-left"
            >
              <div className="px-4 py-3 border-b border-white/5 text-xs font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-2">
                <Sparkles className="w-3 h-3 text-purple-400" /> AI Suggestions
              </div>
              <ul>
                {suggestions.map((s: string, i: number) => (
                  <li key={i}>
                    <button 
                      onClick={() => { setSearchQuery(s); handleSearch(null as any, s); }}
                      className="w-full text-left px-5 py-3.5 text-gray-300 hover:text-white hover:bg-white/5 flex items-center gap-3 transition-colors"
                    >
                      <Search className="w-4 h-4 text-gray-500" />
                      {s}
                    </button>
                  </li>
                ))}
              </ul>
            </motion.div>
          )}
        </motion.div>

        {/* Feature Highlights */}
        <motion.div 
          className="grid grid-cols-1 md:grid-cols-3 gap-6 w-full max-w-5xl text-left"
          initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5 }}
        >
          <div className="glass-card p-8 group cursor-default">
            <div className="w-12 h-12 bg-purple-500/10 border border-purple-500/20 rounded-2xl flex items-center justify-center mb-6 group-hover:scale-110 group-hover:rotate-3 transition-transform neon-violet">
              <Zap className="w-6 h-6 text-purple-400" />
            </div>
            <h3 className="text-xl font-bold mb-3 text-white">Value Engineering</h3>
            <p className="text-gray-400 text-sm leading-relaxed">Our AI infrastructure evaluates millions of parameters to rank items based on sheer structural price efficiency.</p>
          </div>
          
          <div className="glass-card p-8 group cursor-default">
            <div className="w-12 h-12 bg-cyan-500/10 border border-cyan-500/20 rounded-2xl flex items-center justify-center mb-6 group-hover:scale-110 group-hover:-rotate-3 transition-transform neon-cyan">
              <Activity className="w-6 h-6 text-cyan-400" />
            </div>
            <h3 className="text-xl font-bold mb-3 text-white">Cross Platform</h3>
            <p className="text-gray-400 text-sm leading-relaxed">Simultaneously query databases from Amazon, Flipkart, Myntra, and more to compare exact matches.</p>
          </div>
          
          <div className="glass-card p-8 group cursor-default">
            <div className="w-12 h-12 bg-rose-500/10 border border-rose-500/20 rounded-2xl flex items-center justify-center mb-6 group-hover:scale-110 group-hover:rotate-3 transition-transform neon-rose">
              <ShieldCheck className="w-6 h-6 text-rose-400" />
            </div>
            <h3 className="text-xl font-bold mb-3 text-white">Verified Deals</h3>
            <p className="text-gray-400 text-sm leading-relaxed">We filter out fake discounts and manipulated reviews to ensure you only see genuine, high-quality offers.</p>
          </div>
        </motion.div>

        {/* Trending Section */}
        {trending.length > 0 && (
          <motion.div 
            className="w-full max-w-5xl mt-24 text-left"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.7 }}
          >
            <div className="flex items-center gap-3 mb-8">
              <div className="p-2 bg-white/5 rounded-lg border border-white/10">
                 <TrendingUp className="w-5 h-5 text-cyan-400" />
              </div>
              <h2 className="text-2xl font-bold text-white tracking-tight">Trending Categories</h2>
            </div>
            
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {trending.map((item: any, i: number) => (
                <div 
                  key={i} 
                  onClick={() => handleSearch(null as any, item.name)}
                  className="glass-card overflow-hidden cursor-pointer group p-1"
                >
                  <div className="relative h-32 rounded-[16px] overflow-hidden mb-3">
                    <img src={item.image} alt={item.name} className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110 opacity-70 group-hover:opacity-100" />
                    <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent" />
                    <div className="absolute bottom-3 left-3 flex items-center gap-1.5 px-2 py-0.5 rounded bg-black/60 backdrop-blur text-[10px] font-bold text-green-400 border border-white/10">
                      <TrendingUp className="w-3 h-3" /> {item.trend}
                    </div>
                  </div>
                  <div className="px-3 pb-3">
                    <h4 className="text-sm font-semibold text-white group-hover:text-cyan-400 transition-colors truncate">{item.name}</h4>
                    <p className="text-[11px] text-gray-500">{item.searches.toLocaleString()} active queries</p>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
        )}

      </div>
    </div>
  );
}
