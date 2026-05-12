import { api } from "./client";

export interface ApplicationOut {
  application_id: string;
  candidate_id: string;
  candidate_name: string | null;
  candidate_email: string | null;
  job_id: string;
  job_title: string | null;
  current_stage_id: string | null;
  current_stage_name: string | null;
  status_id: number;
  status_name: string | null;
  rejection_reason_id: number | null;
  rejection_notes: string | null;
  applied_at: string;
  created_at: string;
  updated_at: string;
}

export interface KanbanColumn {
  stage_id: string;
  stage_name: string;
  sequence_order: number;
  applications: ApplicationOut[];
}

export interface KanbanBoard {
  job_id: string;
  job_title: string;
  columns: KanbanColumn[];
}

export interface StageHistoryItem {
  history_id: string;
  job_stage_id: string;
  stage_name: string | null;
  status: string;
  moved_by: string;
  mover_name: string | null;
  notes: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export const applicationsApi = {
  create: (data: { candidate_id: string; job_id: string }) =>
    api.post<ApplicationOut>("/applications", data).then((r) => r.data),

  list: (params?: { job_id?: string; candidate_id?: string; status_id?: number }) =>
    api.get<ApplicationOut[]>("/applications", { params }).then((r) => r.data),

  kanban: (jobId: string) =>
    api.get<KanbanBoard>(`/applications/kanban/${jobId}`).then((r) => r.data),

  advance: (applicationId: string, targetStageId: string, notes?: string) =>
    api
      .post<ApplicationOut>(`/applications/${applicationId}/advance`, {
        target_stage_id: targetStageId,
        notes: notes ?? null,
        status: "IN_PROGRESS",
      })
      .then((r) => r.data),

  reject: (applicationId: string, rejectionReasonId?: number, notes?: string) =>
    api
      .post<ApplicationOut>(`/applications/${applicationId}/reject`, {
        rejection_reason_id: rejectionReasonId ?? null,
        rejection_notes: notes ?? null,
      })
      .then((r) => r.data),

  history: (applicationId: string) =>
    api.get<StageHistoryItem[]>(`/applications/${applicationId}/history`).then((r) => r.data),
};
