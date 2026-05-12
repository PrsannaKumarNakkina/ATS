import { useQuery } from "@tanstack/react-query";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  LineChart, Line,
} from "recharts";
import { Briefcase, Users, CalendarDays, FileText, TrendingUp } from "lucide-react";
import { api } from "@/api/client";

interface AnalyticsSummary {
  open_jobs: number;
  total_candidates: number;
  active_applications: number;
  upcoming_interviews: number;
  pending_offers: number;
  top_jobs_by_applications: { job_id: string; title: string; count: number }[];
  application_trend: { year: number; month: number; count: number }[];
}

const MONTH_NAMES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

export default function AnalyticsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["analytics-summary"],
    queryFn: () => api.get<AnalyticsSummary>("/analytics/summary").then((r) => r.data),
  });

  const trendData = (data?.application_trend ?? []).map((d) => ({
    label: `${MONTH_NAMES[d.month - 1]} ${d.year}`,
    count: d.count,
  }));

  const topJobsData = (data?.top_jobs_by_applications ?? []).map((j) => ({
    name: j.title.length > 20 ? j.title.slice(0, 18) + "…" : j.title,
    count: j.count,
  }));

  if (isLoading) return <div className="p-8 text-gray-400 text-sm">Loading…</div>;

  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold text-gray-900">Analytics</h1>
        <p className="text-sm text-gray-500 mt-1">Recruitment pipeline overview</p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
        {[
          { label: "Open Jobs", value: data?.open_jobs ?? 0, icon: Briefcase, color: "text-indigo-600", bg: "bg-indigo-50" },
          { label: "Candidates", value: data?.total_candidates ?? 0, icon: Users, color: "text-emerald-600", bg: "bg-emerald-50" },
          { label: "Active Applications", value: data?.active_applications ?? 0, icon: FileText, color: "text-blue-600", bg: "bg-blue-50" },
          { label: "Interviews This Week", value: data?.upcoming_interviews ?? 0, icon: CalendarDays, color: "text-amber-600", bg: "bg-amber-50" },
          { label: "Pending Offers", value: data?.pending_offers ?? 0, icon: TrendingUp, color: "text-purple-600", bg: "bg-purple-50" },
        ].map((kpi) => (
          <div key={kpi.label} className="bg-white border border-gray-200 rounded-xl p-5">
            <div className={`w-9 h-9 ${kpi.bg} rounded-lg flex items-center justify-center mb-3`}>
              <kpi.icon size={17} className={kpi.color} />
            </div>
            <p className="text-2xl font-semibold text-gray-900">{kpi.value}</p>
            <p className="text-xs text-gray-500 mt-1">{kpi.label}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Application Trend */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-medium text-gray-900 mb-4">Applications Over Time</h2>
          {trendData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip />
                <Line type="monotone" dataKey="count" stroke="#6366f1" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-gray-400 text-sm">No data yet</div>
          )}
        </div>

        {/* Top Jobs by Applications */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-medium text-gray-900 mb-4">Top Jobs by Active Applications</h2>
          {topJobsData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={topJobsData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} allowDecimals={false} />
                <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={100} />
                <Tooltip />
                <Bar dataKey="count" fill="#6366f1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-gray-400 text-sm">No data yet</div>
          )}
        </div>
      </div>
    </div>
  );
}
