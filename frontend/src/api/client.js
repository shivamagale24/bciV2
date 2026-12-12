import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 30000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("neurocare_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("neurocare_token");
      localStorage.removeItem("neurocare_user");
    }
    return Promise.reject(error);
  }
);

export function extractErrorMessage(err, fallback = "Request failed. Please try again.") {
  const data = err?.response?.data;
  if (!data) return err?.message || fallback;
  if (Array.isArray(data.errors) && data.errors.length > 0) {
    return data.errors.map((e) => `${e.field}: ${e.message}`).join(" | ");
  }
  return data.detail || fallback;
}

export default apiClient;
