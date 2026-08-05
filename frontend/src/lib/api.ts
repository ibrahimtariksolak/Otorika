import type {
  AdminStats,
  ChronicIssue,
  ChronicIssueMatch,
  ConfirmationStats,
  DiagnosisResult,
  DtcResult,
  HealthPassport,
  IssueReport,
  MaintenanceRecord,
  MaintenanceSummary,
  MaintenanceTypeKey,
  ModerationQueueItem,
  ReportQuery,
  TopQueriedVehicle,
  User,
  Vehicle,
  VehicleReport,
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

  /**
   * Kısmi güncelleme: yalnızca gönderilen alanlar değişir. Bu yüzden
   * çağıran tarafın tüm alanları göndermesi GEREKMEZ — sadece kilometre
   * güncellenirken plaka korunur.
   */
  updateVehicle: (
    id: string,
    data: Partial<{
      brand: string;
      model: string;
      engine_code: string | null;
      year: number;
      mileage_km: number;
      plate: string | null;
      vin: string | null;
    }>,
    token: string
  ) =>
    request<Vehicle>(`/vehicles/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
      token,
    }),

  /** Aracı ve ona bağlı bakım/teşhis kayıtlarını siler. Geri alınamaz. */
  deleteVehicle: (id: string, token: string) =>
    request<void>(`/vehicles/${id}`, { method: "DELETE", token }),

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

  /** Ana sayfadaki "N kayıt · M marka" rozeti -- canlı sayılır. */
  chronicIssueStats: () =>
    request<{ issue_count: number; brand_count: number; model_count: number }>(
      "/chronic-issues/stats"
    ),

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
    return request<ChronicIssueMatch[]>(`/chronic-issues/similar?${q.toString()}`);
  },

  // --- Satın alma öncesi rapor ---

  /**
   * `token` opsiyoneldir: rapor hesapsız da alınabilir, ama token
   * gönderilirse backend sorguyu kullanıcının geçmişine kaydeder.
   */
  vehicleReport: (
    params: {
      brand: string;
      model: string;
      engine_code?: string;
      year?: number;
      mileage_km?: number;
    },
    token?: string
  ) => {
    const q = new URLSearchParams();
    q.set("brand", params.brand);
    q.set("model", params.model);
    if (params.engine_code) q.set("engine_code", params.engine_code);
    if (params.year) q.set("year", String(params.year));
    if (params.mileage_km) q.set("mileage_km", String(params.mileage_km));
    return request<VehicleReport>(`/vehicle-report?${q.toString()}`, { token });
  },

  listReportQueries: (token: string) => request<ReportQuery[]>("/report-queries", { token }),

  deleteReportQuery: (id: string, token: string) =>
    request<void>(`/report-queries/${id}`, { method: "DELETE", token }),

  clearReportQueries: (token: string) =>
    request<void>("/report-queries", { method: "DELETE", token }),

  // --- Arıza kodu (OBD/DTC) ---

  lookupDtc: (params: {
    code: string;
    brand?: string;
    model?: string;
    engine_code?: string;
  }) => {
    const q = new URLSearchParams();
    if (params.brand) q.set("brand", params.brand);
    if (params.model) q.set("model", params.model);
    if (params.engine_code) q.set("engine_code", params.engine_code);
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return request<DtcResult>(`/dtc/${encodeURIComponent(params.code)}${suffix}`);
  },

  // --- "Ben de yaşadım" onayları ---

  confirmationStats: (issueId: string, token?: string) =>
    request<ConfirmationStats>(`/chronic-issues/${issueId}/confirmations`, { token }),

  setConfirmation: (
    issueId: string,
    vote: "experienced" | "not_experienced",
    token: string
  ) =>
    request<ConfirmationStats>(`/chronic-issues/${issueId}/confirmations`, {
      method: "PUT",
      body: JSON.stringify({ vote }),
      token,
    }),

  removeConfirmation: (issueId: string, token: string) =>
    request<void>(`/chronic-issues/${issueId}/confirmations`, {
      method: "DELETE",
      token,
    }),

  // --- Bakım / gider takibi ---

  listMaintenance: (vehicleId: string, token: string) =>
    request<MaintenanceRecord[]>(`/vehicles/${vehicleId}/maintenance`, { token }),

  maintenanceSummary: (vehicleId: string, token: string) =>
    request<MaintenanceSummary>(`/vehicles/${vehicleId}/maintenance/summary`, { token }),

  createMaintenance: (
    vehicleId: string,
    data: {
      type: MaintenanceTypeKey;
      title: string;
      performed_on: string;
      mileage_km?: number;
      cost_try?: number;
      service_name?: string;
      notes?: string;
    },
    token: string
  ) =>
    request<MaintenanceRecord>(`/vehicles/${vehicleId}/maintenance`, {
      method: "POST",
      body: JSON.stringify(data),
      token,
    }),

  updateMaintenance: (
    vehicleId: string,
    recordId: string,
    data: Partial<{
      type: MaintenanceTypeKey;
      title: string;
      performed_on: string;
      mileage_km: number | null;
      cost_try: number | null;
      service_name: string | null;
      notes: string | null;
    }>,
    token: string
  ) =>
    request<MaintenanceRecord>(`/vehicles/${vehicleId}/maintenance/${recordId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
      token,
    }),

  deleteMaintenance: (vehicleId: string, recordId: string, token: string) =>
    request<void>(`/vehicles/${vehicleId}/maintenance/${recordId}`, {
      method: "DELETE",
      token,
    }),

  deleteDiagnosis: (vehicleId: string, diagnosisId: string, token: string) =>
    request<void>(`/diagnosis/${diagnosisId}?vehicle_id=${vehicleId}`, {
      method: "DELETE",
      token,
    }),

  /** Aracın tüm teşhis geçmişini siler. */
  clearDiagnoses: (vehicleId: string, token: string) =>
    request<void>(`/diagnosis?vehicle_id=${vehicleId}`, { method: "DELETE", token }),

  // --- Yönetici paneli ---
  // Bu çağrıların hepsi backend'de `require_admin` ile korunuyor;
  // arayüzde gizlemek güvenlik önlemi değildir.

  adminListReports: (
    status: "pending" | "approved" | "rejected" | "all",
    token: string
  ) =>
    request<ModerationQueueItem[]>(`/admin/issue-reports?status=${status}`, { token }),

  adminApproveReport: (
    reportId: string,
    data: {
      title: string;
      symptom: string;
      probable_cause: string;
      engine_code?: string;
      year_from?: number;
      year_to?: number;
      estimated_cost_min_try?: number;
      estimated_cost_max_try?: number;
      confidence: "low" | "medium" | "high";
      moderator_note?: string;
    },
    token: string
  ) =>
    request<ChronicIssue>(`/admin/issue-reports/${reportId}/approve`, {
      method: "POST",
      body: JSON.stringify(data),
      token,
    }),

  adminRejectReport: (reportId: string, moderatorNote: string, token: string) =>
    request<ModerationQueueItem>(`/admin/issue-reports/${reportId}/reject`, {
      method: "POST",
      body: JSON.stringify({ moderator_note: moderatorNote }),
      token,
    }),

  adminStats: (token: string) => request<AdminStats>("/admin/stats", { token }),

  adminTopVehicles: (token: string) =>
    request<TopQueriedVehicle[]>("/admin/stats/top-vehicles", { token }),
};
