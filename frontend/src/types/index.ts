export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
}

export interface Vehicle {
  id: string;
  owner_id: string;
  brand: string;
  model: string;
  engine_code: string | null;
  year: number;
  mileage_km: number;
  plate: string | null;
  vin: string | null;
}

export interface ChronicIssue {
  id: string;
  brand: string;
  model: string;
  engine_code: string | null;
  year_from: number | null;
  year_to: number | null;
  title: string;
  symptom: string;
  probable_cause: string;
  estimated_cost_min_try: number | null;
  estimated_cost_max_try: number | null;
  source_type: string;
  confidence: string;
  /**
   * Kaydın kaç bağımsız bildirime/şikayete dayandığı. Kullanıcı oylarından
   * AYRI bir sayaçtır — bu alan kaynak veriyi (ör. NHTSA şikayet sayısı)
   * taşır, topluluk oyları `ConfirmationStats` içinde döner.
   */
  verification_count: number;
}

export interface ChronicIssueMatch {
  issue: ChronicIssue;
  similarity: number | null;
}

/** Satın alma öncesi raporun sistem bazlı skor kırılımı. */
export interface CategoryScore {
  category: string;
  label: string;
  /**
   * 0-100, yüksek = iyi. `null` ise veritabanında bu sisteme ait kayıt YOK.
   * Bu 100 ile aynı şey değildir: 100 "tarandı, temiz", null "bilgimiz yok".
   */
  score: number | null;
  issue_count: number;
}

export type Verdict =
  | "alinabilir"
  | "pazarlikla_alinir"
  | "dikkatli_olun"
  | "veri_yok";

export interface VehicleReport {
  brand: string;
  model: string;
  engine_code: string | null;
  year: number | null;
  mileage_km: number | null;
  overall_score: number;
  verdict: Verdict;
  verdict_reason: string;
  known_issues: ChronicIssue[];
  category_scores: CategoryScore[];
  top_risks: ChronicIssue[];
  seller_questions: string[];
  inspection_checklist: string[];
  total_verifications: number;
  data_confidence: "low" | "medium" | "high";
}

export interface ReportQuery {
  id: string;
  brand: string;
  model: string;
  engine_code: string | null;
  year: number | null;
  mileage_km: number | null;
  overall_score: number;
  verdict: Verdict;
  issue_count: number;
  created_at: string;
}

export interface DtcResult {
  code: string;
  system: string;
  system_label: string;
  is_generic: boolean;
  subsystem_label: string;
  title: string;
  description: string;
  urgency: "low" | "medium" | "high";
  category: string;
  /**
   * Açıklama sözlükten mi geldi, yoksa kodun standart yapısından mı
   * çıkarıldı. Arayüz bunu göstermeli — yapısal bir çıkarımı kesin bilgi
   * gibi sunmak kullanıcıyı yanıltır.
   */
  is_known: boolean;
  common_causes: string[];
  related_issues: ChronicIssueMatch[];
}

export interface ConfirmationStats {
  chronic_issue_id: string;
  experienced_count: number;
  not_experienced_count: number;
  /** Giriş yapmış kullanıcının kendi oyu; oy vermemişse null. */
  my_vote: "experienced" | "not_experienced" | null;
}

export type MaintenanceTypeKey =
  | "periodic"
  | "engine"
  | "transmission"
  | "brakes"
  | "suspension"
  | "electrical"
  | "tires"
  | "inspection"
  | "insurance"
  | "other";

export interface MaintenanceRecord {
  id: string;
  vehicle_id: string;
  type: MaintenanceTypeKey;
  title: string;
  performed_on: string;
  mileage_km: number | null;
  cost_try: number | null;
  service_name: string | null;
  notes: string | null;
  created_at: string;
}

export interface MaintenanceSummary {
  record_count: number;
  total_cost_try: number;
  last_performed_on: string | null;
  last_mileage_km: number | null;
}

// --- Yönetici paneli ---

export interface ModerationQueueItem {
  id: string;
  brand: string;
  model: string;
  engine_code: string | null;
  year: number | null;
  mileage_km: number | null;
  title: string | null;
  description: string;
  created_at: string;
  is_moderated: boolean;
  is_approved: boolean;
  moderator_note: string | null;
  moderated_at: string | null;
  reporter_email: string | null;
}

export interface AdminStats {
  user_count: number;
  vehicle_count: number;
  chronic_issue_count: number;
  diagnosis_count: number;
  report_query_count: number;
  confirmation_count: number;
  pending_report_count: number;
  approved_report_count: number;
  rejected_report_count: number;
}

export interface TopQueriedVehicle {
  brand: string;
  model: string;
  query_count: number;
}

export interface DiagnosisResult {
  id: string;
  vehicle_id: string;
  user_description: string;
  matched_chronic_issue_id: string | null;
  matched_chronic_issue: ChronicIssue | null;
  llm_diagnosis: string | null;
  probable_causes: string[] | null;
  confidence: "low" | "medium" | "high" | null;
  based_on_known_chronic_issue: boolean | null;
  estimated_cost_min_try: number | null;
  estimated_cost_max_try: number | null;
  urgency_level: string | null;
  status: "pending" | "completed" | "failed";
}

export interface HealthPassport {
  id: string;
  vehicle_id: string;
  score: number;
}

/**
 * Kullanıcının gönderdiği ham arıza bildirimi (crowdsource).
 * Moderasyondan geçene kadar kronik arıza aramalarında görünmez;
 * is_moderated/is_approved ikilisi durumu belirler.
 */
export interface IssueReport {
  id: string;
  brand: string;
  model: string;
  engine_code: string | null;
  year: number | null;
  mileage_km: number | null;
  title: string | null;
  description: string;
  is_moderated: boolean;
  is_approved: boolean;
  created_at: string;
}
