import axios from "axios";
import { useAuthStore } from "@/store/auth";

const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: BASE,
  headers: { "Content-Type": "application/json" },
});

// Prefixed client for /api/v1/* endpoints
export const api = axios.create({
  baseURL: `${BASE}/api/v1`,
  headers: { "Content-Type": "application/json" },
});

function attachToken(instance: ReturnType<typeof axios.create>) {
  instance.interceptors.request.use((config) => {
    const token = useAuthStore.getState().accessToken;
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
  });

  instance.interceptors.response.use(
    (res) => res,
    async (error) => {
      const original = error.config;
      if (error.response?.status === 401 && !original._retry) {
        original._retry = true;
        try {
          await useAuthStore.getState().refreshAccessToken();
          const token = useAuthStore.getState().accessToken;
          original.headers.Authorization = `Bearer ${token}`;
          return instance(original);
        } catch {
          useAuthStore.getState().logout();
        }
      }
      return Promise.reject(error);
    },
  );
}

attachToken(apiClient);
attachToken(api);
