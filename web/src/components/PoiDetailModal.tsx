"use client";

import { useEffect, useState } from "react";
import {
  Clock,
  CloudRain,
  ExternalLink,
  Loader2,
  MapPin,
  Phone,
  ShieldCheck,
  Ticket,
  X,
} from "lucide-react";
import { api, formatVnd } from "@/lib/api";
import type { PoiDetail } from "@/lib/types";

interface PoiDetailModalProps {
  poiId: string | null;
  onClose: () => void;
}

export function PoiDetailModal({ poiId, onClose }: PoiDetailModalProps) {
  const [detail, setDetail] = useState<PoiDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!poiId) {
      setDetail(null);
      return;
    }
    let alive = true;
    setLoading(true);
    setError(null);
    api
      .poiDetail(poiId)
      .then((res) => {
        if (alive) setDetail(res);
      })
      .catch((err) => {
        if (alive) setError(err instanceof Error ? err.message : "Không tải được chi tiết POI");
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [poiId]);

  if (!poiId) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-karst-950/50 p-4 backdrop-blur-xs no-print"
      onClick={onClose}
    >
      <div
        className="max-h-[85vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-karst-200 bg-white p-5 shadow-2xl space-y-4"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-karst-100 pb-3">
          <div>
            <h3 className="text-base font-bold text-karst-950">{detail?.name_vi ?? poiId}</h3>
            {detail && (
              <p className="text-xs text-karst-600 mt-0.5 flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5 text-karst-500" />
                {detail.address || detail.ward_new || "Ninh Bình"}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-karst-500 hover:bg-karst-100 hover:text-karst-900"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {loading && (
          <div className="flex items-center justify-center py-10 text-xs text-karst-600 gap-2">
            <Loader2 className="h-4 w-4 animate-spin" /> Đang tải dữ liệu xác minh...
          </div>
        )}

        {error && <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-800">{error}</div>}

        {detail && !loading && (
          <div className="space-y-4 text-xs text-karst-800">
            {detail.description_vi && <p className="leading-relaxed text-karst-900">{detail.description_vi}</p>}

            <div className="flex flex-wrap gap-2">
              <span className="rounded-full bg-karst-100 px-2.5 py-1 font-medium text-karst-800">
                Vận động: {detail.physical_level}/5
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-sky-50 px-2.5 py-1 font-medium text-sky-900">
                <CloudRain className="h-3.5 w-3.5" />
                {detail.rain_ok ? "Phù hợp đi khi mưa" : "Ngoài trời (hạn chế khi mưa)"}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 font-medium text-emerald-900">
                <ShieldCheck className="h-3.5 w-3.5" />
                Độ tin cậy: {detail.meta.confidence}
                {detail.meta.last_verified ? ` (duyệt ${detail.meta.last_verified})` : ""}
              </span>
            </div>

            {/* Opening hours */}
            <div className="rounded-xl bg-limestone-50 p-3 space-y-1">
              <div className="font-semibold text-karst-950 flex items-center gap-1.5">
                <Clock className="h-3.5 w-3.5 text-karst-700" /> Giờ mở cửa
              </div>
              {detail.open_hours.seasons.map((s) => (
                <div key={s.name} className="text-karst-700">
                  • <strong>{s.name}:</strong>{" "}
                  {s.weekday.map(([a, b]) => `${a}–${b}`).join(", ")} (nhận khách cuối: {s.entry_close})
                </div>
              ))}
              {detail.open_hours.closed_weekdays.length > 0 && (
                <div className="text-rose-700">Đóng cửa: {detail.open_hours.closed_weekdays.join(", ")}</div>
              )}
            </div>

            {/* Options & pricing */}
            <div className="space-y-2">
              <div className="font-semibold text-karst-950 flex items-center gap-1.5">
                <Ticket className="h-3.5 w-3.5 text-karst-700" /> Các lựa chọn tham quan & giá vé
              </div>
              {detail.options.map((opt) => (
                <div key={opt.id} className="rounded-xl border border-karst-200 p-3 space-y-1">
                  <div className="font-semibold text-karst-950">
                    {opt.name_vi} <span className="font-normal text-karst-500">(~{opt.duration_min} phút)</span>
                  </div>
                  {opt.costs.map((c, idx) => (
                    <div key={idx} className="text-karst-700">
                      • {c.label_vi}:{" "}
                      {c.billing_unit === "per_person" ? (
                        <>
                          Người lớn <strong>{formatVnd(c.price_adult)}</strong>
                          {c.price_child !== null && c.price_child !== undefined && (
                            <> · Trẻ em {formatVnd(c.price_child)}</>
                          )}
                          {c.price_senior !== null && c.price_senior !== undefined && (
                            <> · Người cao tuổi {formatVnd(c.price_senior)}</>
                          )}
                        </>
                      ) : (
                        <strong>
                          {formatVnd(c.price_min)} – {formatVnd(c.price_max)} / {c.billing_unit}
                        </strong>
                      )}
                    </div>
                  ))}
                </div>
              ))}
            </div>

            {detail.phone && (
              <div className="flex items-center gap-1.5 text-karst-700">
                <Phone className="h-3.5 w-3.5" /> Hotline: <strong>{detail.phone}</strong>
              </div>
            )}

            {/* Verified sources */}
            <div className="border-t border-karst-100 pt-3 space-y-1.5">
              <div className="font-semibold text-karst-900">Nguồn dữ liệu kiểm chứng</div>
              <div className="flex flex-wrap gap-2">
                {Object.entries(detail.sources).map(([key, src]) =>
                  src.url ? (
                    <a
                      key={key}
                      href={src.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-karst-200 bg-karst-50 px-2.5 py-1 text-[11px] font-medium text-karst-800 hover:bg-karst-100"
                    >
                      {src.title || key} <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : null
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
