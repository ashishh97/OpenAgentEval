import { NavLink } from "react-router-dom";
import {
  BarChart3,
  BookOpen,
  Database,
  FlaskConical,
  Home,
  Key,
  LogOut,
  MessageSquare,
  Settings,
  Zap,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuthStore } from "@/store/auth";

const nav = [
  { to: "/", icon: Home, label: "Dashboard" },
  { to: "/experiments", icon: FlaskConical, label: "Experiments" },
  { to: "/datasets", icon: Database, label: "Datasets" },
  { to: "/prompts", icon: MessageSquare, label: "Prompts" },
  { to: "/leaderboard", icon: BarChart3, label: "Leaderboard" },
  { to: "/providers", icon: Zap, label: "Providers" },
  { to: "/api-keys", icon: Key, label: "API Keys" },
  { to: "/docs", icon: BookOpen, label: "API Docs" },
];

export function Sidebar() {
  const { user, logout } = useAuthStore();

  return (
    <aside className="fixed left-0 top-0 h-screen w-16 hover:w-56 transition-all duration-200 bg-card border-r border-border flex flex-col z-50 group overflow-hidden">
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 py-5 border-b border-border">
        <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center flex-shrink-0">
          <FlaskConical className="w-4 h-4 text-primary-foreground" />
        </div>
        <span className="font-bold text-sm whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity">
          OpenAgentEval
        </span>
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-4 space-y-1">
        {nav.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 px-4 py-2.5 mx-2 rounded-md text-sm transition-colors",
                isActive
                  ? "bg-primary/10 text-primary font-medium"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground"
              )
            }
          >
            <Icon className="w-4 h-4 flex-shrink-0" />
            <span className="whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity">
              {label}
            </span>
          </NavLink>
        ))}
      </nav>

      {/* User */}
      <div className="border-t border-border p-3">
        <div className="flex items-center gap-3 px-2 py-2">
          <div className="w-7 h-7 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0 text-xs font-semibold text-primary">
            {user?.username?.[0]?.toUpperCase() ?? "?"}
          </div>
          <div className="opacity-0 group-hover:opacity-100 transition-opacity flex-1 min-w-0">
            <p className="text-xs font-medium truncate">{user?.username}</p>
            <p className="text-xs text-muted-foreground truncate">{user?.email}</p>
          </div>
          <button
            onClick={logout}
            className="opacity-0 group-hover:opacity-100 transition-opacity text-muted-foreground hover:text-foreground"
            title="Sign out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>
  );
}
