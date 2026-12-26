
import axios from "axios";

const api = axios.create({
  // Local Flask backend
  // Can be overridden using VITE_API_BASE_URL in .env
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    "http://127.0.0.1:5001/api",
  timeout: 120000,
});

export const checkBackendHealth = async () => {
  const response = await api.get("/health");
  return response.data;
};

export const investigateLog = async (file) => {
  const formData = new FormData();
  formData.append("file", file);

  // Let Axios/browser set the multipart boundary automatically.
  const response = await api.post("/investigate", formData);

  return response.data;
};

export default api;

