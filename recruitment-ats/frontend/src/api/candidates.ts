import { api } from "./client";

export interface Candidate {
  candidate_id: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string | null;
  linkedin_url: string | null;
  resume_text: string | null;
  source_id: number;
  created_at: string;
  updated_at: string;
  open_applications: number;
}

export interface CandidatePage {
  items: Candidate[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface CandidateCreate {
  first_name: string;
  last_name: string;
  email: string;
  phone?: string;
  linkedin_url?: string;
  source_id?: number;
}

export interface Comment {
  comment_id: string;
  candidate_id: string;
  application_id: string | null;
  author_id: string;
  author_name: string | null;
  body: string;
  is_pinned: boolean;
  visibility: string;
  created_at: string;
  updated_at: string;
}

export const candidatesApi = {
  list: (params?: { page?: number; size?: number; search?: string }) =>
    api.get<CandidatePage>("/candidates", { params }).then((r) => r.data),

  get: (id: string) => api.get<Candidate>(`/candidates/${id}`).then((r) => r.data),

  create: (data: CandidateCreate) => api.post<Candidate>("/candidates", data).then((r) => r.data),

  update: (id: string, data: Partial<CandidateCreate>) =>
    api.patch<Candidate>(`/candidates/${id}`, data).then((r) => r.data),

  uploadDocument: (candidateId: string, file: File, documentType = "RESUME") => {
    const form = new FormData();
    form.append("file", file);
    return api
      .post(`/candidates/${candidateId}/documents?document_type=${documentType}`, form, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },

  listDocuments: (candidateId: string) =>
    api.get(`/candidates/${candidateId}/documents`).then((r) => r.data),

  addComment: (candidateId: string, body: string, applicationId?: string) =>
    api
      .post<Comment>(`/candidates/${candidateId}/comments`, {
        body,
        application_id: applicationId ?? null,
      })
      .then((r) => r.data),

  listComments: (candidateId: string) =>
    api.get<Comment[]>(`/candidates/${candidateId}/comments`).then((r) => r.data),

  importCsv: (file: File, jobId?: string) => {
    const form = new FormData();
    form.append("file", file);
    const params = jobId ? `?job_id=${jobId}` : "";
    return api
      .post(`/candidates/import/csv${params}`, form, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },
};
