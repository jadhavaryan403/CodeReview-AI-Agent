import axios from "axios";

export const api = axios.create({ baseURL: "/api" });
export const message = (e) =>
  typeof e.response?.data?.detail === "string" ? e.response.data.detail : "Request failed";

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
api.interceptors.response.use(undefined, (error) => {
  if (error.response?.status === 401 && !error.config.url.startsWith("/auth")) {
    localStorage.removeItem("token");
    window.location.reload();
  }
  return Promise.reject(error);
});
