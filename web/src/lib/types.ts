export type TransportMode = "motorbike" | "car" | "rental_car_driver" | "bus_train";
export type GroupType =
  | "gia_dinh_tre_nho"
  | "nguoi_lon_tuoi"
  | "cap_doi"
  | "nhom_ban"
  | "mot_minh"
  | "gia_dinh";
export type Pace = "thong_tha" | "vua" | "day";
export type LodgingPref = "any" | "homestay" | "resort" | "khach_san";

export interface TripRequest {
  budget_vnd: number | null;
  budget_scope: "total" | "per_person";
  num_days: number | null;
  num_people: number | null;
  must_visit: string[];
  wish_visit: string[];
  avoid: string[];
  num_children: number;
  num_seniors: number;
  start_date: string | null;
  origin: string;
  budget_includes_intercity: boolean;
  transport_mode: TransportMode | null;
  group_type: GroupType | null;
  interests: string[];
  activity_level: number | null;
  pace: Pace;
  vegetarian: boolean;
  allergies: string[];
  lodging_pref: LodgingPref;
  day_start: string;
  day_end: string;
  max_leg_min: number;
  language: "vi" | "en";
  missing_fields?: string[];
  unmatched_places?: string[];
}

export interface PoiSummary {
  id: string;
  name_vi: string;
  zone_id: string;
  category: string;
  tags: string[];
  lat: number;
  lon: number;
  popularity: number;
  physical_level: number;
  rain_ok: boolean;
  default_duration_min: number;
  default_cost_adult_vnd: number;
  confidence: "high" | "medium" | "low";
  needs_review: boolean;
}

export interface ZoneInfo {
  id: string;
  name_vi: string;
  lat: number;
  lon: number;
  radius_km: number;
  is_lodging_hub: boolean;
  note?: string | null;
}

export interface PoiDetail {
  id: string;
  name_vi: string;
  name_en?: string | null;
  zone_id: string;
  category: string;
  tags: string[];
  address?: string | null;
  ward_new?: string | null;
  district_old?: string | null;
  description_vi?: string | null;
  lat: number;
  lon: number;
  physical_level: number;
  rain_ok: boolean;
  indoor_outdoor: string;
  phone?: string | null;
  website?: string | null;
  tips?: string[];
  options: Array<{
    id: string;
    name_vi: string;
    duration_min: number;
    costs: Array<{
      cost_type: string;
      label_vi: string;
      billing_unit: string;
      price_adult?: number | null;
      price_child?: number | null;
      price_senior?: number | null;
      price_min?: number | null;
      price_max?: number | null;
    }>;
  }>;
  open_hours: {
    seasons: Array<{
      name: string;
      weekday: [string, string][];
      entry_close: string;
    }>;
    closed_weekdays: string[];
  };
  meta: {
    confidence: "high" | "medium" | "low";
    needs_review: boolean;
    last_verified?: string | null;
  };
  sources: Record<string, { url?: string | null; title?: string | null; type?: string }>;
}

export interface ItineraryItem {
  type: "start" | "poi" | "meal" | "travel" | "lodging" | "rest" | "end" | "intercity";
  start: string;
  end: string;
  ref_id?: string | null;
  option_id?: string | null;
  name: string;
  cost_vnd: number;
  cost_detail: Record<string, number>;
  from_id?: string | null;
  to_id?: string | null;
  mode?: string | null;
  distance_km?: number | null;
  maps_url?: string | null;
  why: string[];
  notes: string[];
  confidence?: "high" | "medium" | "low" | null;
}

export interface DayPlan {
  day_index: number;
  date?: string | null;
  items: ItineraryItem[];
  lodging_id?: string | null;
}

export interface WarningItem {
  code: string;
  severity: "info" | "warning" | "critical";
  message: string;
  ref_id?: string | null;
}

export interface AlternativeItem {
  kind: "rain" | "swap" | "cheaper" | "crowd";
  for_ref_id?: string | null;
  candidates: string[];
  note?: string | null;
}

export interface Itinerary {
  id: string;
  status: "ok" | "infeasible" | "partial";
  request: TripRequest;
  days: DayPlan[];
  cost_breakdown: Record<string, number>;
  total_cost: number;
  budget?: number | null;
  warnings: WarningItem[];
  alternatives: AlternativeItem[];
  infeasible_reasons: string[];
  suggestions: string[];
  repair_log: string[];
  data_version?: string | null;
}

export interface MapMarker {
  type: "poi" | "meal" | "lodging";
  name: string;
  lat: number;
  lon: number;
  category?: string;
  zone_id?: string;
  rain_ok?: boolean;
  physical_level?: number;
  needs_review?: boolean;
  lodging_type?: string;
  address?: string | null;
  price_min?: number | null;
  price_max?: number | null;
}

export interface PlanResponse {
  itinerary: Itinerary;
  narrative: string;
  guard_ok: boolean;
  narrative_engine: string;
  markers: Record<string, MapMarker>;
  route_geometries: Record<string, [number, number][]>;
}

export interface ParseResponse {
  trip_request: TripRequest;
  missing_fields: string[];
  unmatched_places: string[];
  followup_questions: string[];
  engine: string;
}

export interface ReplanChange {
  action: "swap_poi" | "remove_poi" | "rain_mode" | "reduce_budget" | "running_late";
  target_poi_id?: string | null;
  replacement_poi_id?: string | null;
  new_budget_vnd?: number | null;
  current_day?: number | null;
  current_time?: string | null;
}

export interface ChatResponse {
  answer: string;
  sources: Array<{ key: string; title: string; url: string }>;
  matched_ids: string[];
}

export interface HealthResponse {
  status: string;
  pois: number;
  restaurants: number;
  lodgings: number;
  zones: number;
}
