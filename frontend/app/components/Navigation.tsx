'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Compass, Search, BarChart3, Bell, Map, Settings, Home } from 'lucide-react';

export default function Navigation() {
  const pathname = usePathname();

  const navItems = [
    { name: 'Beranda', path: '/', icon: Home },
    { name: 'Cari', path: '/search', icon: Search },
    { name: 'Hasil', path: '/results', icon: BarChart3 },
    { name: 'Monitor', path: '/monitor', icon: Bell },
    { name: 'Itinerary', path: '/itinerary', icon: Map },
    { name: 'Pengaturan', path: '/settings', icon: Settings },
  ];

  return (
    <nav className="sticky top-0 z-40 bg-white/80 dark:bg-zinc-950/80 backdrop-blur-xl border-b border-zinc-200/80 dark:border-zinc-800/80 transition-all">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          {/* Brand Logo with 3D Depth */}
          <Link href="/" className="flex items-center gap-2.5 group">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 via-indigo-600 to-blue-500 text-white flex items-center justify-center shadow-lg shadow-blue-500/25 group-hover:scale-105 group-hover:rotate-3 transition-transform">
              <Compass className="w-5 h-5" />
            </div>
            <div>
              <span className="text-lg font-black tracking-tight text-zinc-900 dark:text-white flex items-center gap-1">
                Travel<span className="text-blue-600 dark:text-blue-400">OS</span>
              </span>
              <span className="block text-[9px] font-bold text-zinc-400 tracking-wider uppercase -mt-1">
                Smart Journey 3D
              </span>
            </div>
          </Link>

          {/* Desktop Nav Items */}
          <div className="hidden md:flex items-center space-x-1 p-1 bg-zinc-100/80 dark:bg-zinc-900/80 backdrop-blur rounded-2xl border border-zinc-200/50 dark:border-zinc-800/50">
            {navItems.map((item) => {
              const isActive = pathname === item.path;
              const Icon = item.icon;
              return (
                <Link
                  key={item.path}
                  href={item.path}
                  className={`inline-flex items-center gap-2 px-3.5 py-2 text-xs font-bold rounded-xl transition-all ${
                    isActive
                      ? 'bg-white dark:bg-zinc-800 text-blue-600 dark:text-blue-400 shadow-sm shadow-black/5 scale-[1.02]'
                      : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white hover:bg-zinc-200/50 dark:hover:bg-zinc-800/50'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{item.name}</span>
                </Link>
              );
            })}
          </div>

          {/* Mobile Quick Bar */}
          <div className="flex md:hidden items-center gap-1">
            <Link
              href="/itinerary"
              className="px-3 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-bold shadow-md flex items-center gap-1.5"
            >
              <Map className="w-3.5 h-3.5" />
              <span>Itinerary</span>
            </Link>
          </div>
        </div>
      </div>
    </nav>
  );
}
