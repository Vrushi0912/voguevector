import { ProtectedRoute } from '@/lib/auth';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <ProtectedRoute>
      <div className="flex h-screen bg-gray-950">
        <aside className="w-64 bg-gray-900 border-r border-gray-800 hidden md:block">
           <div className="p-6">
              <h2 className="text-xl font-bold text-white tracking-widest uppercase">VOGUEDASH</h2>
           </div>
           <nav className="mt-6 px-4 space-y-2">
             <a href="/dashboard/wishlist" className="block px-4 py-3 rounded-lg bg-gray-800 text-white font-medium">Wishlist</a>
             <a href="/search" className="block px-4 py-3 rounded-lg text-gray-400 hover:text-white hover:bg-gray-800/50">Smart Search</a>
           </nav>
        </aside>
        <main className="flex-1 overflow-y-auto">
          {children}
        </main>
      </div>
    </ProtectedRoute>
  );
}
