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

/**
 * Bir sistemde KAÇ kayıt olduğu -- puan DEĞİL.
 *
 * Puanlama kaldırıldı: şikayet sayısı bir kesirin yalnızca payı. Kaç
 * aracın yolda olduğunu bilmediğimiz için "34 kayıt"ın ne kadar kötü
 * olduğunu söyleyemeyiz -- ve en çok satan araç en çok şikayeti
 * topladığı için skor, güvenilirliği değil satış hacmini ölçüyordu.
 */
export interface CategorySummary {
  category: string;
  label: string;
  issue_count: number;
  /** Fren / süspansiyon: kaza riski, sayıdan bağımsız olarak vurgulanır. */
  safety_critical: boolean;
  /** Bu sistemde neye bakılacağı: en çok doğrulanmış birkaç kayıt. */
  top_issues: ChronicIssue[];
}

export interface VehicleReport {
  brand: string;
  model: string;
  engine_code: string | null;
  year: number | null;
  mileage_km: number | null;
  known_issues: ChronicIssue[];
  category_summaries: CategorySummary[];
  top_risks: ChronicIssue[];
  seller_questions: string[];
  inspection_checklist: string[];

  // --- Veri kapsamı: rapor puan vermediği için bunlar asıl bilgidir ---
  issue_count: number;
  /** Seçilen motora ait kayıt sayısı. */
  engine_specific_count: number;
  /** Motoru belirtilmemiş, model geneline ait kayıt sayısı. */
  model_wide_count: number;
  safety_critical_count: number;

  total_verifications: number;
  data_confidence: "low" | "medium" | "high";

  /**
   * Zorunlu muayeneden (UK MOT) gelen arıza oranları.
   *
   * Kronik arıza kayıtlarından AYRI gösterilir: kronik arıza kaydı NEDEN'i
   * anlatır, bu ise yalnızca ne sıklıkta olduğunu ölçer. Kronik arıza kaydı
   * olmayan araçlarda tek veri kaynağı bu olabilir -- Renault, Peugeot,
   * Citroën, Dacia, Škoda, Seat, Opel ABD'de satılmadığı için NHTSA'da hiç
   * kayıtları yok.
   */
  inspection_stats: InspectionStat[];
  /** OGL v3.0 atfı zorunlu; gösterilmek üzere taşınır. */
  inspection_sources: string[];
  /** MOT'un ölçmediği kategoriler (motor, şanzıman). */
  inspection_uncovered: string[];
  /**
   * Kullanılabilir muayene verisi var mı? `inspection_stats` boşken
   * "veri yok" ile "veri var, hiçbir sistem ortalamanın üstünde değil"
   * durumlarını ayırır.
   */
  inspection_data_available: boolean;
}

export interface InspectionStat {
  category: string;
  /** "Fren diski" gibi somut bileşen adı -- kategoriden daha kullanışlı. */
  component_label: string;
  /** Ortalamaya göre konum. 1.0 = ortalama, 1.8 = 1,8 kat sık. */
  relative_risk: number;
  failure_rate: number;
  baseline_rate: number;
  /** Kaç test üzerinden -- güven seviyesinin kendisi. */
  test_count: number;
  vehicle_age_years: number;
  data_year: number;
}

/** Editoryal araç haberi. Kaynak adı ve kaynak tarihi her zaman dolu. */
export type NewsKind = "recall" | "launch" | "price";

export interface NewsItem {
  id: string;
  kind: NewsKind;
  title: string;
  summary: string;
  body: string | null;
  brand: string | null;
  model: string | null;
  source_name: string;
  source_url: string | null;
  /** Kaynağın bilgiyi yayımladığı tarih (ISO), bizim yayın tarihimiz değil. */
  source_date: string;
  published_at: string | null;
}

export interface NewsItemAdmin extends NewsItem {
  status: "draft" | "published";
  created_at: string;
  updated_at: string;
}

export interface NewsItemWrite {
  kind: NewsKind;
  title: string;
  summary: string;
  body?: string | null;
  brand?: string | null;
  model?: string | null;
  source_name: string;
  source_url?: string | null;
  source_date: string;
}

export interface ReportQuery {
  id: string;
  brand: string;
  model: string;
  engine_code: string | null;
  year: number | null;
  mileage_km: number | null;
  issue_count: number;
  safety_critical_count: number;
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

/**
 * Teşhis sonucunun ekranda gösterilen kısmı. Kayıtlı teşhis (DiagnosisResult)
 * ve kaydedilmeyen hızlı teşhis aynı görünümü paylaşır.
 */
export type DiagnosisView = Pick<
  DiagnosisResult,
  | "status"
  | "llm_diagnosis"
  | "probable_causes"
  | "confidence"
  | "based_on_known_chronic_issue"
  | "estimated_cost_min_try"
  | "estimated_cost_max_try"
  | "urgency_level"
  | "matched_chronic_issue"
>;

/** Garaja eklenmeden alınan teşhis. `id` yok: hiçbir şey saklanmaz. */
export type QuickDiagnosisResult = DiagnosisView;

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
