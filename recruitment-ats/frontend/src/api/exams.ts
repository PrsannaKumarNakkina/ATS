import { api, apiClient } from "./client";

export interface QuestionOption {
  option_id: string;
  option_text: string;
  sequence_order: number;
  is_correct?: boolean;
}

export interface Question {
  question_id: string;
  type_id: number;
  type_name: string | null;
  question_text: string;
  max_points: number;
  sequence_order: number;
  options: QuestionOption[];
}

export interface QuestionBank {
  bank_id: string;
  job_id: string | null;
  title: string;
  description: string | null;
  time_limit_mins: number | null;
  pass_score: number | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  questions: Question[];
  question_count: number;
}

export interface ExamAttempt {
  attempt_id: string;
  application_id: string;
  bank_id: string;
  token: string;
  status_id: number;
  status_name: string | null;
  expires_at: string;
  started_at: string | null;
  completed_at: string | null;
  total_score: number | null;
  max_score: number | null;
  sent_by: string | null;
  created_at: string;
}

export interface PortalQuestion {
  question_id: string;
  type_id: number;
  question_text: string;
  max_points: number;
  sequence_order: number;
  options: { option_id: string; option_text: string; sequence_order: number }[];
}

export interface PortalAttempt {
  attempt_id: string;
  bank_title: string;
  time_limit_mins: number | null;
  expires_at: string;
  started_at: string | null;
  completed_at: string | null;
  questions: PortalQuestion[];
}

export interface BankCreate {
  title: string;
  description?: string;
  time_limit_mins?: number;
  pass_score?: number;
  job_id?: string;
  questions: {
    type_id: number;
    question_text: string;
    max_points: number;
    sequence_order: number;
    options: { option_text: string; is_correct: boolean; sequence_order: number }[];
  }[];
}

export const examsApi = {
  listBanks: (jobId?: string) =>
    api.get<QuestionBank[]>("/exams/banks", { params: jobId ? { job_id: jobId } : {} }).then((r) => r.data),

  getBank: (bankId: string) => api.get<QuestionBank>(`/exams/banks/${bankId}`).then((r) => r.data),

  createBank: (data: BankCreate) => api.post<QuestionBank>("/exams/banks", data).then((r) => r.data),

  updateBank: (bankId: string, data: Partial<BankCreate>) =>
    api.patch<QuestionBank>(`/exams/banks/${bankId}`, data).then((r) => r.data),

  deleteBank: (bankId: string) => api.delete(`/exams/banks/${bankId}`),

  sendExam: (applicationId: string, bankId: string, expiresHours = 72) =>
    api
      .post<ExamAttempt>("/exams/send", {
        application_id: applicationId,
        bank_id: bankId,
        expires_hours: expiresHours,
      })
      .then((r) => r.data),

  listAttempts: (applicationId?: string) =>
    api.get<ExamAttempt[]>("/exams/attempts", { params: applicationId ? { application_id: applicationId } : {} }).then((r) => r.data),

  // Public portal — uses base apiClient with /api/v1 prefix
  getPortal: (token: string) =>
    apiClient.get<PortalAttempt>(`/api/v1/exams/portal/${token}`).then((r) => r.data),

  submitExam: (token: string, answers: { question_id: string; selected_option_id?: string; text_answer?: string }[]) =>
    apiClient
      .post(`/api/v1/exams/portal/${token}/submit`, { answers })
      .then((r) => r.data),
};
