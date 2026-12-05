"use client";

import { useState } from "react";
import { AlertCircle, HelpCircle, Loader2, Sparkles, Wand2 } from "lucide-react";
import { api, SAMPLE_PROMPTS } from "@/lib/api";
import type { ParseResponse, TripRequest } from "@/lib/types";

interface ChatBoxProps {
  onParsed: (req: TripRequest, meta: ParseResponse, autoPlan: boolean) => void;
}

export function ChatBox({ onParsed }: ChatBoxProps) {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastParse, setLastParse] = useState<ParseResponse | null>(null);

  async function handleParse(inputText: string, autoPlan = false) {
    const trimmed = inputText.trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.parse(trimmed);
      setLastParse(res);
      onParsed(res.trip_request, res, autoPlan && res.missing_fields.length === 0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể phân tích yêu cầu");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="rounded-2xl border border-karst-200/80 bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between gap-2 mb-2.5">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-karst-700 text-white">
            <Sparkles className="h-4 w-4" />
          </span>
          <div>
            <h2 className="text-sm font-semibold text-karst-950">Mô tả chuyến đi bằng tiếng Việt tự nhiên</h2>
            <p className="text-xs text-karst-600">
              AI tự trích xuất ngân sách, số ngày, nhóm khách, điểm muốn đi vào form bên dưới
            </p>
          </div>
        </div>
      </div>

      <div className="relative">
        <textarea
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
              e.preventDefault();
              void handleParse(text, true);
            }
          }}
          placeholder='Ví dụ: "2 người đi Ninh Bình 2N1Đ ngân sách 3 củ bằng xe máy, thích chụp ảnh, muốn đi Tràng An và Hang Múa"'
          className="w-full rounded-xl border border-karst-200 bg-limestone-50/60 px-3.5 py-2.5 text-sm text-karst-950 placeholder:text-karst-400 focus:border-karst-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-karst-500/20"
        />
      </div>

      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap gap-1.5">
          {SAMPLE_PROMPTS.map((sp) => (
            <button
              key={sp.label}
              type="button"
              onClick={() => {
                setText(sp.text);
                void handleParse(sp.text, true);
              }}
              className="rounded-full border border-karst-200 bg-karst-50/70 px-2.5 py-1 text-[11px] font-medium text-karst-800 transition hover:border-karst-400 hover:bg-karst-100"
            >
              {sp.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2 ml-auto">
          <button
            type="button"
            disabled={loading || !text.trim()}
            onClick={() => void handleParse(text, false)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-karst-300 bg-white px-3 py-1.5 text-xs font-semibold text-karst-800 transition hover:bg-karst-50 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Wand2 className="h-3.5 w-3.5" />}
            Điền vào form
          </button>
          <button
            type="button"
            disabled={loading || !text.trim()}
            onClick={() => void handleParse(text, true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-karst-700 px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-karst-800 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
            Phân tích & Lập lịch
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-3 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {lastParse && lastParse.followup_questions.length > 0 && (
        <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50/80 px-3 py-2.5 text-xs text-amber-950">
          <div className="flex items-center gap-1.5 font-semibold mb-1">
            <HelpCircle className="h-3.5 w-3.5 text-amber-700" />
            Thiếu một vài thông tin — bạn có thể điền trực tiếp ở form bên dưới:
          </div>
          <ul className="list-disc pl-4 space-y-0.5 text-amber-900">
            {lastParse.followup_questions.map((q, i) => (
              <li key={i}>{q}</li>
            ))}
          </ul>
        </div>
      )}

      {lastParse && lastParse.unmatched_places.length > 0 && (
        <div className="mt-2.5 flex items-start gap-2 rounded-xl border border-orange-200 bg-orange-50 px-3 py-2 text-xs text-orange-900">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-orange-600" />
          <span>
            Địa điểm ngoài phạm vi MVP <strong>Ninh Bình cũ</strong>:{" "}
            <strong>{lastParse.unmatched_places.join(", ")}</strong> (chưa được thêm vào lịch trình).
          </span>
        </div>
      )}
    </div>
  );
}
