import { api } from "./client";

export interface Panelist {
  user_id: string;
  user_name: string | null;
  role_in_panel: string | null;
  confirmed_at: string | null;
}

export interface InterviewSchedule {
  schedule_id: string;
  application_id: string;
  candidate_name: string | null;
  job_stage_id: string;
  stage_name: string | null;
  title: string;
  scheduled_at: string;
  duration_mins: number;
  meeting_link: string | null;
  location: string | null;
  status_id: number;
  status_name: string | null;
  notes: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  panelists: Panelist[];
}

export interface ScorecardRating {
  rating_id: string;
  criteria_id: string;
  criteria_name: string | null;
  max_score: number | null;
  score: number;
  comments: string | null;
}

export interface Scorecard {
  scorecard_id: string;
  application_id: string;
  schedule_id: string | null;
  template_id: string | null;
  interviewer_id: string;
  interviewer_name: string | null;
  overall_vote: "HIRE" | "NO_HIRE" | "UNDECIDED" | null;
  overall_notes: string | null;
  submitted_at: string | null;
  created_at: string;
  updated_at: string;
  ratings: ScorecardRating[];
}

export interface VoteTally {
  hire: number;
  no_hire: number;
  undecided: number;
  total: number;
  scorecards: Scorecard[];
}

export interface ScorecardTemplate {
  template_id: string;
  template_name: string;
  job_id: string | null;
  stage_type_id: number | null;
  created_by: string;
  created_at: string;
  criteria: {
    criteria_id: string;
    criteria_name: string;
    description: string | null;
    max_score: number;
    sequence_order: number;
  }[];
}

export const interviewsApi = {
  list: (params?: { application_id?: string; upcoming?: boolean }) =>
    api.get<InterviewSchedule[]>("/interviews", { params }).then((r) => r.data),

  create: (data: {
    application_id: string;
    job_stage_id: string;
    title: string;
    scheduled_at: string;
    duration_mins: number;
    meeting_link?: string;
    location?: string;
    notes?: string;
    panelist_ids: string[];
  }) => api.post<InterviewSchedule>("/interviews", data).then((r) => r.data),

  update: (scheduleId: string, data: { status_id?: number; notes?: string }) =>
    api.patch<InterviewSchedule>(`/interviews/${scheduleId}`, data).then((r) => r.data),

  listTemplates: () =>
    api.get<ScorecardTemplate[]>("/interviews/templates/list").then((r) => r.data),

  createTemplate: (data: {
    template_name: string;
    job_id?: string;
    criteria: { criteria_name: string; max_score: number; sequence_order: number }[];
  }) => api.post<ScorecardTemplate>("/interviews/templates", data).then((r) => r.data),

  // Scorecards
  submitScorecard: (
    applicationId: string,
    data: {
      schedule_id?: string;
      template_id?: string;
      overall_vote?: "HIRE" | "NO_HIRE" | "UNDECIDED";
      overall_notes?: string;
      ratings: { criteria_id: string; score: number; comments?: string }[];
    },
  ) =>
    api
      .post<Scorecard>(`/scorecards?application_id=${applicationId}`, data)
      .then((r) => r.data),

  getVoteTally: (applicationId: string) =>
    api.get<VoteTally>(`/scorecards/${applicationId}`).then((r) => r.data),
};
