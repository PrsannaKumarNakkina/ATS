import { NavLink } from "react-router-dom";
import { useAuthStore } from "@/store/auth";
import { cn } from "@/lib/utils";

interface NavItem { label: string; to: string; }

const NAV_BY_ROLE: Record<string, NavItem[]> = {
  ADMIN: [
    { label: "Dashboard", to: "/dashboard" },
    { label: "Jobs", to: "/jobs" },
    { label: "Candidates", to: "/candidates" },
    { label: "Analytics", to: "/analytics" },
    { label: "Admin", to: "/admin" },
  ],
  HR: [
    { label: "Dashboard", to: "/dashboard" },
    { label: "Jobs", to: "/jobs" },
    { label: "Candidates", to: "/candidates" },
    { label: "Exams", to: "/exams" },
    { label: "Analytics", to: "/analytics" },
  ],
  RECRUITER: [
    { label: "Dashboard", to: "/dashboard" },
    { label: "Jobs", to: "/jobs" },
    { label: "Candidates", to: "/candidates" },
  ],
  HIRING_MANAGER: [
    { label: "Dashboard", to: "/dashboard" },
    { label: "Candidates", to: "/candidates" },
  ],
  INTERVIEWER: [
    { label: "Dashboard", to: "/dashboard" },
    { label: "My Interviews", to: "/candidates" },
  ],
};

export default function Sidebar() {
  const { user, logout } = useAuthStore();
  const navItems = NAV_BY_ROLE[user?.role ?? "INTERVIEWER"] ?? [];

  return (
    <aside className="w-60 shrink-0 h-screen bg-white border-r border-gray-200 flex flex-col">
      <div className="px-5 py-4 border-b border-gray-100">
        <span className="text-base font-semibold text-gray-900">Recruitment ATS</span>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              cn(
                "flex items-center px-3 py-2 rounded-lg text-sm transition-colors",
                isActive
                  ? "bg-indigo-50 text-indigo-700 font-medium"
                  : "text-gray-600 hover:bg-gray-50 hover:text-gray-900"
              )
            }
          >
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="px-4 py-3 border-t border-gray-100">
        <p className="text-xs font-medium text-gray-900 truncate">{user?.full_name}</p>
        <p className="text-xs text-gray-400">{user?.role}</p>
        <button
          onClick={logout}
          className="mt-2 text-xs text-red-500 hover:text-red-700"
        >
          Sign out
        </button>
      </div>
    </aside>
  );
}
