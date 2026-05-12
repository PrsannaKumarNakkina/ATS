import { apiClient } from "./client";

export interface LoginPayload { email: string; password: string; }
export interface LoginResponse {
  access_token: string; refresh_token: string;
  user_id: string; role: string; full_name: string;
}

export const authApi = {
  login: (data: LoginPayload) => apiClient.post<LoginResponse>("/api/v1/auth/login", data),
  refresh: (refresh_token: string) => apiClient.post<{ access_token: string }>("/api/v1/auth/refresh", { refresh_token }),
  logout: (refresh_token: string) => apiClient.post("/api/v1/auth/logout", { refresh_token }),
  me: () => apiClient.get("/api/v1/auth/me"),
};
