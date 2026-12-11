"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Edit3, Eye, FileDown, PenSquare, Trash2 } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import { ArticleStatusBadge } from "@/components/ArticleStatusBadge";
import { ModalDialog } from "@/components/ModalDialog";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ArticleDetail, ArticleSummary, PaginatedResponse, PaginationMeta } from "@/types";

export default function DashboardArticlesPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const { showToast } = useToast();

  const [tab, setTab] = useState<"ALL" | "PUBLISHED" | "DRAFT">("ALL");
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

  const [deleteTarget, setDeleteTarget] = useState<ArticleSummary | null>(null);
  const [unpublishTarget, setUnpublishTarget] = useState<ArticleSummary | null>(null);
  const [busy, setBusy] = useState(false);

  const loadArticles = useCallback(async (targetTab: string, targetPage: number) => {
    try {
      const qs = new URLSearchParams({
        page: String(targetPage),
        page_size: "10",
      });
      if (targetTab !== "ALL") qs.set("status", targetTab);
      const res = await apiClient.get<PaginatedResponse<ArticleSummary>>(
        `/me/articles?${qs.toString()}`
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
      router.push("/login?next=/dashboard/articles");
      return;
    }
    if (!user) return;
    let active = true;
    const run = async () => {
      try {
        const qs = new URLSearchParams({
          page: String(page),
          page_size: "10",
        });
        if (tab !== "ALL") qs.set("status", tab);
        const res = await apiClient.get<PaginatedResponse<ArticleSummary>>(
          `/me/articles?${qs.toString()}`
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
  }, [authLoading, user, tab, page, router]);

  const handleConfirmUnpublish = async () => {
    if (!unpublishTarget) return;
    setBusy(true);
    try {
      const detailRes = await apiClient.get<{ data: ArticleDetail }>(
        `/articles/${encodeURIComponent(unpublishTarget.slug)}`
      );
      const detail = detailRes.data.data;
      await apiClient.put(`/articles/${unpublishTarget.id}`, {
        title: detail.title,
        summary: detail.summary,
        cover_image_url: detail.cover_image_url,
        content_markdown: detail.content_markdown,
        status: "DRAFT",
        tag_ids: detail.tags.map((t) => t.id),
      });
      showToast("Đã đưa bài viết về Bản nháp.", "success");
      setUnpublishTarget(null);
      await loadArticles(tab, page);
    } catch (err) {
      showToast(parseApiError(err).message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setBusy(true);
    try {
      await apiClient.delete(`/articles/${deleteTarget.id}?confirm=true`);
      showToast("Đã xóa bài viết.", "success");
      setDeleteTarget(null);
      await loadArticles(tab, page);
    } catch (err) {
      showToast(parseApiError(err).message, "error");
    } finally {
      setBusy(false);
    }
  };

  if (authLoading || loading) {
    return <LoadingSkeleton rows={4} />;
  }

  if (error) {
    return (
      <ErrorState
        message={error.message}
        requestId={error.requestId}
        onRetry={() => void loadArticles(tab, page)}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-brand-900">Quản lý bài viết</h1>
          <p className="text-sm text-slate-600">
            Theo dõi bản nháp (Draft) và bài đã xuất bản (Published) của bạn.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            href="/dashboard/series"
            className="inline-flex min-h-[42px] items-center rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Quản lý Series
          </Link>
          <Link
            href="/editor/new"
            className="inline-flex min-h-[42px] items-center gap-2 rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
          >
            <PenSquare className="h-4 w-4" />
            Viết bài mới
          </Link>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 border-b border-slate-200 pb-3">
        {(
          [
            { key: "ALL", label: "Tất cả" },
            { key: "PUBLISHED", label: "Đã xuất bản" },
            { key: "DRAFT", label: "Bản nháp" },
          ] as const
        ).map((item) => (
          <button
            key={item.key}
            type="button"
            onClick={() => {
              setTab(item.key);
              setPage(1);
            }}
            className={`min-h-[38px] rounded-lg px-4 py-1.5 text-sm font-semibold ${
              tab === item.key
                ? "bg-brand-600 text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {articles.length === 0 ? (
        <EmptyState
          title="Bạn chưa có bài viết nào"
          description="Hãy tạo bản nháp hoặc xuất bản bài viết kỹ thuật đầu tiên của bạn."
          actionLabel="+ Viết bài mới"
          actionHref="/editor/new"
        />
      ) : (
        <>
          <div className="space-y-3">
            {articles.map((article) => (
              <div
                key={article.id}
                className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 md:flex-row md:items-center"
              >
                <div className="min-w-0 flex-1 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <ArticleStatusBadge status={article.status} isHidden={article.is_hidden} />
                    <span className="text-xs text-slate-500">
                      Cập nhật: {new Date(article.updated_at).toLocaleString("vi-VN")}
                    </span>
                  </div>
                  <h2 className="truncate text-lg font-bold text-brand-900">
                    {article.title || "(Chưa đặt tiêu đề)"}
                  </h2>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    href={`/articles/${article.slug}`}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Xem
                  </Link>
                  <Link
                    href={`/editor/${article.id}`}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-brand-500/40 bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-700 hover:bg-brand-100"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    Sửa
                  </Link>
                  {article.status === "PUBLISHED" && (
                    <button
                      type="button"
                      onClick={() => setUnpublishTarget(article)}
                      className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100"
                    >
                      <FileDown className="h-3.5 w-3.5" />
                      Đưa về nháp
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(article)}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Xóa
                  </button>
                </div>
              </div>
            ))}
          </div>

          <Pagination meta={meta} onPageChange={(p) => setPage(p)} />
        </>
      )}

      {/* Unpublish confirmation dialog */}
      <ModalDialog
        open={Boolean(unpublishTarget)}
        title="Đưa bài viết về Bản nháp?"
        onClose={() => setUnpublishTarget(null)}
      >
        <p className="text-sm text-slate-600">
          Bài viết <strong>{unpublishTarget?.title}</strong> sẽ tạm ẩn khỏi trang chủ, tìm kiếm và Series công khai cho đến khi bạn xuất bản lại.
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={() => setUnpublishTarget(null)}
            className="min-h-[40px] rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
          >
            Hủy
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void handleConfirmUnpublish()}
            className="min-h-[40px] rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white"
          >
            {busy ? "Đang xử lý..." : "Xác nhận về nháp"}
          </button>
        </div>
      </ModalDialog>

      {/* Soft-delete confirmation dialog */}
      <ModalDialog
        open={Boolean(deleteTarget)}
        title="Xác nhận xóa bài viết"
        onClose={() => setDeleteTarget(null)}
      >
        <p className="text-sm text-slate-600">
          Bạn có chắc muốn xóa bài viết <strong>{deleteTarget?.title || "(Không tiêu đề)"}</strong>? Sau khi xóa, bài viết sẽ không còn truy cập được.
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={() => setDeleteTarget(null)}
            className="min-h-[40px] rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
          >
            Hủy
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void handleConfirmDelete()}
            className="min-h-[40px] rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white"
          >
            {busy ? "Đang xóa..." : "Xác nhận xóa"}
          </button>
        </div>
      </ModalDialog>
    </div>
  );
}
