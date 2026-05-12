import { useQuery } from "@tanstack/react-query";
import { useAuthStore } from "@/store/auth";
import { api } from "@/api/client";

interface Summary {
  open_jobs: number;
  active_applications: number;
  upcoming_interviews: number;
}

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);

  const { data } = useQuery({
    queryKey: ["analytics-summary"],
    queryFn: () => api.get<Summary>("/analytics/summary").then((r) => r.data),
    staleTime: 60_000,
  });

  const stats = [
    { label: "Open Jobs", value: data?.open_jobs ?? "—" },
    { label: "Active Candidates", value: data?.active_applications ?? "—" },
    { label: "Interviews This Week", value: data?.upcoming_interviews ?? "—" },
  ];

  return (
    <div className="p-8">
      <h1 className="text-2xl font-semibold text-gray-900">
        Welcome back, {user?.full_name}
      </h1>
      <p className="text-sm text-gray-500 mt-1">Role: {user?.role}</p>
      <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-4">
        {stats.map((stat) => (
          <div key={stat.label} className="bg-white rounded-xl border border-gray-200 p-5">
            <p className="text-sm text-gray-500">{stat.label}</p>
            <p className="text-3xl font-semibold text-gray-900 mt-1">{stat.value}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
