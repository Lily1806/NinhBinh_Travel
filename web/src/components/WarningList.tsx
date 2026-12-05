"use client";

import { AlertCircle, AlertTriangle, Info, Lightbulb } from "lucide-react";
import type { Itinerary } from "@/lib/types";

interface WarningListProps {
  itinerary: Itinerary;
}

export function WarningList({ itinerary }: WarningListProps) {
  const hasInfeasible = itinerary.status === "infeasible";
  const hasWarnings = itinerary.warnings.length > 0;

  if (!hasInfeasible && !hasWarnings) return null;

  return (
    <div className="space-y-3">
      {hasInfeasible && (
        <div className="rounded-2xl border border-rose-300 bg-rose-50 p-4 space-y-3">
          <div className="flex items-start gap-2.5">
            <AlertCircle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
            <div>
              <h3 className="text-sm font-bold text-rose-900">
                Chưa thể lập lịch trình khả thi với các ràng buộc hiện tại
              </h3>
              <ul className="mt-1.5 list-disc pl-4 text-xs text-rose-800 space-y-1">
                {itinerary.infeasible_reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
          </div>

          {itinerary.suggestions.length > 0 && (
            <div className="rounded-xl bg-white/90 border border-rose-200 p-3 space-y-1">
              <p className="text-xs font-semibold text-karst-900 flex items-center gap-1.5">
                <Lightbulb className="w-4 h-4 text-amber-500" />
                Đề xuất điều chỉnh cụ thể
              </p>
              <ul className="list-disc pl-4 text-xs text-stone-700 space-y-1">
                {itinerary.suggestions.map((s, i) => (
                  <li key={i}>{s}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {hasWarnings && (
        <div className="bg-white rounded-2xl border border-limestone-200 shadow-sm p-4 space-y-2">
          <h3 className="text-xs font-bold uppercase tracking-wide text-stone-500 flex items-center gap-1.5">
            <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
            Lưu ý & Cảnh báo ({itinerary.warnings.length})
          </h3>
          <div className="space-y-1.5">
            {itinerary.warnings.map((w, idx) => {
              const styles =
                w.severity === "critical"
                  ? "bg-rose-50 border-rose-200 text-rose-900"
                  : w.severity === "warning"
                  ? "bg-amber-50 border-amber-200 text-amber-900"
                  : "bg-limestone-50 border-limestone-200 text-stone-700";
              return (
                <div
                  key={`${w.code}-${idx}`}
                  className={`flex items-start gap-2 rounded-xl border px-3 py-2 text-xs ${styles}`}
                >
                  {w.severity === "info" ? (
                    <Info className="w-3.5 h-3.5 shrink-0 mt-0.5 opacity-75" />
                  ) : (
                    <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5 opacity-80" />
                  )}
                  <span>{w.message}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
