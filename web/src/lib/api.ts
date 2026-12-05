import type {
  ChatResponse,
  HealthResponse,
  ParseResponse,
  PlanResponse,
  PoiDetail,
  PoiSummary,
  ReplanChange,
  TripRequest,
  ZoneInfo,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = `Lỗi API (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (body?.detail?.message) detail = body.detail.message;
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => apiFetch<HealthResponse>("/health"),
  zones: () => apiFetch<ZoneInfo[]>("/zones"),
  pois: (params?: { zone_id?: string; category?: string; rain_ok?: boolean; q?: string }) => {
    const sp = new URLSearchParams();
    if (params?.zone_id) sp.set("zone_id", params.zone_id);
    if (params?.category) sp.set("category", params.category);
    if (params?.rain_ok !== undefined) sp.set("rain_ok", String(params.rain_ok));
    if (params?.q) sp.set("q", params.q);
    const qs = sp.toString();
    return apiFetch<PoiSummary[]>(`/poi${qs ? `?${qs}` : ""}`);
  },
  poiDetail: (id: string) => apiFetch<PoiDetail>(`/poi/${encodeURIComponent(id)}`),
  parse: (text: string) =>
    apiFetch<ParseResponse>("/parse", {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  plan: (request: TripRequest, rainMode = false) =>
    apiFetch<PlanResponse>("/plan", {
      method: "POST",
      body: JSON.stringify({ request, rain_mode: rainMode }),
    }),
  replan: (itineraryId: string, change: ReplanChange) =>
    apiFetch<PlanResponse>("/replan", {
      method: "POST",
      body: JSON.stringify({ itinerary_id: itineraryId, change }),
    }),
  chat: (question: string, itineraryId?: string | null) =>
    apiFetch<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({ question, itinerary_id: itineraryId || null }),
    }),
};

export function formatVnd(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "0 đ";
  return `${Math.round(amount).toLocaleString("vi-VN")} đ`;
}

export const INTEREST_OPTIONS: Array<{ id: string; label: string }> = [
  { id: "thien_nhien", label: "Thiên nhiên & Hang động" },
  { id: "chup_anh", label: "Chụp ảnh / Check-in" },
  { id: "lich_su", label: "Lịch sử & Di sản" },
  { id: "tam_linh", label: "Tâm linh / Chùa chiền" },
  { id: "am_thuc", label: "Ẩm thực đặc sản" },
  { id: "nghi_duong", label: "Nghỉ dưỡng" },
  { id: "lang_nghe", label: "Làng nghề" },
  { id: "phieu_luu", label: "Leo núi / Khám phá" },
  { id: "giai_tri_dem", label: "Giải trí buổi tối" },
  { id: "van_hoa", label: "Văn hoá bản địa" },
];

export const GROUP_OPTIONS: Array<{ id: NonNullable<TripRequest["group_type"]>; label: string }> = [
  { id: "cap_doi", label: "Cặp đôi" },
  { id: "gia_dinh", label: "Gia đình" },
  { id: "gia_dinh_tre_nho", label: "Gia đình có trẻ nhỏ" },
  { id: "nguoi_lon_tuoi", label: "Người lớn tuổi" },
  { id: "nhom_ban", label: "Nhóm bạn" },
  { id: "mot_minh", label: "Đi một mình" },
];

export const TRANSPORT_OPTIONS: Array<{
  id: NonNullable<TripRequest["transport_mode"]>;
  label: string;
}> = [
  { id: "car", label: "Ô tô cá nhân" },
  { id: "motorbike", label: "Xe máy (không cao tốc)" },
  { id: "rental_car_driver", label: "Thuê xe có tài xế" },
  { id: "bus_train", label: "Tàu hoả / Limousine" },
];

export const DAY_COLORS = [
  "#0f766e", // Day 1: Deep Teal/Emerald
  "#b45309", // Day 2: Warm Amber
  "#1d4ed8", // Day 3: Royal Blue
  "#be123c", // Day 4: Crimson
  "#6d28d9", // Day 5: Violet
];

export const SAMPLE_PROMPTS: Array<{ label: string; text: string }> = [
  {
    label: "Cặp đôi 2N1Đ · 3 triệu · Xe máy",
    text: "2 người đi Ninh Bình 2N1Đ ngân sách 3 củ bằng xe máy, thích chụp ảnh, muốn đi Tràng An và Hang Múa",
  },
  {
    label: "Gia đình có trẻ nhỏ · 3N2Đ · Ô tô",
    text: "Gia đình 4 người có 1 bé đi Ninh Bình 3 ngày bằng ô tô ngân sách 7 triệu, muốn đi Tràng An và Vườn chim Thung Nham, nhịp độ thong thả",
  },
  {
    label: "Người lớn tuổi · 2N1Đ · Tâm linh",
    text: "Đưa 2 bác lớn tuổi đi Ninh Bình 2N1Đ tổng 4 người ngân sách 6 triệu, thuê xe có tài xế, thích Chùa Bái Đính và Cố đô Hoa Lư, tránh Hang Múa",
  },
  {
    label: "Nhóm bạn 1 ngày · Limousine",
    text: "Nhóm 4 bạn đi Ninh Bình 1 ngày bằng limousine ngân sách 1tr2/người, thích Tam Cốc và Hang Múa",
  },
];

export const DEFAULT_TRIP_REQUEST: TripRequest = {
  budget_vnd: 3500000,
  budget_scope: "total",
  num_days: 2,
  num_people: 2,
  must_visit: ["trang-an", "hang-mua"],
  wish_visit: [],
  avoid: [],
  num_children: 0,
  num_seniors: 0,
  start_date: "2027-05-29",
  origin: "ha_noi",
  budget_includes_intercity: true,
  transport_mode: "car",
  group_type: "cap_doi",
  interests: ["thien_nhien", "chup_anh", "am_thuc"],
  activity_level: null,
  pace: "vua",
  vegetarian: false,
  allergies: [],
  lodging_pref: "any",
  day_start: "07:30",
  day_end: "21:00",
  max_leg_min: 90,
  language: "vi",
};

export function encodeRequestToQuery(req: TripRequest): string {
  try {
    const json = JSON.stringify(req);
    const bytes = new TextEncoder().encode(json);
    let bin = "";
    bytes.forEach((b) => {
      bin += String.fromCharCode(b);
    });
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  } catch {
    return "";
  }
}

export function decodeRequestFromQuery(encoded: string): TripRequest | null {
  try {
    const padded = encoded.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((encoded.length + 3) % 4);
    const bin = atob(padded);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i += 1) bytes[i] = bin.charCodeAt(i);
    const parsed = JSON.parse(new TextDecoder().decode(bytes));
    return { ...DEFAULT_TRIP_REQUEST, ...parsed };
  } catch {
    return null;
  }
}
