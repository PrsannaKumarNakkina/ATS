import { api } from "./client";

export interface PipelineStage {
  job_stage_id: string;
  stage_type_id: number;
  stage_name: string;
  sequence_order: number;
  is_active: boolean;
}

export interface Job {
  job_id: string;
  title: string;
  description: string;
  requirements: string | null;
  dept_id: string;
  dept_name: string | null;
  job_type_id: number;
  job_type_name: string | null;
  level_id: number;
  level_name: string | null;
  location: string | null;
  salary_min: number | null;
  salary_max: number | null;
  headcount: number;
  status: "DRAFT" | "OPEN" | "CLOSED" | "ON_HOLD";
  posted_at: string | null;
  closed_at: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  pipeline_stages: PipelineStage[];
  open_applications: number;
}

export interface JobPage {
  items: Job[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface JobCreate {
  title: string;
  description: string;
  requirements?: string;
  dept_id: string;
  job_type_id: number;
  level_id: number;
  location?: string;
  salary_min?: number;
  salary_max?: number;
  headcount?: number;
  pipeline_stage_type_ids: number[];
}

export interface LookupData {
  job_types: { job_type_id: number; type_name: string }[];
  employment_levels: { level_id: number; level_name: string }[];
  pipeline_stage_types: { stage_type_id: number; stage_name: string }[];
}

export const jobsApi = {
  list: (params?: { page?: number; size?: number; status?: string }) =>
    api.get<JobPage>("/jobs", { params }).then((r) => r.data),

  get: (id: string) => api.get<Job>(`/jobs/${id}`).then((r) => r.data),

  create: (data: JobCreate) => api.post<Job>("/jobs", data).then((r) => r.data),

  update: (id: string, data: Partial<JobCreate & { status: string }>) =>
    api.patch<Job>(`/jobs/${id}`, data).then((r) => r.data),

  delete: (id: string) => api.delete(`/jobs/${id}`),

  departments: () =>
    api.get<{ dept_id: string; dept_name: string }[]>("/jobs/lookup/departments").then((r) => r.data),

  lookupTypes: () => api.get<LookupData>("/jobs/lookup/types").then((r) => r.data),
};
