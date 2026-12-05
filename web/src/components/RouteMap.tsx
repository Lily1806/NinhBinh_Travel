"use client";

import { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { Layers, MapPin } from "lucide-react";
import { DAY_COLORS } from "@/lib/api";
import type { PlanResponse, PoiSummary } from "@/lib/types";

interface RouteMapProps {
  pois: PoiSummary[];
  mustVisit: string[];
  plan: PlanResponse | null;
  activeDay: number | null; // null = tất cả ngày
  selectedRefId: string | null;
  onToggleMustVisit: (poiId: string) => void;
  onSelectRef: (refId: string) => void;
}

const NB_CENTER: [number, number] = [105.93, 20.245];

const CARTO_VOYAGER_STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    carto: {
      type: "raster",
      tiles: [
        "https://a.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}@2x.png",
        "https://b.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}@2x.png",
        "https://c.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}@2x.png",
      ],
      tileSize: 256,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; CARTO',
    },
  },
  layers: [
    {
      id: "carto-voyager",
      type: "raster",
      source: "carto",
      minzoom: 0,
      maxzoom: 19,
    },
  ],
};

export function RouteMap({
  pois,
  mustVisit,
  plan,
  activeDay,
  selectedRefId,
  onToggleMustVisit,
  onSelectRef,
}: RouteMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const [mapReady, setMapReady] = useState(false);

  // Init MapLibre once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: CARTO_VOYAGER_STYLE,
      center: NB_CENTER,
      zoom: 11.1,
      attributionControl: { compact: true },
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    map.on("load", () => {
      setMapReady(true);
    });
    mapRef.current = map;
    return () => {
      markersRef.current.forEach((m) => m.remove());
      markersRef.current = [];
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Sync markers & route polylines
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    // Clear old markers
    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    // Clear old route layers/sources
    const style = map.getStyle();
    if (style?.layers) {
      style.layers.forEach((layer) => {
        if (layer.id.startsWith("route-day-")) {
          map.removeLayer(layer.id);
        }
      });
    }
    if (style?.sources) {
      Object.keys(style.sources).forEach((sid) => {
        if (sid.startsWith("route-day-")) {
          map.removeSource(sid);
        }
      });
    }

    const bounds = new maplibregl.LngLatBounds();
    let hasBounds = false;

    // Mode A: Chưa có lịch trình khả thi -> hiển thị toàn bộ 49 POI để khám phá & chọn điểm
    if (!plan || plan.itinerary.status !== "ok") {
      pois.forEach((p) => {
        const isSelected = mustVisit.includes(p.id);
        const el = document.createElement("button");
        el.type = "button";
        el.className = "flex items-center justify-center rounded-full border-2 border-white shadow-md transition-transform hover:scale-125";
        el.style.width = isSelected ? "18px" : "13px";
        el.style.height = isSelected ? "18px" : "13px";
        el.style.backgroundColor = isSelected ? "#0f766e" : p.popularity >= 4 ? "#b45309" : "#64748b";
        el.title = `${p.name_vi} — Bấm để ${isSelected ? "bỏ chọn" : "chọn điểm muốn đi"}`;
        el.addEventListener("click", (e) => {
          e.stopPropagation();
          onToggleMustVisit(p.id);
        });

        const popup = new maplibregl.Popup({ offset: 14, closeButton: false }).setHTML(
          `<div class="text-xs">
            <div class="font-semibold text-karst-950">${p.name_vi}</div>
            <div class="text-[11px] text-karst-600 mt-0.5">${
              p.default_cost_adult_vnd > 0
                ? `${p.default_cost_adult_vnd.toLocaleString("vi-VN")} đ`
                : "Miễn phí"
            } · ~${p.default_duration_min}p</div>
            <div class="text-[10px] text-karst-500 mt-1">Bấm vào chấm để ${
              isSelected ? "bỏ khỏi" : "thêm vào"
            } danh sách muốn đi</div>
          </div>`
        );

        const mk = new maplibregl.Marker({ element: el })
          .setLngLat([p.lon, p.lat])
          .setPopup(popup)
          .addTo(map);
        markersRef.current.push(mk);
        if (isSelected) {
          bounds.extend([p.lon, p.lat]);
          hasBounds = true;
        }
      });

      if (hasBounds && mustVisit.length >= 2) {
        map.fitBounds(bounds, { padding: 70, maxZoom: 12.6, duration: 500 });
      }
      return;
    }

    // Mode B: Hiển thị lịch trình + tuyến đường OSM theo màu ngày
    const daysToShow = plan.itinerary.days.filter((d) => activeDay === null || d.day_index === activeDay);

    daysToShow.forEach((day) => {
      const color = DAY_COLORS[(day.day_index - 1) % DAY_COLORS.length];
      const features: GeoJSON.Feature<GeoJSON.LineString>[] = [];

      day.items.forEach((item) => {
        if (item.type === "travel" && item.from_id && item.to_id) {
          const key = `${item.from_id}->${item.to_id}`;
          const geom = plan.route_geometries[key];
          if (geom && geom.length >= 2) {
            // travel_matrix lưu [lat, lon] hoặc [lon, lat] — kiểm tra kinh độ VN (~105)
            const coords = geom.map((pt) => (pt[0] > 90 ? [pt[0], pt[1]] : [pt[1], pt[0]]));
            coords.forEach((c) => {
              bounds.extend(c as [number, number]);
              hasBounds = true;
            });
            features.push({
              type: "Feature",
              properties: { day: day.day_index, name: item.name },
              geometry: { type: "LineString", coordinates: coords },
            });
          } else {
            const mFrom = plan.markers[item.from_id];
            const mTo = plan.markers[item.to_id];
            if (mFrom && mTo) {
              features.push({
                type: "Feature",
                properties: { day: day.day_index, name: item.name },
                geometry: {
                  type: "LineString",
                  coordinates: [
                    [mFrom.lon, mFrom.lat],
                    [mTo.lon, mTo.lat],
                  ],
                },
              });
            }
          }
        }
      });

      if (features.length > 0) {
        const sid = `route-day-${day.day_index}`;
        map.addSource(sid, {
          type: "geojson",
          data: { type: "FeatureCollection", features },
        });
        map.addLayer({
          id: sid,
          type: "line",
          source: sid,
          layout: { "line-join": "round", "line-cap": "round" },
          paint: {
            "line-color": color,
            "line-width": 4,
            "line-opacity": 0.85,
          },
        });
      }

      // Numbered markers for POIs & meals
      let stopNum = 0;
      day.items.forEach((item) => {
        if ((item.type !== "poi" && item.type !== "meal") || !item.ref_id) return;
        const mInfo = plan.markers[item.ref_id];
        if (!mInfo) return;
        if (item.type === "poi") stopNum += 1;

        const isActive = selectedRefId === item.ref_id;
        const el = document.createElement("button");
        el.type = "button";
        el.className =
          "flex items-center justify-center rounded-full border-2 border-white text-[11px] font-bold text-white shadow-md transition-transform";
        el.style.width = isActive ? "30px" : item.type === "poi" ? "24px" : "20px";
        el.style.height = isActive ? "30px" : item.type === "poi" ? "24px" : "20px";
        el.style.backgroundColor = item.type === "meal" ? "#d97706" : color;
        if (isActive) el.style.boxShadow = "0 0 0 4px rgba(15, 118, 110, 0.35)";
        el.textContent = item.type === "poi" ? String(stopNum) : "🍽";
        el.addEventListener("click", (e) => {
          e.stopPropagation();
          if (item.ref_id) onSelectRef(item.ref_id);
        });

        const popup = new maplibregl.Popup({ offset: 16, closeButton: false }).setHTML(
          `<div class="text-xs max-w-[210px]">
            <div class="text-[10px] font-semibold uppercase tracking-wide" style="color:${color}">
              Ngày ${day.day_index} · ${item.start}–${item.end}
            </div>
            <div class="font-semibold text-karst-950 mt-0.5">${item.name}</div>
            <div class="text-[11px] text-karst-600 mt-0.5">${
              item.cost_vnd > 0 ? `${item.cost_vnd.toLocaleString("vi-VN")} đ` : "Miễn phí"
            }</div>
          </div>`
        );

        const mk = new maplibregl.Marker({ element: el })
          .setLngLat([mInfo.lon, mInfo.lat])
          .setPopup(popup)
          .addTo(map);
        markersRef.current.push(mk);
        bounds.extend([mInfo.lon, mInfo.lat]);
        hasBounds = true;
      });

      // Lodging marker
      if (day.lodging_id && plan.markers[day.lodging_id]) {
        const lod = plan.markers[day.lodging_id];
        const el = document.createElement("button");
        el.type = "button";
        el.className =
          "flex items-center justify-center rounded-lg border-2 border-white bg-indigo-700 text-[11px] font-bold text-white shadow-md";
        el.style.width = "24px";
        el.style.height = "24px";
        el.textContent = "🛏";
        const popup = new maplibregl.Popup({ offset: 14, closeButton: false }).setHTML(
          `<div class="text-xs">
            <div class="text-[10px] font-semibold text-indigo-700">Lưu trú đêm ${day.day_index}</div>
            <div class="font-semibold text-karst-950">${lod.name}</div>
          </div>`
        );
        const mk = new maplibregl.Marker({ element: el })
          .setLngLat([lod.lon, lod.lat])
          .setPopup(popup)
          .addTo(map);
        markersRef.current.push(mk);
        bounds.extend([lod.lon, lod.lat]);
        hasBounds = true;
      }
    });

    if (hasBounds) {
      map.fitBounds(bounds, { padding: 55, maxZoom: 13.5, duration: 550 });
    }
  }, [mapReady, pois, mustVisit, plan, activeDay, selectedRefId, onToggleMustVisit, onSelectRef]);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-karst-200/80 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-karst-100 px-3.5 py-2.5 bg-white">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-karst-700" />
          <span className="text-xs font-semibold text-karst-950">
            {plan && plan.itinerary.status === "ok"
              ? "Bản đồ tuyến đường thực tế (OSM)"
              : "Bản đồ 49 điểm du lịch Ninh Bình (bấm điểm để chọn)"}
          </span>
        </div>
        <div className="flex items-center gap-2 text-[11px] text-karst-600">
          {plan && plan.itinerary.status === "ok" ? (
            <>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-full bg-teal-700" /> Tham quan
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-full bg-amber-600" /> Ăn uống
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded bg-indigo-700" /> Lưu trú
              </span>
            </>
          ) : (
            <span className="inline-flex items-center gap-1">
              <MapPin className="h-3 w-3 text-teal-700" /> Đã chọn: {mustVisit.length}
            </span>
          )}
        </div>
      </div>

      <div ref={containerRef} className="h-[340px] sm:h-[400px] w-full" />
    </div>
  );
}
