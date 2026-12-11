"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Edit3, Eye, Plus, Trash2 } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import { ModalDialog } from "@/components/ModalDialog";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { PaginatedResponse, PaginationMeta, SeriesSummary } from "@/types";

export default function DashboardSeriesPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const { showToast } = useToast();

  const [seriesList, setSeriesList] = useState<SeriesSummary[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<SeriesSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadSeries = useCallback(async (targetPage: number) => {
    try {
      const res = await apiClient.get<PaginatedResponse<SeriesSummary>>(
        `/series?scope=mine&page=${targetPage}&page_size=10`
      );
      setError(null);
      setSeriesList(res.data.data);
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
      router.push("/login?next=/dashboard/series");
      return;
    }
    if (!user) return;
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.get<PaginatedResponse<SeriesSummary>>(
          `/series?scope=mine&page=${page}&page_size=10`
        );
        if (active) {
          setError(null);
          setSeriesList(res.data.data);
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
  }, [authLoading, user, page, router]);

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await apiClient.delete(`/series/${deleteTarget.id}?confirm=true`);
      showToast("Đã xóa Series (các bài viết bên trong vẫn được giữ nguyên).", "success");
      setDeleteTarget(null);
      await loadSeries(page);
    } catch (err) {
      showToast(parseApiError(err).message, "error");
    } finally {
      setDeleting(false);
    }
  };

  if (authLoading || loading) {
    return <LoadingSkeleton rows={3} />;
  }

  if (error) {
    return (
      <ErrorState
        message={error.message}
        requestId={error.requestId}
        onRetry={() => void loadSeries(page)}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-brand-900">Series của tôi</h1>
          <p className="text-sm text-slate-600">
            Tổ chức bài viết thành các chuỗi học tập có thứ tự.
          </p>
        </div>
        <Link
          href="/dashboard/series/new"
          className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
        >
          <Plus className="h-4 w-4" />
          Tạo Series mới
        </Link>
      </div>

      {seriesList.length === 0 ? (
        <EmptyState
          title="Bạn chưa tạo Series nào"
          description="Gom nhóm các bài viết cùng chủ đề để độc giả theo dõi dễ dàng theo lộ trình."
          actionLabel="+ Tạo Series đầu tiên"
          actionHref="/dashboard/series/new"
        />
      ) : (
        <>
          <div className="space-y-3">
            {seriesList.map((s) => (
              <div
                key={s.id}
                className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 sm:flex-row sm:items-center"
              >
                <div className="min-w-0 flex-1">
                  <h2 className="truncate text-lg font-bold text-brand-900">{s.title}</h2>
                  {s.description && (
                    <p className="mt-1 line-clamp-2 text-sm text-slate-600">{s.description}</p>
                  )}
                  <p className="mt-2 text-xs text-slate-500">{s.article_count} bài viết</p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    href={`/series/${s.slug}`}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Xem
                  </Link>
                  <Link
                    href={`/dashboard/series/${s.id}`}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-brand-500/40 bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-700"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    Sắp xếp / Sửa
                  </Link>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(s)}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700"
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

      <ModalDialog
        open={Boolean(deleteTarget)}
        title="Xóa Series?"
        onClose={() => setDeleteTarget(null)}
      >
        <p className="text-sm text-slate-600">
          Bạn có chắc muốn xóa Series <strong>{deleteTarget?.title}</strong>? Các bài viết trong Series vẫn được giữ nguyên.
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
            disabled={deleting}
            onClick={() => void handleConfirmDelete()}
            className="min-h-[40px] rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white"
          >
            {deleting ? "Đang xóa..." : "Xác nhận xóa"}
          </button>
        </div>
      </ModalDialog>
    </div>
  );
}
