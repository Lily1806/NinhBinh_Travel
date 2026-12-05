"use client";

import {
  BedDouble,
  Car,
  Clock,
  ExternalLink,
  Info,
  MapPin,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  Utensils,
} from "lucide-react";
import { DAY_COLORS, formatVnd } from "@/lib/api";
import type { DayPlan, MapMarker } from "@/lib/types";

interface DayTimelineProps {
  days: DayPlan[];
  markers: Record<string, MapMarker>;
  activeDay: number | null;
  onChangeActiveDay: (day: number | null) => void;
  selectedRefId: string | null;
  onSelectRef: (refId: string) => void;
  onOpenPoiDetail: (poiId: string) => void;
  onSwapPoi: (poiId: string) => void;
  onRemovePoi: (poiId: string) => void;
  busy: boolean;
}

function ConfidenceBadge({ level }: { level?: "high" | "medium" | "low" | null }) {
  if (!level) return null;
  if (level === "high") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-800 border border-emerald-200">
        <ShieldCheck className="h-3 w-3" /> Đã xác minh
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-800 border border-amber-200">
      <ShieldAlert className="h-3 w-3" /> Cần kiểm tra lại
    </span>
  );
}

export function DayTimeline({
  days,
  markers,
  activeDay,
  onChangeActiveDay,
  selectedRefId,
  onSelectRef,
  onOpenPoiDetail,
  onSwapPoi,
  onRemovePoi,
  busy,
}: DayTimelineProps) {
  const visibleDays = days.filter((d) => activeDay === null || d.day_index === activeDay);

  return (
    <div className="space-y-4">
      {/* Day filter pills */}
      <div className="flex flex-wrap items-center gap-2 no-print">
        <button
          type="button"
          onClick={() => onChangeActiveDay(null)}
          className={`rounded-full px-3 py-1.5 text-xs font-semibold transition border ${
            activeDay === null
              ? "border-karst-800 bg-karst-800 text-white"
              : "border-karst-200 bg-white text-karst-700 hover:bg-karst-50"
          }`}
        >
          Tất cả ({days.length} ngày)
        </button>
        {days.map((d) => {
          const color = DAY_COLORS[(d.day_index - 1) % DAY_COLORS.length];
          const isAct = activeDay === d.day_index;
          return (
            <button
              key={d.day_index}
              type="button"
              onClick={() => onChangeActiveDay(d.day_index)}
              style={isAct ? { backgroundColor: color, borderColor: color } : undefined}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition border ${
                isAct ? "text-white shadow-sm" : "border-karst-200 bg-white text-karst-800 hover:bg-karst-50"
              }`}
            >
              Ngày {d.day_index}
              {d.date ? ` · ${d.date}` : ""}
            </button>
          );
        })}
      </div>

      {/* Day sections */}
      {visibleDays.map((day) => {
        const color = DAY_COLORS[(day.day_index - 1) % DAY_COLORS.length];
        const lodging = day.lodging_id ? markers[day.lodging_id] : null;
        return (
          <div
            key={day.day_index}
            className="rounded-2xl border border-karst-200/80 bg-white p-4 shadow-sm space-y-3"
          >
            <div className="flex items-center justify-between border-b border-karst-100 pb-2.5">
              <div className="flex items-center gap-2.5">
                <span
                  className="inline-flex h-7 w-7 items-center justify-center rounded-lg text-xs font-bold text-white"
                  style={{ backgroundColor: color }}
                >
                  N{day.day_index}
                </span>
                <div>
                  <h3 className="text-sm font-bold text-karst-950">
                    Ngày {day.day_index} {day.date ? `(${day.date})` : ""}
                  </h3>
                  <p className="text-[11px] text-karst-500">
                    {day.items.filter((x) => x.type === "poi").length} điểm tham quan ·{" "}
                    {day.items.filter((x) => x.type === "meal").length} bữa ăn
                  </p>
                </div>
              </div>
            </div>

            <ol className="relative space-y-2.5">
              {day.items.map((item, idx) => {
                const isSelected = Boolean(item.ref_id && selectedRefId === item.ref_id);

                if (item.type === "travel" || item.type === "intercity") {
                  return (
                    <li
                      key={`${day.day_index}-${idx}`}
                      className="flex items-center justify-between gap-2 rounded-xl bg-limestone-50 px-3 py-2 text-xs text-karst-700 border border-dashed border-karst-200"
                    >
                      <div className="flex items-center gap-2 min-w-0">
                        <Car className="h-3.5 w-3.5 shrink-0 text-karst-500" />
                        <span className="font-mono text-[11px] text-karst-500 shrink-0">
                          {item.start}–{item.end}
                        </span>
                        <span className="truncate font-medium">{item.name}</span>
                        {item.distance_km !== null && item.distance_km !== undefined && (
                          <span className="text-[11px] text-karst-500 shrink-0">
                            ({item.distance_km.toFixed(1)} km)
                          </span>
                        )}
                      </div>
                      {item.maps_url && (
                        <a
                          href={item.maps_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-[11px] font-semibold text-karst-700 hover:text-karst-950 shrink-0 no-print"
                        >
                          Chỉ đường <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </li>
                  );
                }

                if (item.type === "meal") {
                  return (
                    <li
                      key={`${day.day_index}-${idx}`}
                      onClick={() => item.ref_id && onSelectRef(item.ref_id)}
                      className={`cursor-pointer rounded-xl border p-3 transition ${
                        isSelected
                          ? "border-amber-500 bg-amber-50/70 ring-2 ring-amber-500/20"
                          : "border-amber-200/80 bg-amber-50/30 hover:border-amber-300"
                      }`}
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="flex items-start gap-2.5 min-w-0">
                          <span className="mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-amber-100 text-amber-800">
                            <Utensils className="h-3.5 w-3.5" />
                          </span>
                          <div className="min-w-0">
                            <div className="flex items-center gap-2 text-[11px] font-mono text-amber-800">
                              <Clock className="h-3 w-3" />
                              {item.start} – {item.end}
                            </div>
                            <div className="font-semibold text-sm text-karst-950">{item.name}</div>
                            {item.why.length > 0 && (
                              <p className="text-xs text-amber-900/80 mt-0.5">{item.why.join(" · ")}</p>
                            )}
                          </div>
                        </div>
                        <div className="text-right shrink-0">
                          <div className="text-xs font-bold text-amber-900">~{formatVnd(item.cost_vnd)}</div>
                          {item.maps_url && (
                            <a
                              href={item.maps_url}
                              target="_blank"
                              rel="noreferrer"
                              onClick={(e) => e.stopPropagation()}
                              className="inline-flex items-center gap-1 text-[11px] text-amber-800 hover:underline mt-0.5 no-print"
                            >
                              Google Maps <ExternalLink className="h-3 w-3" />
                            </a>
                          )}
                        </div>
                      </div>
                    </li>
                  );
                }

                // POI card
                return (
                  <li
                    key={`${day.day_index}-${idx}`}
                    onClick={() => item.ref_id && onSelectRef(item.ref_id)}
                    className={`cursor-pointer rounded-xl border p-3.5 transition ${
                      isSelected
                        ? "border-karst-600 bg-karst-50/60 ring-2 ring-karst-600/20"
                        : "border-karst-200/80 bg-white hover:border-karst-400"
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="flex items-start gap-2.5 min-w-0 flex-1">
                        <span
                          className="mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-white"
                          style={{ backgroundColor: color }}
                        >
                          <MapPin className="h-3.5 w-3.5" />
                        </span>
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-mono text-xs font-semibold text-karst-700">
                              {item.start} – {item.end}
                            </span>
                            <ConfidenceBadge level={item.confidence} />
                          </div>
                          <h4 className="font-bold text-sm text-karst-950 mt-0.5">{item.name}</h4>

                          {item.why.length > 0 && (
                            <div className="mt-1.5 flex flex-wrap gap-1.5">
                              {item.why.map((reason, ri) => (
                                <span
                                  key={ri}
                                  className="rounded-md bg-karst-50 border border-karst-200/70 px-2 py-0.5 text-[11px] text-karst-800"
                                >
                                  ✓ {reason}
                                </span>
                              ))}
                            </div>
                          )}

                          {item.notes.length > 0 && (
                            <p className="mt-1.5 text-[11px] text-karst-600">{item.notes.join(" · ")}</p>
                          )}
                        </div>
                      </div>

                      <div className="text-right shrink-0">
                        <div className="text-sm font-bold text-karst-950">
                          {item.cost_vnd > 0 ? formatVnd(item.cost_vnd) : "Miễn phí"}
                        </div>
                        {Object.keys(item.cost_detail).length > 0 && (
                          <div className="text-[10px] text-karst-500 mt-0.5">
                            {Object.entries(item.cost_detail)
                              .slice(0, 2)
                              .map(([k, v]) => `${k}: ${v.toLocaleString("vi-VN")}đ`)
                              .join(" · ")}
                          </div>
                        )}
                      </div>
                    </div>

                    {/* Action buttons */}
                    {item.ref_id && (
                      <div className="mt-2.5 pt-2 border-t border-karst-100 flex flex-wrap items-center gap-2 no-print">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            if (item.ref_id) onOpenPoiDetail(item.ref_id);
                          }}
                          className="inline-flex items-center gap-1 rounded-lg bg-karst-50 px-2.5 py-1 text-[11px] font-semibold text-karst-800 hover:bg-karst-100"
                        >
                          <Info className="h-3 w-3" /> Chi tiết & nguồn
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={(e) => {
                            e.stopPropagation();
                            if (item.ref_id) onSwapPoi(item.ref_id);
                          }}
                          className="inline-flex items-center gap-1 rounded-lg bg-limestone-100 px-2.5 py-1 text-[11px] font-semibold text-karst-800 hover:bg-limestone-200 disabled:opacity-50"
                        >
                          <RefreshCw className="h-3 w-3" /> Đổi điểm này
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={(e) => {
                            e.stopPropagation();
                            if (item.ref_id) onRemovePoi(item.ref_id);
                          }}
                          className="inline-flex items-center gap-1 rounded-lg bg-rose-50 px-2.5 py-1 text-[11px] font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                        >
                          <Trash2 className="h-3 w-3" /> Bỏ điểm
                        </button>
                        {item.maps_url && (
                          <a
                            href={item.maps_url}
                            target="_blank"
                            rel="noreferrer"
                            onClick={(e) => e.stopPropagation()}
                            className="ml-auto inline-flex items-center gap-1 text-[11px] font-semibold text-karst-700 hover:underline"
                          >
                            Google Maps <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                    )}
                  </li>
                );
              })}
            </ol>

            {/* Lodging footer */}
            {lodging && (
              <div className="flex items-center justify-between gap-2 rounded-xl border border-indigo-200/80 bg-indigo-50/60 px-3 py-2.5 text-xs">
                <div className="flex items-center gap-2 min-w-0">
                  <BedDouble className="h-4 w-4 shrink-0 text-indigo-700" />
                  <div className="min-w-0">
                    <span className="font-semibold text-indigo-950">Lưu trú đêm {day.day_index}: </span>
                    <span className="font-bold text-indigo-900">{lodging.name}</span>
                    {lodging.lodging_type && (
                      <span className="ml-1.5 rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-medium text-indigo-800">
                        {lodging.lodging_type}
                      </span>
                    )}
                  </div>
                </div>
                {lodging.price_min && lodging.price_max && (
                  <span className="text-[11px] font-semibold text-indigo-800 shrink-0">
                    {formatVnd(lodging.price_min)} – {formatVnd(lodging.price_max)}/đêm
                  </span>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
