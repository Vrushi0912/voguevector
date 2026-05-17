"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { User, LogOut, Menu, X, Compass, Activity, DatabaseZap } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";

export default function Navbar() {
  const { logout, isAuthenticated } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const pathname = usePathname();

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20);
    };
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  const navLinks = [
    { name: "Engine", href: "/", icon: DatabaseZap },
    { name: "Explore", href: "/search?q=trending", icon: Compass },
    { name: "Analytics", href: "/dashboard", icon: Activity },
  ];

  return (
    <>
      <header 
        className={`fixed top-0 w-full z-50 transition-all duration-300 ${
          scrolled ? "bg-[#050508]/80 backdrop-blur-xl border-b border-white/5 py-4" : "bg-transparent py-6"
        }`}
      >
        <div className="max-w-[1400px] mx-auto px-6 lg:px-8">
          <nav className="flex items-center justify-between">
            {/* Logo */}
            <Link href="/" className="flex items-center gap-2.5 group">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-600 to-cyan-500 flex items-center justify-center relative shadow-lg shadow-purple-500/20 group-hover:shadow-cyan-500/40 transition-shadow">
                <span className="text-white font-black text-lg font-mono">V</span>
              </div>
              <span className="text-xl font-bold tracking-tight text-white hidden sm:block">
                Vogue<span className="text-purple-400">Vector</span>
              </span>
            </Link>

            {/* Desktop Navigation */}
            <div className="hidden md:flex items-center gap-1 bg-white/5 border border-white/5 rounded-full p-1 backdrop-blur-md">
              {navLinks.map((link) => {
                const isActive = pathname === link.href;
                const Icon = link.icon;
                return (
                  <Link
                    key={link.name}
                    href={link.href}
                    className={`relative px-4 py-2 rounded-full text-sm font-medium transition-all flex items-center gap-2 ${
                      isActive ? "text-white" : "text-gray-400 hover:text-white hover:bg-white/5"
                    }`}
                  >
                    <Icon className={`w-4 h-4 ${isActive ? 'text-purple-400' : ''}`} />
                    {link.name}
                    {isActive && (
                      <motion.div 
                        layoutId="navIndicator"
                        className="absolute inset-0 border border-white/10 bg-white/10 rounded-full -z-10"
                        transition={{ type: "spring", stiffness: 300, damping: 30 }}
                      />
                    )}
                  </Link>
                );
              })}
            </div>

            {/* Actions */}
            <div className="flex items-center gap-4">
              <div className="hidden sm:flex items-center">
                {isAuthenticated ? (
                  <div className="flex items-center gap-4">
                    <div className="flex items-center gap-2 text-sm font-medium text-gray-300">
                      <div className="w-8 h-8 rounded-full bg-purple-500/20 border border-purple-500/30 flex items-center justify-center text-purple-400">
                        <User className="w-4 h-4" />
                      </div>
                      <span className="hidden lg:block">Account</span>
                    </div>
                    <button
                      onClick={logout}
                      className="p-2 text-gray-400 hover:text-rose-400 transition-colors"
                      title="Logout"
                    >
                      <LogOut className="w-5 h-5" />
                    </button>
                  </div>
                ) : (
                  <div className="flex items-center gap-3">
                    <Link href="/login" className="text-sm font-semibold text-gray-300 hover:text-white transition-colors">
                      Sign In
                    </Link>
                    <Link href="/register" className="text-sm font-bold bg-white text-black px-4 py-2 rounded-full hover:bg-gray-200 transition-colors">
                      Get Access
                    </Link>
                  </div>
                )}
              </div>

              {/* Mobile Menu Toggle */}
              <button
                className="md:hidden p-2 text-gray-300 hover:text-white"
                onClick={() => setMobileMenuOpen(true)}
              >
                <Menu className="w-6 h-6" />
              </button>
            </div>
          </nav>
        </div>
      </header>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/60 backdrop-blur-md z-50 md:hidden"
              onClick={() => setMobileMenuOpen(false)}
            />
            <motion.div
              initial={{ x: "100%" }} animate={{ x: 0 }} exit={{ x: "100%" }}
              transition={{ type: "spring", bounce: 0, duration: 0.4 }}
              className="fixed right-0 top-0 bottom-0 w-[280px] bg-[#0d0d18] border-l border-white/10 z-50 p-6 flex flex-col md:hidden"
            >
              <div className="flex justify-end mb-8">
                <button
                  className="p-2 text-gray-400 hover:text-white rounded-full bg-white/5"
                  onClick={() => setMobileMenuOpen(false)}
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="flex flex-col gap-2 mb-8">
                {navLinks.map((link) => (
                  <Link
                    key={link.name}
                    href={link.href}
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-lg font-medium text-gray-300 hover:text-white py-3 px-4 rounded-xl hover:bg-white/5 flex items-center gap-3"
                  >
                    {(() => {
                      const Icon = link.icon;
                      return <Icon className="w-5 h-5 text-purple-400" />;
                    })()}
                    {link.name}
                  </Link>
                ))}
              </div>

              <div className="mt-auto pt-6 border-t border-white/10">
                {isAuthenticated ? (
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3 text-white">
                      <div className="w-10 h-10 rounded-full bg-purple-500/20 flex items-center justify-center text-purple-400">
                        <User className="w-5 h-5" />
                      </div>
                      <span className="font-medium">Account</span>
                    </div>
                    <button onClick={() => { logout(); setMobileMenuOpen(false); }} className="p-2 text-gray-400 hover:text-rose-400">
                      <LogOut className="w-5 h-5" />
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-col gap-3">
                    <Link href="/login" onClick={() => setMobileMenuOpen(false)} className="w-full py-3 text-center rounded-xl bg-white/10 text-white font-medium">Log In</Link>
                    <Link href="/register" onClick={() => setMobileMenuOpen(false)} className="w-full py-3 text-center rounded-xl bg-white text-black font-bold">Register</Link>
                  </div>
                )}
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </>
  );
}
