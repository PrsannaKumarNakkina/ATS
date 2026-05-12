import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import LoginPage from "@/pages/auth/LoginPage";
import DashboardLayout from "@/components/shared/DashboardLayout";
import DashboardPage from "@/pages/dashboard/DashboardPage";
import JobsPage from "@/pages/jobs/JobsPage";
import JobDetailPage from "@/pages/jobs/JobDetailPage";
import CandidatesPage from "@/pages/candidates/CandidatesPage";
import ExamsPage from "@/pages/exams/ExamsPage";
import ExamPortalPage from "@/pages/exam-portal/ExamPortalPage";
import AnalyticsPage from "@/pages/analytics/AnalyticsPage";
import AdminPage from "@/pages/admin/AdminPage";

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000, retry: 1 } },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          {/* Protected dashboard routes */}
          <Route element={<DashboardLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/jobs" element={<JobsPage />} />
            <Route path="/jobs/:jobId" element={<JobDetailPage />} />
            <Route path="/candidates" element={<CandidatesPage />} />
            <Route path="/exams" element={<ExamsPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/admin" element={<AdminPage />} />
          </Route>

          {/* Public exam portal — outside DashboardLayout */}
          <Route path="/exam/:token" element={<ExamPortalPage />} />

          <Route path="/" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

