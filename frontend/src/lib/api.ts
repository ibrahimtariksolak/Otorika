import type {
  ChronicIssue,
  DiagnosisResult,
  HealthPassport,
  IssueReport,
  User,
  Vehicle,
} from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { token?: string } = {}
): Promise<T> {
  const { token, headers, ...rest } = options;
  const res = await fetch(`${API_URL}${path}`, {
    ...rest,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
  });

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // yanıt JSON değilse statusText'i kullan
    }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  register: (data: { email: string; full_name: string; password: string }) =>
    request<User>("/auth/register", { method: "POST", body: JSON.stringify(data) }),

  login: (data: { email: string; password: string }) =>
    request<{ access_token: string; token_type: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  me: (token: string) => request<User>("/auth/me", { token }),

  listVehicles: (token: string) => request<Vehicle[]>("/vehicles", { token }),

  getVehicle: (id: string, token: string) => request<Vehicle>(`/vehicles/${id}`, { token }),

  createVehicle: (
    data: {
      brand: string;
      model: string;
      engine_code?: string;
      year: number;
      mileage_km: number;
      plate?: string;
      vin?: string;
    },
    token: string
  ) =>
    request<Vehicle>("/vehicles", {
      method: "POST",
      body: JSON.stringify(data),
      token,
    }),

  createDiagnosis: (data: { vehicle_id: string; user_description: string }, token: string) =>
    request<DiagnosisResult>("/diagnosis", {
      method: "POST",
      body: JSON.stringify(data),
      token,
    }),

  getDiagnosis: (id: string, token: string) =>
    request<DiagnosisResult>(`/diagnosis/${id}`, { token }),

  listDiagnoses: (vehicleId: string, token: string) =>
    request<DiagnosisResult[]>(`/diagnosis?vehicle_id=${vehicleId}`, { token }),

  getHealthPassport: (vehicleId: string, token: string) =>
    request<HealthPassport>(`/health-passport/${vehicleId}`, { token }),

  createIssueReport: (
    data: {
      brand: string;
      model: string;
      engine_code?: string;
      year?: number;
      mileage_km?: number;
      title?: string;
      description: string;
    },
    token: string
  ) =>
    request<IssueReport>("/issue-reports", {
      method: "POST",
      body: JSON.stringify(data),
      token,
    }),

  listMyIssueReports: (token: string) =>
    request<IssueReport[]>("/issue-reports/mine", { token }),

  searchChronicIssues: (params: { brand: string; model: string; engine_code?: string }) => {
    const q = new URLSearchParams(params as Record<string, string>);
    return request<ChronicIssue[]>(`/chronic-issues/search?${q.toString()}`);
  },

  similarChronicIssues: (params: {
    description: string;
    brand?: string;
    model?: string;
    engine_code?: string;
  }) => {
    const q = new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v)) as Record<string, string>
    );
    return request<{ issue: ChronicIssue; similarity: number }[]>(
      `/chronic-issues/similar?${q.toString()}`
    );
  },
};
