"use client";

import { useMemo, useState } from "react";
import {
  Calendar,
  Compass,
  Loader2,
  MapPin,
  Search,
  SlidersHorizontal,
  Users,
  Wallet,
  X,
} from "lucide-react";
import { GROUP_OPTIONS, INTEREST_OPTIONS, TRANSPORT_OPTIONS } from "@/lib/api";
import type { PoiSummary, TripRequest, ZoneInfo } from "@/lib/types";

interface TripFormProps {
  request: TripRequest;
  onChange: (next: TripRequest) => void;
  pois: PoiSummary[];
  zones: ZoneInfo[];
  loading: boolean;
  onSubmit: (rainMode?: boolean) => void;
  onSelectPoiDetail: (poiId: string) => void;
}

export function TripForm({
  request,
  onChange,
  pois,
  zones,
  loading,
  onSubmit,
  onSelectPoiDetail,
}: TripFormProps) {
  const [poiQuery, setPoiQuery] = useState("");
  const [zoneFilter, setZoneFilter] = useState<string>("all");
  const [showAdvanced, setShowAdvanced] = useState(false);

  const poiById = useMemo(() => {
    const m = new Map<string, PoiSummary>();
    pois.forEach((p) => m.set(p.id, p));
    return m;
  }, [pois]);

  const filteredPois = useMemo(() => {
    const q = poiQuery.trim().toLowerCase();
    return pois.filter((p) => {
      if (zoneFilter !== "all" && p.zone_id !== zoneFilter) return false;
      if (!q) return true;
      return p.name_vi.toLowerCase().includes(q) || p.category.toLowerCase().includes(q);
    });
  }, [pois, poiQuery, zoneFilter]);

  function update<K extends keyof TripRequest>(key: K, val: TripRequest[K]) {
    onChange({ ...request, [key]: val });
  }

  function toggleList(key: "must_visit" | "avoid" | "interests", val: string) {
    const cur = request[key];
    const exists = cur.includes(val);
    const next = exists ? cur.filter((x) => x !== val) : [...cur, val];
    // Nếu chọn must_visit thì gỡ khỏi avoid và ngược lại
    if (key === "must_visit" && !exists) {
      onChange({ ...request, must_visit: next, avoid: request.avoid.filter((x) => x !== val) });
    } else if (key === "avoid" && !exists) {
      onChange({ ...request, avoid: next, must_visit: request.must_visit.filter((x) => x !== val) });
    } else {
      update(key, next);
    }
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit(false);
      }}
      className="rounded-2xl border border-karst-200/80 bg-white p-4 shadow-sm space-y-4"
    >
      <div className="flex items-center justify-between border-b border-karst-100 pb-3">
        <div className="flex items-center gap-2">
          <Compass className="h-4 w-4 text-karst-700" />
          <h2 className="text-sm font-semibold text-karst-950">Tuỳ chỉnh thông số hành trình</h2>
        </div>
        <span className="text-[11px] font-medium text-karst-500">Ninh Bình cũ · 49 điểm</span>
      </div>

      {/* Ngân sách + Số ngày + Số người */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div>
          <label className="flex items-center gap-1.5 text-xs font-medium text-karst-800 mb-1">
            <Wallet className="h-3.5 w-3.5 text-karst-600" />
            Ngân sách (VNĐ)
          </label>
          <div className="flex gap-1.5">
            <input
              type="number"
              min={300000}
              step={100000}
              value={request.budget_vnd ?? ""}
              onChange={(e) => update("budget_vnd", e.target.value ? Number(e.target.value) : null)}
              className="w-full rounded-xl border border-karst-200 px-3 py-2 text-sm focus:border-karst-500 focus:outline-none focus:ring-2 focus:ring-karst-500/20"
              placeholder="3500000"
            />
            <select
              value={request.budget_scope}
              onChange={(e) => update("budget_scope", e.target.value as TripRequest["budget_scope"])}
              className="rounded-xl border border-karst-200 bg-limestone-50 px-2 py-2 text-xs font-medium text-karst-800 focus:border-karst-500 focus:outline-none"
            >
              <option value="total">Tổng</option>
              <option value="per_person">/ người</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="flex items-center gap-1 text-xs font-medium text-karst-800 mb-1">
              <Calendar className="h-3.5 w-3.5 text-karst-600" />
              Số ngày
            </label>
            <select
              value={request.num_days ?? 2}
              onChange={(e) => update("num_days", Number(e.target.value))}
              className="w-full rounded-xl border border-karst-200 bg-white px-2.5 py-2 text-sm focus:border-karst-500 focus:outline-none"
            >
              {[1, 2, 3, 4, 5].map((d) => (
                <option key={d} value={d}>
                  {d} ngày {d > 1 ? `${d - 1} đêm` : "(đi về)"}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="flex items-center gap-1 text-xs font-medium text-karst-800 mb-1">
              <Users className="h-3.5 w-3.5 text-karst-600" />
              Số người
            </label>
            <input
              type="number"
              min={1}
              max={20}
              value={request.num_people ?? 2}
              onChange={(e) => {
                const n = Math.max(1, Number(e.target.value) || 1);
                update("num_people", n);
              }}
              className="w-full rounded-xl border border-karst-200 px-3 py-2 text-sm focus:border-karst-500 focus:outline-none"
            />
          </div>
        </div>
      </div>

      {/* Ngày khởi hành + Phương tiện + Nhóm khách */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
        <div>
          <label className="block text-xs font-medium text-karst-800 mb-1">Ngày khởi hành</label>
          <input
            type="date"
            value={request.start_date ?? ""}
            onChange={(e) => update("start_date", e.target.value || null)}
            className="w-full rounded-xl border border-karst-200 px-2.5 py-2 text-xs text-karst-950 focus:border-karst-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-karst-800 mb-1">Phương tiện</label>
          <select
            value={request.transport_mode ?? "car"}
            onChange={(e) => update("transport_mode", e.target.value as TripRequest["transport_mode"])}
            className="w-full rounded-xl border border-karst-200 bg-white px-2.5 py-2 text-xs focus:border-karst-500 focus:outline-none"
          >
            {TRANSPORT_OPTIONS.map((t) => (
              <option key={t.id} value={t.id}>
                {t.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-karst-800 mb-1">Nhóm khách</label>
          <select
            value={request.group_type ?? "cap_doi"}
            onChange={(e) => update("group_type", e.target.value as TripRequest["group_type"])}
            className="w-full rounded-xl border border-karst-200 bg-white px-2.5 py-2 text-xs focus:border-karst-500 focus:outline-none"
          >
            {GROUP_OPTIONS.map((g) => (
              <option key={g.id} value={g.id}>
                {g.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Sở thích */}
      <div>
        <label className="block text-xs font-medium text-karst-800 mb-1.5">Sở thích ưu tiên</label>
        <div className="flex flex-wrap gap-1.5">
          {INTEREST_OPTIONS.map((opt) => {
            const active = request.interests.includes(opt.id);
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => toggleList("interests", opt.id)}
                className={`rounded-full px-2.5 py-1 text-xs font-medium transition border ${
                  active
                    ? "border-karst-700 bg-karst-700 text-white shadow-sm"
                    : "border-karst-200 bg-limestone-50 text-karst-700 hover:border-karst-400"
                }`}
              >
                {opt.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Điểm muốn đi (must_visit) & bộ chọn POI */}
      <div className="rounded-xl border border-karst-200/70 bg-limestone-50/50 p-3 space-y-2.5">
        <div className="flex items-center justify-between gap-2">
          <label className="flex items-center gap-1.5 text-xs font-semibold text-karst-900">
            <MapPin className="h-3.5 w-3.5 text-karst-700" />
            Địa điểm muốn đến ({request.must_visit.length})
          </label>
          <span className="text-[11px] text-karst-500">Có thể bấm trực tiếp trên bản đồ</span>
        </div>

        {/* Selected chips */}
        {request.must_visit.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {request.must_visit.map((pid) => {
              const p = poiById.get(pid);
              return (
                <span
                  key={pid}
                  className="inline-flex items-center gap-1 rounded-full bg-karst-700 px-2.5 py-0.5 text-xs font-medium text-white"
                >
                  <button
                    type="button"
                    onClick={() => onSelectPoiDetail(pid)}
                    className="hover:underline"
                    title="Xem chi tiết điểm"
                  >
                    {p?.name_vi ?? pid}
                  </button>
                  <button
                    type="button"
                    onClick={() => toggleList("must_visit", pid)}
                    className="rounded-full p-0.5 hover:bg-karst-600"
                    aria-label={`Bỏ ${p?.name_vi ?? pid}`}
                  >
                    <X className="h-3 w-3" />
                  </button>
                </span>
              );
            })}
          </div>
        )}

        {request.avoid.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] font-medium text-rose-700">Tránh:</span>
            {request.avoid.map((pid) => (
              <span
                key={pid}
                className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-medium text-rose-800"
              >
                {poiById.get(pid)?.name_vi ?? pid}
                <button type="button" onClick={() => toggleList("avoid", pid)}>
                  <X className="h-3 w-3" />
                </button>
              </span>
            ))}
          </div>
        )}

        {/* Filter + Search */}
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="h-3.5 w-3.5 text-karst-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={poiQuery}
              onChange={(e) => setPoiQuery(e.target.value)}
              placeholder="Tìm Tràng An, Hang Múa, Bái Đính..."
              className="w-full rounded-lg border border-karst-200 bg-white pl-8 pr-2.5 py-1.5 text-xs focus:border-karst-500 focus:outline-none"
            />
          </div>
          <select
            value={zoneFilter}
            onChange={(e) => setZoneFilter(e.target.value)}
            className="rounded-lg border border-karst-200 bg-white px-2 py-1.5 text-xs text-karst-800 max-w-[140px]"
          >
            <option value="all">Tất cả vùng</option>
            {zones.map((z) => (
              <option key={z.id} value={z.id}>
                {z.name_vi}
              </option>
            ))}
          </select>
        </div>

        {/* Scrollable POI list */}
        <div className="max-h-40 overflow-y-auto rounded-lg border border-karst-200/70 bg-white divide-y divide-karst-100">
          {filteredPois.slice(0, 30).map((p) => {
            const isMust = request.must_visit.includes(p.id);
            const isAvoid = request.avoid.includes(p.id);
            return (
              <div
                key={p.id}
                className="flex items-center justify-between gap-2 px-2.5 py-1.5 text-xs hover:bg-karst-50/70"
              >
                <div className="min-w-0">
                  <button
                    type="button"
                    onClick={() => onSelectPoiDetail(p.id)}
                    className="font-medium text-karst-950 hover:text-karst-700 hover:underline truncate block text-left"
                  >
                    {p.name_vi}
                  </button>
                  <div className="text-[11px] text-karst-500">
                    ~{p.default_duration_min}p ·{" "}
                    {p.default_cost_adult_vnd > 0
                      ? `${p.default_cost_adult_vnd.toLocaleString("vi-VN")}đ`
                      : "Miễn phí"}{" "}
                    · {p.rain_ok ? "Đi mưa OK" : "Ngoài trời"}
                  </div>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    type="button"
                    onClick={() => toggleList("must_visit", p.id)}
                    className={`rounded-md px-2 py-1 text-[11px] font-semibold transition ${
                      isMust
                        ? "bg-karst-700 text-white"
                        : "bg-karst-100 text-karst-800 hover:bg-karst-200"
                    }`}
                  >
                    {isMust ? "Đã chọn" : "+ Chọn"}
                  </button>
                  <button
                    type="button"
                    onClick={() => toggleList("avoid", p.id)}
                    title="Tránh địa điểm này"
                    className={`rounded-md px-1.5 py-1 text-[11px] transition ${
                      isAvoid
                        ? "bg-rose-600 text-white"
                        : "bg-limestone-100 text-karst-600 hover:bg-rose-100 hover:text-rose-700"
                    }`}
                  >
                    Tránh
                  </button>
                </div>
              </div>
            );
          })}
          {filteredPois.length === 0 && (
            <div className="px-3 py-4 text-center text-xs text-karst-500">Không tìm thấy địa điểm khớp</div>
          )}
        </div>
      </div>

      {/* Tuỳ chọn nâng cao */}
      <div>
        <button
          type="button"
          onClick={() => setShowAdvanced((s) => !s)}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-karst-700 hover:text-karst-950"
        >
          <SlidersHorizontal className="h-3.5 w-3.5" />
          {showAdvanced ? "Ẩn tuỳ chọn nâng cao" : "Tuỳ chọn nâng cao (trẻ em, người lớn tuổi, ăn chay, nhịp độ, khung giờ)"}
        </button>

        {showAdvanced && (
          <div className="mt-2.5 grid grid-cols-2 sm:grid-cols-3 gap-2.5 rounded-xl border border-karst-100 bg-limestone-50/50 p-3">
            <div>
              <label className="block text-[11px] font-medium text-karst-700 mb-1">Số trẻ em</label>
              <input
                type="number"
                min={0}
                max={Math.max(0, (request.num_people ?? 1) - 1)}
                value={request.num_children}
                onChange={(e) => update("num_children", Math.max(0, Number(e.target.value) || 0))}
                className="w-full rounded-lg border border-karst-200 bg-white px-2.5 py-1.5 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-medium text-karst-700 mb-1">Người lớn tuổi</label>
              <input
                type="number"
                min={0}
                max={request.num_people ?? 1}
                value={request.num_seniors}
                onChange={(e) => update("num_seniors", Math.max(0, Number(e.target.value) || 0))}
                className="w-full rounded-lg border border-karst-200 bg-white px-2.5 py-1.5 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-medium text-karst-700 mb-1">Nhịp độ</label>
              <select
                value={request.pace}
                onChange={(e) => update("pace", e.target.value as TripRequest["pace"])}
                className="w-full rounded-lg border border-karst-200 bg-white px-2 py-1.5 text-xs"
              >
                <option value="thong_tha">Thong thả</option>
                <option value="vua">Vừa phải</option>
                <option value="day">Lịch dày</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-medium text-karst-700 mb-1">Loại lưu trú</label>
              <select
                value={request.lodging_pref}
                onChange={(e) => update("lodging_pref", e.target.value as TripRequest["lodging_pref"])}
                className="w-full rounded-lg border border-karst-200 bg-white px-2 py-1.5 text-xs"
              >
                <option value="any">Linh hoạt</option>
                <option value="homestay">Homestay</option>
                <option value="khach_san">Khách sạn</option>
                <option value="resort">Resort</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-medium text-karst-700 mb-1">Giờ xuất phát</label>
              <input
                type="time"
                value={request.day_start}
                onChange={(e) => update("day_start", e.target.value)}
                className="w-full rounded-lg border border-karst-200 bg-white px-2 py-1.5 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-medium text-karst-700 mb-1">Giờ nghỉ tối</label>
              <input
                type="time"
                value={request.day_end}
                onChange={(e) => update("day_end", e.target.value)}
                className="w-full rounded-lg border border-karst-200 bg-white px-2 py-1.5 text-xs"
              />
            </div>
            <label className="col-span-2 sm:col-span-3 flex items-center gap-2 text-xs text-karst-800 pt-1">
              <input
                type="checkbox"
                checked={request.vegetarian}
                onChange={(e) => update("vegetarian", e.target.checked)}
                className="rounded border-karst-300 text-karst-700 focus:ring-karst-500"
              />
              Ưu tiên quán ăn có món chay / thuần chay
            </label>
          </div>
        )}
      </div>

      {/* Submit */}
      <button
        type="submit"
        disabled={loading}
        className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-karst-800 px-4 py-3 text-sm font-semibold text-white shadow-md shadow-karst-900/10 transition hover:bg-karst-900 disabled:opacity-60"
      >
        {loading ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            Đang tối ưu lịch trình bằng OR-Tools...
          </>
        ) : (
          <>
            <Compass className="h-4 w-4" />
            Tạo lịch trình Ninh Bình tối ưu
          </>
        )}
      </button>
    </form>
  );
}
