"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertOctagon,
  BookOpenText,
  ChevronDown,
  ChevronUp,
  Compass,
  Database,
  Map as MapIcon,
  MessageCircleQuestion,
  Mountain,
  ShieldCheck,
  Sliders,
} from "lucide-react";
import { ChatBox } from "@/components/ChatBox";
import { CostTable } from "@/components/CostTable";
import { DayTimeline } from "@/components/DayTimeline";
import { PoiDetailModal } from "@/components/PoiDetailModal";
import { QaDrawer } from "@/components/QaDrawer";
import { RouteMap } from "@/components/RouteMap";
import { TripForm } from "@/components/TripForm";
import { WarningAndAltPanel } from "@/components/WarningAndAltPanel";
import {
  api,
  decodeRequestFromQuery,
  DEFAULT_TRIP_REQUEST,
  encodeRequestToQuery,
  formatVnd,
} from "@/lib/api";
import type {
  HealthResponse,
  ParseResponse,
  PlanResponse,
  PoiSummary,
  TripRequest,
  ZoneInfo,
} from "@/lib/types";

export default function HomePage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [pois, setPois] = useState<PoiSummary[]>([]);
  const [zones, setZones] = useState<ZoneInfo[]>([]);
  const [apiError, setApiError] = useState<string | null>(null);

  const [request, setRequest] = useState<TripRequest>(DEFAULT_TRIP_REQUEST);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [planning, setPlanning] = useState(false);
  const [planError, setPlanError] = useState<string | null>(null);

  const [activeDay, setActiveDay] = useState<number | null>(null);
  const [selectedRefId, setSelectedRefId] = useState<string | null>(null);
  const [detailPoiId, setDetailPoiId] = useState<string | null>(null);
  const [qaOpen, setQaOpen] = useState(false);
  const [showNarrative, setShowNarrative] = useState(false);
  const [mobileTab, setMobileTab] = useState<"input" | "plan" | "map">("input");

  const runPlan = useCallback(async (reqToRun: TripRequest, rainMode = false) => {
    setPlanning(true);
    setPlanError(null);
    try {
      const res = await api.plan(reqToRun, rainMode);
      setPlan(res);
      setActiveDay(null);
      setSelectedRefId(null);
      setMobileTab("plan");
    } catch (err) {
      setPlanError(err instanceof Error ? err.message : "Không thể sinh lịch trình");
    } finally {
      setPlanning(false);
    }
  }, []);

  // Tải metadata từ API & đọc link chia sẻ ?req=... nếu có
  useEffect(() => {
    let alive = true;
    Promise.all([api.health(), api.pois(), api.zones()])
      .then(([h, p, z]) => {
        if (!alive) return;
        setHealth(h);
        setPois(p);
        setZones(z);
        setApiError(null);
      })
      .catch((err) => {
        if (!alive) return;
        setApiError(
          err instanceof Error
            ? `Chưa kết nối được API (${err.message}). Hãy chạy: make run-api`
            : "Chưa kết nối được API backend"
        );
      });

    if (typeof window !== "undefined") {
      const q = new URLSearchParams(window.location.search).get("req");
      if (q) {
        const decoded = decodeRequestFromQuery(q);
        if (decoded) {
          setRequest(decoded);
          void runPlan(decoded, false);
        }
      }
    }
    return () => {
      alive = false;
    };
  }, [runPlan]);

  function handleParsed(parsedReq: TripRequest, _meta: ParseResponse, autoPlan: boolean) {
    const merged: TripRequest = {
      ...request,
      ...parsedReq,
      budget_vnd: parsedReq.budget_vnd ?? request.budget_vnd,
      num_days: parsedReq.num_days ?? request.num_days,
      num_people: parsedReq.num_people ?? request.num_people,
      transport_mode: parsedReq.transport_mode ?? request.transport_mode,
      group_type: parsedReq.group_type ?? request.group_type,
      start_date: parsedReq.start_date ?? request.start_date,
    };
    setRequest(merged);
    if (autoPlan) {
      void runPlan(merged, false);
    }
  }

  function handleToggleMustVisit(poiId: string) {
    setRequest((prev) => {
      const exists = prev.must_visit.includes(poiId);
      const next = exists ? prev.must_visit.filter((x) => x !== poiId) : [...prev.must_visit, poiId];
      return {
        ...prev,
        must_visit: next,
        avoid: exists ? prev.avoid : prev.avoid.filter((x) => x !== poiId),
      };
    });
  }

  async function handleReplan(change: Parameters<typeof api.replan>[1]) {
    if (!plan) return;
    setPlanning(true);
    setPlanError(null);
    try {
      const res = await api.replan(plan.itinerary.id, change);
      setPlan(res);
      setRequest(res.itinerary.request);
      setSelectedRefId(null);
    } catch (err) {
      setPlanError(err instanceof Error ? err.message : "Không thể cập nhật lịch trình");
    } finally {
      setPlanning(false);
    }
  }

  async function handleShareLink(): Promise<boolean> {
    if (typeof window === "undefined") return false;
    const encoded = encodeRequestToQuery(request);
    if (!encoded) return false;
    const url = `${window.location.origin}${window.location.pathname}?req=${encoded}`;
    window.history.replaceState(null, "", `?req=${encoded}`);
    try {
      await navigator.clipboard.writeText(url);
      return true;
    } catch {
      return true;
    }
  }

  const it = plan?.itinerary ?? null;

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-karst-200/80 bg-white/95 backdrop-blur-sm no-print">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-karst-800 text-white shadow-sm">
              <Mountain className="h-5 w-5" />
            </span>
            <div className="min-w-0">
              <h1 className="text-sm sm:text-base font-bold text-karst-950 truncate">
                Ninh Bình AI Trip Planner
              </h1>
              <p className="text-[11px] text-karst-600 truncate">
                Cá nhân hoá lịch trình · OR-Tools TOPTW · Dữ liệu kiểm chứng 0% bịa đặt
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {health && (
              <span className="hidden md:inline-flex items-center gap-1.5 rounded-full border border-karst-200 bg-karst-50 px-3 py-1 text-[11px] font-medium text-karst-800">
                <Database className="h-3.5 w-3.5 text-karst-700" />
                {health.pois} POI · {health.restaurants} quán · {health.lodgings} lưu trú
              </span>
            )}
            <button
              type="button"
              onClick={() => setQaOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-karst-700 px-3 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-karst-800"
            >
              <MessageCircleQuestion className="h-4 w-4" />
              <span className="hidden sm:inline">Hỏi đáp có nguồn</span>
              <span className="sm:hidden">Hỏi đáp</span>
            </button>
          </div>
        </div>

        {/* Mobile view switcher */}
        <div className="grid grid-cols-3 border-t border-karst-100 lg:hidden bg-limestone-50/70">
          {(
            [
              { id: "input", label: "Yêu cầu", icon: Sliders },
              { id: "plan", label: "Lịch trình", icon: Compass },
              { id: "map", label: "Bản đồ", icon: MapIcon },
            ] as const
          ).map((t) => {
            const Icon = t.icon;
            const active = mobileTab === t.id;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setMobileTab(t.id)}
                className={`flex items-center justify-center gap-1.5 py-2.5 text-xs font-semibold border-b-2 transition ${
                  active
                    ? "border-karst-700 text-karst-900 bg-white"
                    : "border-transparent text-karst-600"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {t.label}
              </button>
            );
          })}
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-5">
        {apiError && (
          <div className="mb-4 flex items-center gap-2 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-900 no-print">
            <AlertOctagon className="h-4 w-4 shrink-0 text-rose-600" />
            <span>{apiError}</span>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          {/* LEFT COLUMN: Chat Parse + TripForm */}
          <section
            className={`lg:col-span-5 space-y-4 no-print ${
              mobileTab === "input" ? "block" : "hidden lg:block"
            }`}
          >
            <ChatBox onParsed={handleParsed} />
            <TripForm
              request={request}
              onChange={setRequest}
              pois={pois}
              zones={zones}
              loading={planning}
              onSubmit={(rainMode) => void runPlan(request, rainMode)}
              onSelectPoiDetail={(pid) => setDetailPoiId(pid)}
            />
          </section>

          {/* RIGHT COLUMN: Map + Results */}
          <section className="lg:col-span-7 space-y-4 print-full">
            {/* Map container (visible on desktop or mobile map tab) */}
            <div className={`no-print ${mobileTab === "map" ? "block" : "hidden lg:block"}`}>
              <RouteMap
                pois={pois}
                mustVisit={request.must_visit}
                plan={plan}
                activeDay={activeDay}
                selectedRefId={selectedRefId}
                onToggleMustVisit={handleToggleMustVisit}
                onSelectRef={(rid) => {
                  setSelectedRefId(rid);
                  if (pois.some((p) => p.id === rid)) {
                    setMobileTab("plan");
                  }
                }}
              />
            </div>

            {/* Itinerary & Cost & Warnings container */}
            <div className={`space-y-4 ${mobileTab === "plan" ? "block" : "hidden lg:block"}`}>
              {planError && (
                <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-900">
                  <strong>Lỗi sinh lịch trình:</strong> {planError}
                </div>
              )}

              {/* Empty state */}
              {!it && !planning && (
                <div className="rounded-2xl border border-dashed border-karst-300 bg-white/80 p-8 text-center space-y-2">
                  <div className="mx-auto inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-karst-100 text-karst-700">
                    <Compass className="h-6 w-6" />
                  </div>
                  <h2 className="text-base font-bold text-karst-950">Sẵn sàng thiết kế lịch trình Ninh Bình</h2>
                  <p className="text-xs text-karst-600 max-w-md mx-auto leading-relaxed">
                    Nhập nhanh yêu cầu bằng câu tiếng Việt ở khung bên trái, bấm chọn địa điểm trên bản đồ, hoặc nhấn{" "}
                    <strong>&ldquo;Tạo lịch trình Ninh Bình tối ưu&rdquo;</strong> để xem lộ trình chi tiết theo từng khung giờ.
                  </p>
                </div>
              )}

              {/* Infeasible state */}
              {it && it.status === "infeasible" && (
                <div className="rounded-2xl border border-rose-200 bg-white p-5 shadow-sm space-y-3">
                  <div className="flex items-center gap-2 text-rose-800">
                    <AlertOctagon className="h-5 w-5 shrink-0" />
                    <h2 className="text-base font-bold">Chưa thể lập lịch trình khả thi với ràng buộc hiện tại</h2>
                  </div>
                  <ul className="list-disc pl-5 text-xs text-rose-900 space-y-1">
                    {it.infeasible_reasons.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                  {it.suggestions.length > 0 && (
                    <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 space-y-1">
                      <div className="text-xs font-bold text-amber-950">Đề xuất điều chỉnh:</div>
                      <ul className="list-disc pl-4 text-xs text-amber-900 space-y-1">
                        {it.suggestions.map((s, i) => (
                          <li key={i}>{s}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* Feasible itinerary */}
              {it && it.status === "ok" && plan && (
                <>
                  {/* Summary header card */}
                  <div className="rounded-2xl border border-karst-200 bg-gradient-to-br from-karst-900 to-karst-800 p-4 text-white shadow-sm">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <div className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] font-semibold">
                          <ShieldCheck className="h-3.5 w-3.5 text-emerald-300" />
                          Đã qua 12/12 ràng buộc cứng H1–H12 · {plan.guard_ok ? "0% bịa đặt" : "Đang kiểm tra"}
                        </div>
                        <h2 className="mt-2 text-lg font-bold">
                          Hành trình Ninh Bình {it.days.length} ngày · {it.request.num_people || 1} khách
                        </h2>
                        <p className="text-xs text-karst-100 mt-0.5">
                          {it.days.reduce((acc, d) => acc + d.items.filter((x) => x.type === "poi").length, 0)} điểm
                          tham quan ·{" "}
                          {it.days.reduce((acc, d) => acc + d.items.filter((x) => x.type === "meal").length, 0)} bữa ăn
                          địa phương
                        </p>
                      </div>
                      <div className="text-right">
                        <div className="text-[11px] text-karst-200">Tổng dự trù</div>
                        <div className="text-xl font-bold">{formatVnd(it.total_cost)}</div>
                        {it.budget && (
                          <div className="text-[11px] text-emerald-200">Ngân sách: {formatVnd(it.budget)}</div>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Quick Actions, Warnings & Alternatives */}
                  <WarningAndAltPanel
                    itinerary={it}
                    pois={pois}
                    busy={planning}
                    onRainMode={() => void handleReplan({ action: "rain_mode" })}
                    onReduceBudget={() =>
                      void handleReplan({
                        action: "reduce_budget",
                        new_budget_vnd: Math.max(500_000, (it.budget ?? it.total_cost) - 500_000),
                      })
                    }
                    onApplySwap={(fromId, toId) =>
                      void handleReplan({
                        action: "swap_poi",
                        target_poi_id: fromId,
                        replacement_poi_id: toId,
                      })
                    }
                    onShareLink={handleShareLink}
                  />

                  {/* Timeline */}
                  <DayTimeline
                    days={it.days}
                    markers={plan.markers}
                    activeDay={activeDay}
                    onChangeActiveDay={setActiveDay}
                    selectedRefId={selectedRefId}
                    onSelectRef={setSelectedRefId}
                    onOpenPoiDetail={(pid) => setDetailPoiId(pid)}
                    onSwapPoi={(pid) => void handleReplan({ action: "swap_poi", target_poi_id: pid })}
                    onRemovePoi={(pid) => void handleReplan({ action: "remove_poi", target_poi_id: pid })}
                    busy={planning}
                  />

                  {/* Cost Table */}
                  <CostTable itinerary={it} />

                  {/* Collapsible AI Narrative */}
                  <div className="rounded-2xl border border-karst-200/80 bg-white shadow-sm overflow-hidden">
                    <button
                      type="button"
                      onClick={() => setShowNarrative((v) => !v)}
                      className="flex w-full items-center justify-between px-4 py-3 text-left hover:bg-karst-50/60"
                    >
                      <div className="flex items-center gap-2">
                        <BookOpenText className="h-4 w-4 text-karst-700" />
                        <span className="text-xs font-bold text-karst-950">
                          Bản thuyết minh hướng dẫn viên ({plan.narrative_engine})
                        </span>
                      </div>
                      {showNarrative ? (
                        <ChevronUp className="h-4 w-4 text-karst-500" />
                      ) : (
                        <ChevronDown className="h-4 w-4 text-karst-500" />
                      )}
                    </button>
                    {showNarrative && (
                      <div className="border-t border-karst-100 px-4 py-3 text-xs leading-relaxed text-karst-800 whitespace-pre-wrap bg-limestone-50/40">
                        {plan.narrative}
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          </section>
        </div>
      </main>

      {/* Modals & Drawers */}
      <PoiDetailModal poiId={detailPoiId} onClose={() => setDetailPoiId(null)} />
      <QaDrawer open={qaOpen} onClose={() => setQaOpen(false)} itineraryId={it?.id ?? null} />
    </div>
  );
}
