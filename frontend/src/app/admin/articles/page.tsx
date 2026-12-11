"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, RefreshCw, ShieldCheck, Tags, Trash2 } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import { ArticleStatusBadge } from "@/components/ArticleStatusBadge";
import { ModalDialog } from "@/components/ModalDialog";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, ForbiddenState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ArticleSummary, PaginatedResponse, PaginationMeta } from "@/types";

export default function AdminArticlesPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const { showToast } = useToast();

  const [visibility, setVisibility] = useState<"all" | "visible" | "hidden">("all");
  const [articles, setArticles] = useState<ArticleSummary[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);

  const [modalAction, setModalAction] = useState<{
    article: ArticleSummary;
    action: "hide" | "unhide" | "delete";
  } | null>(null);
  const [reason, setReason] = useState("");
  const [modalError, setModalError] = useState<string | null>(null);
  const [conflictReloadNeeded, setConflictReloadNeeded] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const loadArticles = useCallback(async (vis: string, targetPage: number) => {
    try {
      const qs = new URLSearchParams({ page: String(targetPage), page_size: "10" });
      if (vis !== "all") qs.set("visibility", vis);
      const res = await apiClient.get<PaginatedResponse<ArticleSummary>>(
        `/admin/articles?${qs.toString()}`
      );
      setError(null);
      setArticles(res.data.data);
      setMeta(res.data.meta);
    } catch (err) {
      const parsed = parseApiError(err);
      setError({ message: parsed.message, requestId: parsed.requestId });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login?next=/admin/articles");
      return;
    }
    if (!user) return;
    let active = true;
    const run = async () => {
      if (user.role !== "ADMIN") {
        if (active) setLoading(false);
        return;
      }
      try {
        const qs = new URLSearchParams({ page: String(page), page_size: "10" });
        if (visibility !== "all") qs.set("visibility", visibility);
        const res = await apiClient.get<PaginatedResponse<ArticleSummary>>(
          `/admin/articles?${qs.toString()}`
        );
        if (active) {
          setError(null);
          setArticles(res.data.data);
          setMeta(res.data.meta);
        }
      } catch (err) {
        if (active) {
          const parsed = parseApiError(err);
          setError({ message: parsed.message, requestId: parsed.requestId });
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [authLoading, user, visibility, page, router]);

  if (authLoading || loading) return <LoadingSkeleton rows={4} />;
  if (user && user.role !== "ADMIN") {
    return (
      <ForbiddenState message="Chỉ Quản trị viên (ADMIN) mới được truy cập khu vực kiểm duyệt bài viết." />
    );
  }
  if (error) {
    return (
      <ErrorState
        message={error.message}
        requestId={error.requestId}
        onRetry={() => void loadArticles(visibility, page)}
      />
    );
  }

  const handleSubmitModeration = async () => {
    if (!modalAction) return;
    if (!reason.trim()) {
      setModalError("Vui lòng nhập lý do kiểm duyệt.");
      return;
    }
    setModalError(null);
    setConflictReloadNeeded(false);
    setSubmitting(true);
    try {
      await apiClient.patch(`/admin/articles/${modalAction.article.id}/moderation`, {
        action: modalAction.action,
        reason: reason.trim(),
        expected_updated_at: modalAction.article.updated_at,
        confirm_delete: modalAction.action === "delete",
      });
      showToast("Đã cập nhật trạng thái kiểm duyệt.", "success");
      setModalAction(null);
      setReason("");
      await loadArticles(visibility, page);
    } catch (err) {
      const parsed = parseApiError(err);
      setModalError(parsed.message);
      if (parsed.status === 409) {
        setConflictReloadNeeded(true);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-brand-50 p-5">
        <div>
          <div className="inline-flex items-center gap-1.5 rounded-full bg-brand-600 px-2.5 py-0.5 text-xs font-bold text-white">
            <ShieldCheck className="h-3.5 w-3.5" />
            ADMIN
          </div>
          <h1 className="mt-2 text-2xl font-bold text-brand-900">Kiểm duyệt bài viết</h1>
          <p className="text-sm text-slate-600">
            Phạm vi kiểm duyệt chỉ gồm bài PUBLISHED / HIDDEN. Bản nháp (Draft) của tác giả không bao giờ hiển thị tại đây (D01-01).
          </p>
        </div>
        <Link
          href="/admin/tags"
          className="inline-flex min-h-[42px] items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-brand-900 hover:bg-slate-50"
        >
          <Tags className="h-4 w-4 text-brand-600" />
          Quản lý Tag
        </Link>
      </div>

      <div className="flex gap-2 border-b border-slate-200 pb-3">
        {(
          [
            { key: "all", label: "Tất cả (Published + Hidden)" },
            { key: "visible", label: "Đang hiển thị" },
            { key: "hidden", label: "Đã ẩn" },
          ] as const
        ).map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => {
              setVisibility(tab.key);
              setPage(1);
            }}
            className={`min-h-[38px] rounded-lg px-4 py-1.5 text-sm font-semibold ${
              visibility === tab.key
                ? "bg-brand-600 text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {articles.length === 0 ? (
        <EmptyState
          title="Không có bài viết nào khớp bộ lọc kiểm duyệt"
          description="Thay đổi bộ lọc để xem danh sách bài viết công khai hoặc đã ẩn."
        />
      ) : (
        <>
          <div className="space-y-3">
            {articles.map((art) => (
              <div
                key={art.id}
                className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 md:flex-row md:items-center"
              >
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <ArticleStatusBadge status={art.status} isHidden={art.is_hidden} />
                    <span className="text-xs text-slate-500">
                      Tác giả: {art.author.username} · Cập nhật:{" "}
                      {new Date(art.updated_at).toLocaleString("vi-VN")}
                    </span>
                  </div>
                  <h2 className="truncate text-lg font-bold text-brand-900">{art.title}</h2>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    href={`/articles/${art.slug}`}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Xem nội dung
                  </Link>
                  {!art.is_hidden ? (
                    <button
                      type="button"
                      onClick={() => {
                        setModalAction({ article: art, action: "hide" });
                        setReason("");
                        setModalError(null);
                        setConflictReloadNeeded(false);
                      }}
                      className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800"
                    >
                      <EyeOff className="h-3.5 w-3.5" />
                      Ẩn bài
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => {
                        setModalAction({ article: art, action: "unhide" });
                        setReason("");
                        setModalError(null);
                        setConflictReloadNeeded(false);
                      }}
                      className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800"
                    >
                      <Eye className="h-3.5 w-3.5" />
                      Bỏ ẩn
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setModalAction({ article: art, action: "delete" });
                      setReason("");
                      setModalError(null);
                      setConflictReloadNeeded(false);
                    }}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Xóa vi phạm
                  </button>
                </div>
              </div>
            ))}
          </div>
          <Pagination meta={meta} onPageChange={(p) => setPage(p)} />
        </>
      )}

      <ModalDialog
        open={Boolean(modalAction)}
        title={
          modalAction?.action === "hide"
            ? "Ẩn bài viết vi phạm"
            : modalAction?.action === "unhide"
              ? "Bỏ ẩn bài viết"
              : "Xóa bài viết vi phạm"
        }
        onClose={() => setModalAction(null)}
      >
        <div className="space-y-4">
          <p className="text-sm text-slate-600">
            Bài viết: <strong>{modalAction?.article.title}</strong>
          </p>
          {modalAction?.action === "delete" && (
            <p className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-800">
              Cảnh báo: Thao tác xóa vi phạm sẽ ẩn vĩnh viễn bài viết khỏi hệ thống và không có nút khôi phục trên giao diện.
            </p>
          )}
          <div>
            <label htmlFor="mod-reason-input" className="block text-sm font-semibold text-brand-900">
              Lý do kiểm duyệt (bắt buộc)
            </label>
            <textarea
              id="mod-reason-input"
              rows={3}
              maxLength={500}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Nhập lý do cụ thể..."
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          {modalError && (
            <div role="alert" className="rounded-lg bg-rose-50 p-3 text-xs text-rose-800">
              <p>{modalError}</p>
              {conflictReloadNeeded && (
                <button
                  type="button"
                  onClick={() => {
                    setModalAction(null);
                    void loadArticles(visibility, page);
                  }}
                  className="mt-2 inline-flex items-center gap-1 rounded bg-rose-700 px-2.5 py-1 text-xs font-semibold text-white"
                >
                  <RefreshCw className="h-3 w-3" />
                  Tải lại trạng thái hiện tại
                </button>
              )}
            </div>
          )}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setModalAction(null)}
              className="min-h-[40px] rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
            >
              Hủy
            </button>
            <button
              type="button"
              disabled={submitting}
              onClick={() => void handleSubmitModeration()}
              className={`min-h-[40px] rounded-lg px-4 py-2 text-sm font-semibold text-white ${
                modalAction?.action === "delete"
                  ? "bg-rose-600 hover:bg-rose-700"
                  : modalAction?.action === "hide"
                    ? "bg-amber-600 hover:bg-amber-700"
                    : "bg-emerald-600 hover:bg-emerald-700"
              }`}
            >
              {submitting ? "Đang xử lý..." : "Xác nhận"}
            </button>
          </div>
        </div>
      </ModalDialog>
    </div>
  );
}
