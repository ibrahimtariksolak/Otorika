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

export interface DiagnosisResult {
  id: string;
  vehicle_id: string;
  user_description: string;
  matched_chronic_issue_id: string | null;
  llm_diagnosis: string | null;
  estimated_cost_min_try: number | null;
  estimated_cost_max_try: number | null;
  urgency_level: string | null;
  status: "pending" | "completed" | "failed";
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

export interface HealthPassport {
  id: string;
  vehicle_id: string;
  score: number;
}
