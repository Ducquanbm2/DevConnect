"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BookmarkMinus } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { BookmarkListItem, PaginatedResponse, PaginationMeta } from "@/types";

export default function BookmarksPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const { showToast } = useToast();

  const [items, setItems] = useState<BookmarkListItem[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);

  const loadBookmarks = useCallback(async (targetPage: number) => {
    try {
      const res = await apiClient.get<PaginatedResponse<BookmarkListItem>>(
        `/me/bookmarks?page=${targetPage}&page_size=10`
      );
      setError(null);
      setItems(res.data.data);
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
      router.push("/login?next=/me/bookmarks");
      return;
    }
    if (!user) return;
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.get<PaginatedResponse<BookmarkListItem>>(
          `/me/bookmarks?page=${page}&page_size=10`
        );
        if (active) {
          setError(null);
          setItems(res.data.data);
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

  const handleUnsave = async (articleId: number) => {
    try {
      await apiClient.post(`/articles/${articleId}/bookmark`, { saved: false });
      showToast("Đã bỏ lưu bài viết.", "success");
      await loadBookmarks(page);
    } catch (err) {
      showToast(parseApiError(err).message, "error");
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
        onRetry={() => void loadBookmarks(page)}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-brand-900">Bài viết đã lưu</h1>
          <p className="text-sm text-slate-600">Danh sách tham khảo cá nhân của bạn.</p>
        </div>
        <Link href="/search" className="text-sm font-medium text-brand-600 hover:underline">
          Khám phá thêm →
        </Link>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="Bạn chưa lưu bài viết nào"
          description="Nhấn nút Lưu bài trên trang chi tiết bài viết để đưa vào danh sách đọc lại."
          actionLabel="Khám phá bài viết"
          actionHref="/search"
        />
      ) : (
        <>
          <div className="space-y-3">
            {items.map((item) => (
              <div
                key={item.id}
                className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 sm:flex-row sm:items-center"
              >
                <div className="min-w-0 flex-1">
                  {item.article ? (
                    <>
                      <Link
                        href={`/articles/${item.article.slug}`}
                        className="text-lg font-bold text-brand-900 hover:text-brand-600"
                      >
                        {item.article.title}
                      </Link>
                      {item.article.summary && (
                        <p className="mt-1 line-clamp-2 text-sm text-slate-600">
                          {item.article.summary}
                        </p>
                      )}
                      <p className="mt-2 text-xs text-slate-500">
                        Tác giả: {item.article.author.full_name || item.article.author.username}
                      </p>
                    </>
                  ) : (
                    <div>
                      <p className="font-semibold text-slate-700">
                        Bài viết không còn khả dụng
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        Bài viết này đã được chuyển về bản nháp, bị ẩn hoặc đã xóa.
                      </p>
                    </div>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => void handleUnsave(item.article_id)}
                  className="inline-flex min-h-[40px] shrink-0 items-center gap-1.5 rounded-xl border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-rose-50 hover:text-rose-700"
                >
                  <BookmarkMinus className="h-4 w-4" />
                  Bỏ lưu
                </button>
              </div>
            ))}
          </div>

          <Pagination meta={meta} onPageChange={(p) => setPage(p)} />
        </>
      )}
    </div>
  );
}
