"use client";

import { useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Bookmark } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import type { ApiResponse } from "@/types";

interface BookmarkButtonProps {
  articleId: number;
  initialSaved: boolean;
}

export function BookmarkButton({ articleId, initialSaved }: BookmarkButtonProps) {
  const { user } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const { showToast } = useToast();
  const [saved, setSaved] = useState(initialSaved);
  const [submitting, setSubmitting] = useState(false);

  const handleToggle = async () => {
    if (!user) {
      router.push(`/login?next=${encodeURIComponent(pathname || "/")}`);
      return;
    }
    if (submitting) return;
    setSubmitting(true);
    try {
      const nextSaved = !saved;
      const res = await apiClient.post<ApiResponse<{ article_id: number; saved: boolean }>>(
        `/articles/${articleId}/bookmark`,
        { saved: nextSaved }
      );
      setSaved(res.data.data.saved);
      showToast(
        res.data.data.saved ? "Đã lưu bài viết vào danh sách đọc." : "Đã bỏ lưu bài viết.",
        "success"
      );
    } catch (err) {
      showToast(parseApiError(err).message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <button
      type="button"
      disabled={submitting}
      aria-pressed={saved}
      onClick={() => void handleToggle()}
      className={`inline-flex min-h-[44px] items-center gap-2 rounded-xl border px-4 py-2 text-sm font-semibold transition ${
        saved
          ? "border-brand-600 bg-brand-50 text-brand-700"
          : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
      } disabled:opacity-60`}
    >
      <Bookmark className={`h-4 w-4 ${saved ? "fill-brand-600 text-brand-600" : ""}`} />
      {saved ? "Đã lưu" : "Lưu bài"}
    </button>
  );
}
