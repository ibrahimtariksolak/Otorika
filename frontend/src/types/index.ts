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
