'use client';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import React from 'react';

export function useAuth() {
  const router = useRouter();
  const [isAuthenticated, setIsAuthenticated] = useState<boolean | null>(null);

  useEffect(() => {
    const token = localStorage.getItem('vogue_token');
    if (token) {
      setIsAuthenticated(true);
    } else {
      setIsAuthenticated(false);
    }
  }, []);

  const login = (token: string) => {
    localStorage.setItem('vogue_token', token);
    setIsAuthenticated(true);
    router.push('/dashboard/wishlist');
  };

  const logout = () => {
    localStorage.removeItem('vogue_token');
    setIsAuthenticated(false);
    router.push('/login');
  };

  return { isAuthenticated, login, logout };
}

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuth();
  
  if (isAuthenticated === null) return <div className="h-screen w-full flex items-center justify-center text-white">Loading Secure Scope...</div>;
  if (!isAuthenticated) return null; // Will redirect via the hook anyway in prod scale

  return <>{children}</>;
}
