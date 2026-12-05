"use client";

import { useState } from "react";
import { BookOpen, ExternalLink, Loader2, MessageCircleQuestion, Send, X } from "lucide-react";
import { api } from "@/lib/api";

interface QaDrawerProps {
  open: boolean;
  onClose: () => void;
  itineraryId?: string | null;
}

interface QaMessage {
  role: "user" | "assistant";
  text: string;
  sources?: Array<{ key: string; title: string; url: string }>;
}

const QUICK_QS = [
  "Giá vé và giờ mở cửa Tràng An?",
  "Mùa lúa chín Tam Cốc vào tháng mấy?",
  "Quán đặc sản dê núi ở Ninh Bình?",
  "Tổng chi phí lịch trình hiện tại hết bao nhiêu?",
];

export function QaDrawer({ open, onClose, itineraryId }: QaDrawerProps) {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<QaMessage[]>([
    {
      role: "assistant",
      text: "Chào bạn! Mình chỉ trả lời dựa trên cơ sở dữ liệu Ninh Bình đã kiểm chứng (có trích nguồn). Bạn muốn hỏi về vé, giờ mở cửa, mùa vụ, quán ăn hay chi phí lịch trình?",
    },
  ]);

  if (!open) return null;

  async function ask(q: string) {
    const trimmed = q.trim();
    if (!trimmed || loading) return;
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setInput("");
    setLoading(true);
    try {
      const res = await api.chat(trimmed, itineraryId);
      setMessages((prev) => [...prev, { role: "assistant", text: res.answer, sources: res.sources }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: err instanceof Error ? err.message : "Không thể kết nối tới API hỏi đáp." },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-karst-950/40 backdrop-blur-xs no-print" onClick={onClose}>
      <div
        className="flex h-full w-full max-w-md flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-karst-200 px-4 py-3.5 bg-karst-900 text-white">
          <div className="flex items-center gap-2">
            <MessageCircleQuestion className="h-5 w-5 text-karst-200" />
            <div>
              <h3 className="text-sm font-bold">Hỏi đáp có nguồn (RAG)</h3>
              <p className="text-[11px] text-karst-200">0% bịa đặt · Trích xuất trực tiếp từ DB</p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-1.5 hover:bg-karst-800">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-limestone-50/50">
          <div className="flex flex-wrap gap-1.5">
            {QUICK_QS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => void ask(q)}
                className="rounded-full border border-karst-200 bg-white px-2.5 py-1 text-[11px] font-medium text-karst-800 hover:bg-karst-50"
              >
                {q}
              </button>
            ))}
          </div>

          {messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-wrap ${
                  m.role === "user"
                    ? "bg-karst-700 text-white rounded-br-sm"
                    : "bg-white border border-karst-200 text-karst-900 rounded-bl-sm shadow-xs"
                }`}
              >
                {m.text}
                {m.sources && m.sources.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-karst-100 flex flex-wrap gap-1.5">
                    {m.sources.slice(0, 3).map((s, si) => (
                      <a
                        key={si}
                        href={s.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded bg-karst-50 px-2 py-0.5 text-[10px] font-medium text-karst-700 hover:underline"
                      >
                        <BookOpen className="h-2.5 w-2.5" /> {s.title} <ExternalLink className="h-2.5 w-2.5" />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2 text-xs text-karst-600">
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> Đang tra cứu cơ sở dữ liệu...
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void ask(input);
          }}
          className="border-t border-karst-200 bg-white p-3 flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Hỏi về giá vé, giờ mở cửa, quán ăn..."
            className="flex-1 rounded-xl border border-karst-200 px-3 py-2 text-xs focus:border-karst-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="inline-flex items-center justify-center rounded-xl bg-karst-700 px-3.5 py-2 text-white hover:bg-karst-800 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
