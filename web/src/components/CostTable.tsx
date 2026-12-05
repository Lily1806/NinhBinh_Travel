"use client";

import { CheckCircle2, Receipt, Wrench } from "lucide-react";
import { formatVnd } from "@/lib/api";
import type { Itinerary } from "@/lib/types";

interface CostTableProps {
  itinerary: Itinerary;
}

const LABELS: Record<string, string> = {
  ve_va_thuyen: "Vé tham quan, thuyền & xe điện",
  an_uong: "Ăn uống (trưa & tối)",
  luu_tru: "Lưu trú",
  di_chuyen: "Di chuyển (liên tỉnh & nội tỉnh)",
};

export function CostTable({ itinerary }: CostTableProps) {
  const { cost_breakdown, total_cost, budget, request, repair_log } = itinerary;
  const people = Math.max(1, request.num_people || 1);
  const perPerson = Math.round(total_cost / people);
  const pct = budget && budget > 0 ? Math.min(100, Math.round((total_cost / budget) * 100)) : 0;
  const remaining = budget !== null && budget !== undefined ? budget - total_cost : null;

  return (
    <div className="rounded-2xl border border-karst-200/80 bg-white p-4 shadow-sm space-y-3">
      <div className="flex items-center justify-between border-b border-karst-100 pb-2.5">
        <div className="flex items-center gap-2">
          <Receipt className="h-4 w-4 text-karst-700" />
          <h3 className="text-sm font-bold text-karst-950">Bảng dự trù chi phí</h3>
        </div>
        <span className="text-xs font-medium text-karst-600">
          ~{formatVnd(perPerson)} / người ({people} khách)
        </span>
      </div>

      <table className="w-full text-xs">
        <tbody className="divide-y divide-karst-100">
          {["ve_va_thuyen", "an_uong", "luu_tru", "di_chuyen"].map((k) => {
            const val = cost_breakdown[k] ?? 0;
            const share = total_cost > 0 ? Math.round((val / total_cost) * 100) : 0;
            return (
              <tr key={k}>
                <td className="py-2 text-karst-800 font-medium">{LABELS[k] ?? k}</td>
                <td className="py-2 text-right text-karst-500 w-12">{share}%</td>
                <td className="py-2 text-right font-semibold text-karst-950 w-28">{formatVnd(val)}</td>
              </tr>
            );
          })}
          <tr className="bg-karst-50/70">
            <td className="py-2.5 px-2 font-bold text-karst-950 rounded-l-lg">Tổng chi phí ước tính</td>
            <td className="py-2.5 text-right text-karst-600 font-medium">100%</td>
            <td className="py-2.5 px-2 text-right font-bold text-sm text-karst-900 rounded-r-lg">
              {formatVnd(total_cost)}
            </td>
          </tr>
        </tbody>
      </table>

      {budget !== null && budget !== undefined && (
        <div className="space-y-1.5 pt-1">
          <div className="flex items-center justify-between text-xs">
            <span className="text-karst-700">
              So với ngân sách <strong>{formatVnd(budget)}</strong> ({pct}%)
            </span>
            {remaining !== null && remaining >= 0 ? (
              <span className="inline-flex items-center gap-1 font-semibold text-emerald-700">
                <CheckCircle2 className="h-3.5 w-3.5" /> Còn dư {formatVnd(remaining)}
              </span>
            ) : (
              <span className="font-semibold text-rose-700">
                Vượt {formatVnd(Math.abs(remaining ?? 0))}
              </span>
            )}
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-karst-100">
            <div
              className={`h-full rounded-full transition-all ${
                pct > 95 ? "bg-amber-500" : "bg-karst-700"
              }`}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      )}

      {repair_log.length > 0 && (
        <div className="rounded-xl border border-sky-200 bg-sky-50/70 p-2.5 text-[11px] text-sky-950">
          <div className="flex items-center gap-1.5 font-semibold mb-1">
            <Wrench className="h-3.5 w-3.5 text-sky-700" />
            Tự động tối ưu theo ngân sách:
          </div>
          <ul className="list-disc pl-4 space-y-0.5">
            {repair_log.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
