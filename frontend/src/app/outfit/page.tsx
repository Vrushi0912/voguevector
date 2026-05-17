"use client";

import { motion } from "framer-motion";
import { useState } from "react";
import { Sparkles, ArrowRight, Package } from "lucide-react";
import ProductCard from "@/components/ProductCard";

export default function OutfitGeneratorPage() {
  const [occasion, setOccasion] = useState('Casual');
  
  // Mock Outfit Data
  const outfit = {
    top: { title: "Oversized Beige T-Shirt", price: 25.00, platform: "Myntra", image: "https://images.unsplash.com/photo-1529374255404-311a2a4f1fd9?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80", rating: 4.8, reviews_count: 231, product_link: "#" },
    bottom: { title: "Dark Wash Straight Jeans", price: 45.99, platform: "Amazon", image: "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80", rating: 4.5, reviews_count: 512, product_link: "#" },
    shoes: { title: "Classic White Sneakers", price: 60.00, platform: "Flipkart", image: "https://images.unsplash.com/photo-1515955656352-a1fa3ffcd111?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80", rating: 4.9, reviews_count: 1024, product_link: "#" }
  };

  return (
    <div className="min-h-screen bg-[#0F0F13] p-8 md:p-16 text-white pt-24">
      {/* Hero Section */}
      <div className="max-w-4xl mx-auto text-center mb-16">
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[#F43F5E]/10 border border-[#F43F5E]/20 text-[#F43F5E] mb-6"
        >
          <Sparkles className="w-4 h-4" /> AI Style Assistant
        </motion.div>
        <motion.h1 
          className="text-4xl md:text-6xl font-bold mb-4"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          Your Perfect Outfit
        </motion.h1>
        <p className="text-[#94A3B8] text-lg max-w-2xl mx-auto">
          We combined color theory and category matching across multiple platforms to generate an outfit that pairs perfectly.
        </p>

        {/* Filters */}
        <div className="flex gap-4 justify-center mt-8">
          {['Casual', 'Formal', 'Party', 'Streetwear'].map(cat => (
            <button 
              key={cat}
              onClick={() => setOccasion(cat)}
              className={`px-6 py-2 rounded-full font-medium transition-all duration-300 ${occasion === cat ? 'bg-[#F43F5E] text-white shadow-[0_0_15px_rgba(244,63,94,0.4)]' : 'bg-[#1A1A24] border border-white/5 text-[#94A3B8] hover:text-white hover:border-white/20'}`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Outfit Combination UI */}
      <div className="max-w-6xl mx-auto flex flex-col lg:flex-row items-center gap-12 bg-[#1A1A24]/40 p-8 md:p-12 rounded-[2.5rem] border border-white/5">
        
        {/* Left column: Visual Stack */}
        <motion.div 
          className="flex-1 flex flex-col items-center gap-6 relative w-full lg:w-auto"
          initial={{ opacity: 0, x: -30 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6 }}
        >
           {/* Visual connection lines */}
           <div className="hidden lg:block absolute left-1/2 top-10 bottom-10 w-0.5 bg-gradient-to-b from-transparent via-white/10 to-transparent -z-10"></div>
           
           <div className="w-48 h-48 md:w-64 md:h-64 rounded-3xl overflow-hidden shadow-2xl border-4 border-[#1A1A24] z-10 hover:scale-105 transition-transform cursor-pointer">
             <img src={outfit.top.image} alt="Top" className="w-full h-full object-cover" />
           </div>
           
           <div className="flex gap-4 z-10 w-full justify-center">
             <div className="w-40 h-40 md:w-48 md:h-48 rounded-3xl overflow-hidden shadow-2xl border-4 border-[#1A1A24] hover:scale-105 transition-transform cursor-pointer">
               <img src={outfit.bottom.image} alt="Bottom" className="w-full h-full object-cover" />
             </div>
             <div className="w-32 h-32 md:w-40 md:h-40 rounded-3xl overflow-hidden shadow-2xl border-4 border-[#1A1A24] mt-8 hover:scale-105 transition-transform cursor-pointer">
               <img src={outfit.shoes.image} alt="Shoes" className="w-full h-full object-cover" />
             </div>
           </div>
        </motion.div>

        {/* Right column: Items List & Total */}
        <motion.div 
          className="flex-1 flex flex-col gap-6 w-full"
          initial={{ opacity: 0, x: 30 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6 }}
        >
           <h3 className="text-2xl font-bold flex items-center gap-3"><Package className="text-[#8B5CF6]" /> Outfit Breakdown</h3>
           
           <div className="space-y-4">
             {[outfit.top, outfit.bottom, outfit.shoes].map((item, i) => (
                <div key={i} className="flex bg-[#1A1A24] p-4 rounded-2xl border border-white/5 items-center gap-4 hover:border-[#8B5CF6]/30 transition-colors">
                  <div className="w-16 h-16 rounded-xl overflow-hidden shrink-0">
                    <img src={item.image} alt={item.title} className="w-full h-full object-cover" />
                  </div>
                  <div className="flex-1">
                    <h4 className="font-semibold text-white/90 truncate">{item.title}</h4>
                    <span className="text-sm text-[#94A3B8]">{item.platform}</span>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-[#06B6D4]">${item.price.toFixed(2)}</div>
                  </div>
                </div>
             ))}
           </div>

           <div className="mt-4 p-6 bg-gradient-to-br from-[#8B5CF6]/10 to-[#06B6D4]/10 rounded-2xl border border-[#8B5CF6]/20 flex justify-between items-center">
              <div>
                <div className="text-[#94A3B8] text-sm mb-1">Total Bundle Price</div>
                <div className="text-3xl font-bold text-white">${(outfit.top.price + outfit.bottom.price + outfit.shoes.price).toFixed(2)}</div>
              </div>
              <button className="bg-white text-black px-6 py-3 rounded-full font-bold flex items-center gap-2 hover:bg-gray-200 transition-colors">
                View All Deals <ArrowRight className="w-5 h-5" />
              </button>
           </div>
        </motion.div>

      </div>
    </div>
  );
}
