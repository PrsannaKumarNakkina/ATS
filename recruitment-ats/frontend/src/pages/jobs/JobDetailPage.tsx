import { useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Users, MapPin, Briefcase, Kanban, List, UserPlus } from "lucide-react";
import { jobsApi } from "@/api/jobs";
import { applicationsApi, type ApplicationOut } from "@/api/applications";
import { candidatesApi, type Candidate } from "@/api/candidates";
import KanbanBoard from "@/components/pipeline/KanbanBoard";

const STATUS_COLORS: Record<string, string> = {
  DRAFT: "bg-gray-100 text-gray-600",
  OPEN: "bg-green-100 text-green-700",
  CLOSED: "bg-red-100 text-red-600",
  ON_HOLD: "bg-yellow-100 text-yellow-700",
};

export default function JobDetailPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [view, setView] = useState<"kanban" | "list">("kanban");
  const [showAddCandidate, setShowAddCandidate] = useState(false);
  const [candidateSearch, setCandidateSearch] = useState("");
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null);

  const { data: job, isLoading } = useQuery({
    queryKey: ["job", jobId],
    queryFn: () => jobsApi.get(jobId!),
    enabled: !!jobId,
  });

  const { data: board } = useQuery({
    queryKey: ["kanban", jobId],
    queryFn: () => applicationsApi.kanban(jobId!),
    enabled: !!jobId && view === "kanban",
  });

  const { data: listApps } = useQuery({
    queryKey: ["applications", jobId],
    queryFn: () => applicationsApi.list({ job_id: jobId }),
    enabled: !!jobId && view === "list",
  });

  const { data: candidateResults } = useQuery({
    queryKey: ["candidates-search", candidateSearch],
    queryFn: () => candidatesApi.list({ search: candidateSearch, size: 10 }),
    enabled: candidateSearch.length >= 2,
  });

  const updateStatus = useMutation({
    mutationFn: (newStatus: string) => jobsApi.update(jobId!, { status: newStatus }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["job", jobId] }),
  });

  const addApplication = useMutation({
    mutationFn: (candidateId: string) =>
      applicationsApi.create({ candidate_id: candidateId, job_id: jobId! }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["kanban", jobId] });
      qc.invalidateQueries({ queryKey: ["applications", jobId] });
      setShowAddCandidate(false);
      setSelectedCandidate(null);
      setCandidateSearch("");
    },
  });

  if (isLoading) return <div className="p-8 text-gray-400 text-sm">Loading…</div>;
  if (!job) return <div className="p-8 text-gray-400 text-sm">Job not found.</div>;

  return (
    <div className="p-8">
      <button
        onClick={() => navigate("/jobs")}
        className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-800 mb-6 transition-colors"
      >
        <ArrowLeft size={14} />
        Jobs
      </button>

      {/* Header */}
      <div className="bg-white border border-gray-200 rounded-xl p-6 mb-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <h1 className="text-xl font-semibold text-gray-900">{job.title}</h1>
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${STATUS_COLORS[job.status]}`}>
                {job.status}
              </span>
            </div>
            <div className="flex items-center gap-4 text-xs text-gray-500">
              {job.dept_name && (
                <span className="flex items-center gap-1"><Briefcase size={11} />{job.dept_name}</span>
              )}
              {job.location && (
                <span className="flex items-center gap-1"><MapPin size={11} />{job.location}</span>
              )}
              {job.level_name && <span>{job.level_name}</span>}
              {job.job_type_name && <span>{job.job_type_name}</span>}
              <span className="flex items-center gap-1"><Users size={11} />{job.headcount} headcount</span>
            </div>
          </div>
          <div className="flex gap-2">
            {job.status === "DRAFT" && (
              <button
                onClick={() => updateStatus.mutate("OPEN")}
                className="bg-green-600 text-white px-3 py-1.5 rounded-lg text-xs font-medium hover:bg-green-700 transition-colors"
              >
                Publish
              </button>
            )}
            {job.status === "OPEN" && (
              <button
                onClick={() => updateStatus.mutate("CLOSED")}
                className="bg-red-50 text-red-600 border border-red-200 px-3 py-1.5 rounded-lg text-xs font-medium hover:bg-red-100 transition-colors"
              >
                Close
              </button>
            )}
          </div>
        </div>

        {job.description && (
          <p className="mt-4 text-sm text-gray-600 leading-relaxed whitespace-pre-wrap">{job.description}</p>
        )}
      </div>

      {/* Pipeline view controls */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex gap-1 bg-gray-100 rounded-lg p-1">
          <button
            onClick={() => setView("kanban")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
              view === "kanban" ? "bg-white text-gray-900 shadow-sm" : "text-gray-500 hover:text-gray-700"
            }`}
          >
            <Kanban size={13} />
            Kanban
          </button>
          <button
            onClick={() => setView("list")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
              view === "list" ? "bg-white text-gray-900 shadow-sm" : "text-gray-500 hover:text-gray-700"
            }`}
          >
            <List size={13} />
            List
          </button>
        </div>

        <button
          onClick={() => setShowAddCandidate(true)}
          className="flex items-center gap-2 bg-indigo-600 text-white px-3 py-1.5 rounded-lg text-xs font-medium hover:bg-indigo-700 transition-colors"
        >
          <UserPlus size={13} />
          Add Candidate
        </button>
      </div>

      {/* Kanban view */}
      {view === "kanban" && board && (
        <KanbanBoard board={board} jobId={jobId!} />
      )}

      {/* List view */}
      {view === "list" && (
        <div className="space-y-2">
          {listApps?.map((app) => (
            <ApplicationRow key={app.application_id} app={app} />
          ))}
          {listApps?.length === 0 && (
            <div className="text-center py-12 text-gray-400 text-sm">No candidates yet.</div>
          )}
        </div>
      )}

      {/* Add candidate modal */}
      {showAddCandidate && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md">
            <div className="p-5 border-b border-gray-100">
              <h2 className="font-semibold text-gray-900">Add Candidate to Pipeline</h2>
            </div>
            <div className="p-5 space-y-3">
              <input
                autoFocus
                value={candidateSearch}
                onChange={(e) => setCandidateSearch(e.target.value)}
                placeholder="Search by name or email…"
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />

              {candidateResults?.items && candidateResults.items.length > 0 && (
                <div className="border border-gray-100 rounded-xl overflow-hidden">
                  {candidateResults.items.map((c) => (
                    <button
                      key={c.candidate_id}
                      onClick={() => setSelectedCandidate(c)}
                      className={`w-full text-left px-4 py-3 flex items-center gap-3 hover:bg-gray-50 transition-colors border-b border-gray-50 last:border-0 ${
                        selectedCandidate?.candidate_id === c.candidate_id ? "bg-indigo-50" : ""
                      }`}
                    >
                      <div className="w-8 h-8 bg-indigo-100 rounded-full flex items-center justify-center text-indigo-600 text-xs font-semibold">
                        {c.first_name[0]}{c.last_name[0]}
                      </div>
                      <div>
                        <p className="text-sm font-medium text-gray-900">{c.first_name} {c.last_name}</p>
                        <p className="text-xs text-gray-400">{c.email}</p>
                      </div>
                    </button>
                  ))}
                </div>
              )}

              {addApplication.isError && (
                <p className="text-red-500 text-xs">
                  {(addApplication.error as Error)?.message || "Failed to add candidate"}
                </p>
              )}
            </div>
            <div className="p-5 border-t border-gray-100 flex justify-end gap-3">
              <button
                onClick={() => { setShowAddCandidate(false); setSelectedCandidate(null); setCandidateSearch(""); }}
                className="text-sm text-gray-500 hover:text-gray-800 transition-colors"
              >
                Cancel
              </button>
              <button
                disabled={!selectedCandidate || addApplication.isPending}
                onClick={() => selectedCandidate && addApplication.mutate(selectedCandidate.candidate_id)}
                className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
              >
                {addApplication.isPending ? "Adding…" : "Add to Pipeline"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function ApplicationRow({ app }: { app: ApplicationOut }) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl px-5 py-3 flex items-center gap-4">
      <div className="w-8 h-8 bg-indigo-50 rounded-full flex items-center justify-center text-indigo-600 text-xs font-semibold">
        {(app.candidate_name ?? "?")[0]}
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-900">{app.candidate_name}</p>
        <p className="text-xs text-gray-400">{app.candidate_email}</p>
      </div>
      <div className="text-xs text-gray-500">{app.current_stage_name ?? "—"}</div>
      <div className="text-xs text-gray-400">
        {new Date(app.applied_at).toLocaleDateString("en-US", { month: "short", day: "numeric" })}
      </div>
    </div>
  );
}
