"use client";

import { useState } from "react";
import {
  AlertTriangle,
  Check,
  CloudRain,
  Info,
  PiggyBank,
  Printer,
  Share2,
  ShieldAlert,
  Shuffle,
} from "lucide-react";
import type { Itinerary, PoiSummary } from "@/lib/types";

interface WarningAndAltPanelProps {
  itinerary: Itinerary;
  pois: PoiSummary[];
  busy: boolean;
  onRainMode: () => void;
  onReduceBudget: () => void;
  onApplySwap: (fromPoiId: string, toPoiId: string) => void;
  onShareLink: () => Promise<boolean>;
}

export function WarningAndAltPanel({
  itinerary,
  pois,
  busy,
  onRainMode,
  onReduceBudget,
  onApplySwap,
  onShareLink,
}: WarningAndAltPanelProps) {
  const [copied, setCopied] = useState(false);

  const poiName = (id: string) => pois.find((p) => p.id === id)?.name_vi ?? id;
  const rainAlts = itinerary.alternatives.filter((a) => a.kind === "rain");
  const swapAlts = itinerary.alternatives.filter((a) => a.kind === "swap");

  async function handleCopy() {
    const ok = await onShareLink();
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }

  return (
    <div className="space-y-3">
      {/* Quick Action Toolbar */}
      <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-karst-200/80 bg-white p-3 shadow-sm no-print">
        <button
          type="button"
          disabled={busy}
          onClick={onRainMode}
          className="inline-flex items-center gap-1.5 rounded-xl bg-sky-50 border border-sky-200 px-3 py-1.5 text-xs font-semibold text-sky-900 transition hover:bg-sky-100 disabled:opacity-50"
        >
          <CloudRain className="h-3.5 w-3.5 text-sky-700" />
          Phương án trời mưa
        </button>

        {itinerary.budget && itinerary.budget >= 1_200_000 && (
          <button
            type="button"
            disabled={busy}
            onClick={onReduceBudget}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-50 border border-emerald-200 px-3 py-1.5 text-xs font-semibold text-emerald-900 transition hover:bg-emerald-100 disabled:opacity-50"
          >
            <PiggyBank className="h-3.5 w-3.5 text-emerald-700" />
            Giảm ngân sách 500k
          </button>
        )}

        <div className="flex items-center gap-2 ml-auto">
          <button
            type="button"
            onClick={() => void handleCopy()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-karst-200 bg-white px-3 py-1.5 text-xs font-semibold text-karst-800 hover:bg-karst-50"
          >
            {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Share2 className="h-3.5 w-3.5" />}
            {copied ? "Đã chép link!" : "Chia sẻ link"}
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-karst-200 bg-white px-3 py-1.5 text-xs font-semibold text-karst-800 hover:bg-karst-50"
          >
            <Printer className="h-3.5 w-3.5" />
            In / PDF
          </button>
        </div>
      </div>

      {/* Warnings Banner */}
      {itinerary.warnings.length > 0 && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50/80 p-3.5 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-bold text-amber-950">
            <AlertTriangle className="h-4 w-4 text-amber-600" />
            Cảnh báo & lưu ý quan trọng ({itinerary.warnings.length})
          </div>
          <ul className="space-y-1.5">
            {itinerary.warnings.map((w, i) => (
              <li key={i} className="flex items-start gap-2 text-xs text-amber-950">
                {w.severity === "critical" ? (
                  <ShieldAlert className="h-3.5 w-3.5 text-rose-600 shrink-0 mt-0.5" />
                ) : w.severity === "warning" ? (
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-600 shrink-0 mt-0.5" />
                ) : (
                  <Info className="h-3.5 w-3.5 text-sky-600 shrink-0 mt-0.5" />
                )}
                <span>{w.message}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Rain & Swap Alternatives */}
      {(rainAlts.length > 0 || swapAlts.length > 0) && (
        <div className="rounded-2xl border border-karst-200/80 bg-white p-4 shadow-sm space-y-3">
          <div className="flex items-center gap-2 text-xs font-bold text-karst-950">
            <Shuffle className="h-4 w-4 text-karst-700" />
            Phương án dự phòng khi trời mưa hoặc muốn đổi điểm
          </div>

          {rainAlts.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-[11px] font-semibold text-sky-800 flex items-center gap-1">
                <CloudRain className="h-3.5 w-3.5" /> Nếu gặp trời mưa lớn:
              </div>
              {rainAlts.slice(0, 3).map((alt, i) => (
                <div
                  key={`rain-${i}`}
                  className="flex flex-wrap items-center gap-1.5 rounded-xl bg-sky-50/70 px-3 py-2 text-xs"
                >
                  <span className="text-sky-950 font-medium">
                    Thay cho <strong>{alt.for_ref_id ? poiName(alt.for_ref_id) : "điểm ngoài trời"}</strong>:
                  </span>
                  {alt.candidates.map((cid) => (
                    <button
                      key={cid}
                      type="button"
                      disabled={busy || !alt.for_ref_id}
                      onClick={() => alt.for_ref_id && onApplySwap(alt.for_ref_id, cid)}
                      className="rounded-full border border-sky-300 bg-white px-2.5 py-0.5 text-[11px] font-semibold text-sky-900 hover:bg-sky-100 disabled:opacity-50"
                    >
                      → {poiName(cid)}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          )}

          {swapAlts.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-[11px] font-semibold text-karst-700">Đổi nhanh sang điểm gần cùng khu vực:</div>
              {swapAlts.slice(0, 3).map((alt, i) => (
                <div
                  key={`swap-${i}`}
                  className="flex flex-wrap items-center gap-1.5 rounded-xl bg-limestone-50 px-3 py-2 text-xs"
                >
                  <span className="text-karst-800 font-medium">
                    Đổi <strong>{alt.for_ref_id ? poiName(alt.for_ref_id) : "điểm"}</strong> sang:
                  </span>
                  {alt.candidates.map((cid) => (
                    <button
                      key={cid}
                      type="button"
                      disabled={busy || !alt.for_ref_id}
                      onClick={() => alt.for_ref_id && onApplySwap(alt.for_ref_id, cid)}
                      className="rounded-full border border-karst-300 bg-white px-2.5 py-0.5 text-[11px] font-semibold text-karst-800 hover:bg-karst-100 disabled:opacity-50"
                    >
                      → {poiName(cid)}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
