import axios from "axios";

const rawApiUrl = import.meta.env.VITE_API_URL;
const API_BASE_URL = (
  rawApiUrl === undefined ? "http://127.0.0.1:5000" : rawApiUrl
)
  .trim()
  .replace(/\/+$/, "");

const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

// Attach Bearer JWT token to every outgoing request
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Redirect to login on 401 responses from protected endpoints
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const reqUrl = error.config?.url || "";
    const isAuthRequest =
      reqUrl.endsWith("/login") ||
      reqUrl.endsWith("/api/doctor/login") ||
      reqUrl.endsWith("/register");

    if (status === 401 && !isAuthRequest) {
      localStorage.clear();
      if (window.location.pathname !== "/") {
        window.location.assign("/");
      }
    }
    return Promise.reject(error);
  }
);

export { API_BASE_URL };
export default apiClient;
