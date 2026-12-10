import axios, { AxiosError } from "axios";

export const TOKEN_STORAGE_KEY = "devconnect_access_token";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 15000,
});

apiClient.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export interface ParsedApiError {
  status: number;
  code: string;
  message: string;
  details: unknown;
  requestId?: string;
}

export function parseApiError(error: unknown): ParsedApiError {
  if (axios.isAxiosError(error)) {
    const axiosErr = error as AxiosError<{
      error?: { code?: string; message?: string; details?: unknown };
    }>;
    const status = axiosErr.response?.status ?? 0;
    const bodyErr = axiosErr.response?.data?.error;
    const headerReqId = axiosErr.response?.headers?.["x-request-id"];
    if (!axiosErr.response) {
      return {
        status: 0,
        code: "NETWORK_ERROR",
        message: "Không thể kết nối máy chủ. Vui lòng kiểm tra mạng và thử lại.",
        details: null,
      };
    }
    return {
      status,
      code: bodyErr?.code || `HTTP_${status}`,
      message: bodyErr?.message || "Đã xảy ra lỗi khi xử lý yêu cầu.",
      details: bodyErr?.details ?? null,
      requestId: typeof headerReqId === "string" ? headerReqId : undefined,
    };
  }
  return {
    status: 0,
    code: "UNKNOWN_ERROR",
    message: "Đã xảy ra lỗi không xác định.",
    details: null,
  };
}
