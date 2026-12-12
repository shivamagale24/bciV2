import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  BedDouble,
  Brain,
  CalendarDays,
  CreditCard,
  LayoutDashboard,
  LogOut,
  Menu,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export const DISCLAIMER_TEXT =
  "Academic prototype. Not a medical device. No diagnosis or clinical decision-making.";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, roles: ["admin", "staff", "technical_operator"] },
  { to: "/patients", label: "Patients", icon: Users, roles: ["staff"] },
  { to: "/appointments", label: "Appointments", icon: CalendarDays, roles: ["staff"] },
  { to: "/icu-beds", label: "ICU Beds", icon: BedDouble, roles: ["staff"] },
  { to: "/billing", label: "Billing", icon: CreditCard, roles: ["staff"] },
  { to: "/bci", label: "BCI Processing", icon: Brain, roles: ["technical_operator"] },
  { to: "/users", label: "Users & System", icon: ShieldCheck, roles: ["admin"] },
];

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const visibleNav = NAV_ITEMS.filter((item) => item.roles.includes(user?.role));

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <div className="flex flex-1">
        {/* Desktop Sidebar */}
        <aside className="hidden md:flex md:w-64 md:flex-col bg-slate-900 text-slate-100">
          <div className="flex items-center gap-2.5 px-6 py-5 border-b border-slate-800">
            <Activity className="w-6 h-6 text-cyan-400" />
            <div>
              <div className="font-bold text-lg tracking-tight">NeuroCare-BCI</div>
              <div className="text-xs text-slate-400">Smart Hospital Prototype</div>
            </div>
          </div>

          <nav className="flex-1 px-3 py-4 space-y-1">
            {visibleNav.map((item) => {
              const Icon = item.icon;
              const active = location.pathname === item.to;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                    active
                      ? "bg-cyan-600 text-white"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="p-4 border-t border-slate-800 text-xs text-slate-400">
            <div className="font-medium text-slate-200">{user?.username}</div>
            <div className="uppercase tracking-wider text-cyan-400 mt-0.5">{user?.role}</div>
            <button
              onClick={handleLogout}
              className="mt-3 w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 transition"
            >
              <LogOut className="w-4 h-4" />
              Sign out
            </button>
          </div>
        </aside>

        {/* Main Content */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* Top Bar (mobile & context bar) */}
          <header className="bg-white border-b border-slate-200 px-4 md:px-8 py-3 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label="Toggle navigation"
                onClick={() => setMobileOpen(!mobileOpen)}
                className="md:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
              >
                {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
              <span className="text-sm font-semibold text-slate-700 md:hidden">NeuroCare-BCI</span>
              <span className="hidden md:inline-block text-xs px-2.5 py-1 rounded-full bg-cyan-50 text-cyan-800 font-medium border border-cyan-200">
                Offline Academic Research Prototype
              </span>
            </div>
            <div className="flex items-center gap-3 text-sm">
              <span className="text-slate-600">
                Signed in as <strong className="text-slate-900">{user?.username}</strong>
              </span>
              <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-xs">
                {user?.role}
              </span>
            </div>
          </header>

          {/* Mobile Drawer */}
          {mobileOpen && (
            <div className="md:hidden bg-slate-900 text-slate-100 px-4 py-3 space-y-1">
              {visibleNav.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    onClick={() => setMobileOpen(false)}
                    className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm hover:bg-slate-800"
                  >
                    <Icon className="w-4 h-4" />
                    {item.label}
                  </Link>
                );
              })}
              <button
                onClick={handleLogout}
                className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-rose-300 hover:bg-slate-800"
              >
                <LogOut className="w-4 h-4" />
                Sign out
              </button>
            </div>
          )}

          <main className="flex-1 p-4 md:p-8 max-w-7xl w-full mx-auto">{children}</main>
        </div>
      </div>

      {/* Persistent Disclaimer Footer */}
      <footer className="bg-slate-100 border-t border-slate-200 py-3 px-4 text-center text-xs text-slate-600">
        {DISCLAIMER_TEXT}
      </footer>
    </div>
  );
}
