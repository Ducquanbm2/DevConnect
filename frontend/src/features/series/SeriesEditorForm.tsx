"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowDown,
  ArrowUp,
  GripVertical,
  Loader2,
  Plus,
  RefreshCw,
  Save,
  Search,
  Trash2,
} from "lucide-react";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import type {
  ApiResponse,
  ArticleSummary,
  PaginatedResponse,
  PaginationMeta,
  SeriesOwnerDetail,
  SeriesOwnerMember,
} from "@/types";

interface SeriesEditorFormProps {
  initialSeries?: SeriesOwnerDetail | null;
}

interface MemberDraftItem {
  article_id: number;
  title: string;
  state: SeriesOwnerMember["state"];
}

export function SeriesEditorForm({ initialSeries }: SeriesEditorFormProps) {
  const router = useRouter();
  const { showToast } = useToast();

  const [title, setTitle] = useState(initialSeries?.title ?? "");
  const [description, setDescription] = useState(initialSeries?.description ?? "");
  const [members, setMembers] = useState<MemberDraftItem[]>(() => {
    if (!initialSeries) return [];
    return initialSeries.memberships.map((m) => ({
      article_id: m.article_id,
      title: m.article?.title || `Bài viết #${m.article_id} (Đã xóa)`,
      state: m.state,
    }));
  });

  const [publishedPool, setPublishedPool] = useState<ArticleSummary[]>([]);
  const [poolQuery, setPoolQuery] = useState("");
  const [poolMeta, setPoolMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 50,
    total_items: 0,
    total_pages: 0,
  });
  const [poolPage, setPoolPage] = useState(1);
  const [poolLoading, setPoolLoading] = useState(true);
  const [poolLoadingMore, setPoolLoadingMore] = useState(false);
  const [poolError, setPoolError] = useState<string | null>(null);
  const poolReqSeqRef = useRef(0);

  const [dragIndex, setDragIndex] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const fetchPublishedPool = useCallback(async (q: string, page: number, append: boolean) => {
    const seq = ++poolReqSeqRef.current;
    if (append) {
      setPoolLoadingMore(true);
    } else {
      setPoolLoading(true);
    }
    setPoolError(null);
    try {
      const params = new URLSearchParams({
        status: "PUBLISHED",
        exclude_hidden: "true",
        page: String(page),
        page_size: "50",
      });
      if (q.trim()) params.set("q", q.trim());

      const res = await apiClient.get<PaginatedResponse<ArticleSummary>>(
        `/me/articles?${params.toString()}`
      );
      if (seq !== poolReqSeqRef.current) return;
      const incoming = res.data.data.filter((a) => !a.is_hidden);
      setPublishedPool((prev) => {
        if (!append) return incoming;
        const seen = new Set(prev.map((item) => item.id));
        return [...prev, ...incoming.filter((item) => !seen.has(item.id))];
      });
      setPoolMeta(res.data.meta);
      setPoolPage(page);
    } catch (err) {
      if (seq !== poolReqSeqRef.current) return;
      setPoolError(parseApiError(err).message);
    } finally {
      if (seq === poolReqSeqRef.current) {
        setPoolLoading(false);
        setPoolLoadingMore(false);
      }
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchPublishedPool(poolQuery, 1, false);
    }, poolQuery ? 200 : 0);
    return () => window.clearTimeout(timer);
  }, [poolQuery, fetchPublishedPool]);

  const memberIds = new Set(members.map((m) => m.article_id));
  const addableArticles = publishedPool.filter((a) => !memberIds.has(a.id));
  const hasMorePool = poolPage < poolMeta.total_pages;

  const addArticle = (art: ArticleSummary) => {
    setMembers((prev) => {
      if (prev.some((m) => m.article_id === art.id)) return prev;
      return [...prev, { article_id: art.id, title: art.title, state: "PUBLISHED" }];
    });
  };

  const moveItem = (index: number, direction: -1 | 1) => {
    const target = index + direction;
    if (target < 0 || target >= members.length) return;
    setMembers((prev) => {
      const next = [...prev];
      const [item] = next.splice(index, 1);
      next.splice(target, 0, item);
      return next;
    });
  };

  const removeItem = (articleId: number) => {
    setMembers((prev) => prev.filter((m) => m.article_id !== articleId));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!title.trim()) {
      setError("Tiêu đề Series không được để trống.");
      return;
    }
    setSaving(true);
    try {
      const payload = {
        title: title.trim(),
        description: description.trim() || null,
        article_ids: members.map((m) => m.article_id),
      };
      if (initialSeries) {
        await apiClient.put<ApiResponse<SeriesOwnerDetail>>(
          `/series/${initialSeries.id}`,
          payload
        );
        showToast("Đã cập nhật Series.", "success");
      } else {
        await apiClient.post<ApiResponse<SeriesOwnerDetail>>("/series", payload);
        showToast("Đã tạo Series mới.", "success");
      }
      router.push("/dashboard/series");
    } catch (err) {
      setError(parseApiError(err).message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSave} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-brand-900">
            {initialSeries ? "Chỉnh sửa Series" : "Tạo Series học tập mới"}
          </h1>
          <p className="text-sm text-slate-600">
            Sắp xếp bài viết bằng kéo-thả hoặc nút Lên/Xuống (hỗ trợ bàn phím).
          </p>
        </div>
        <button
          type="button"
          onClick={() => router.push("/dashboard/series")}
          className="min-h-[40px] rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700"
        >
          Quay lại
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          {error}
        </div>
      )}

      <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5">
        <div>
          <label htmlFor="series-title-input" className="block text-sm font-semibold text-brand-900">
            Tiêu đề Series
          </label>
          <input
            id="series-title-input"
            type="text"
            required
            maxLength={255}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Ví dụ: Lộ trình Backend FastAPI"
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
        </div>
        <div>
          <label htmlFor="series-desc-input" className="block text-sm font-semibold text-brand-900">
            Mô tả (tùy chọn)
          </label>
          <textarea
            id="series-desc-input"
            rows={3}
            maxLength={10000}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Ordered members */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-base font-bold text-brand-900">
            Thứ tự bài trong Series ({members.length})
          </h2>
          {members.length === 0 ? (
            <p className="mt-3 rounded-xl border border-dashed border-slate-300 p-4 text-sm text-slate-500">
              Chưa có bài nào trong Series. Chọn bài đã xuất bản từ cột bên phải.
            </p>
          ) : (
            <ul className="mt-3 space-y-2">
              {members.map((item, idx) => (
                <li
                  key={item.article_id}
                  draggable
                  onDragStart={() => setDragIndex(idx)}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={() => {
                    if (dragIndex === null || dragIndex === idx) return;
                    setMembers((prev) => {
                      const next = [...prev];
                      const [moved] = next.splice(dragIndex, 1);
                      next.splice(idx, 0, moved);
                      return next;
                    });
                    setDragIndex(null);
                  }}
                  className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 bg-brand-50 p-3"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <GripVertical className="h-4 w-4 shrink-0 text-slate-400" />
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-600 text-xs font-bold text-white">
                      {idx + 1}
                    </span>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-brand-900">{item.title}</p>
                      {item.state !== "PUBLISHED" && (
                        <p className="text-xs text-amber-700">
                          {item.state === "DRAFT"
                            ? "Đang ở Bản nháp — tạm ẩn công khai"
                            : item.state === "HIDDEN"
                              ? "Đang bị ẩn — tạm ẩn công khai"
                              : "Bài viết đã xóa"}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-1">
                    <button
                      type="button"
                      disabled={idx === 0}
                      aria-label={`Di chuyển ${item.title} lên`}
                      onClick={() => moveItem(idx, -1)}
                      className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                    >
                      <ArrowUp className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      disabled={idx === members.length - 1}
                      aria-label={`Di chuyển ${item.title} xuống`}
                      onClick={() => moveItem(idx, 1)}
                      className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                    >
                      <ArrowDown className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Gỡ ${item.title} khỏi Series`}
                      onClick={() => removeItem(item.article_id)}
                      className="flex h-9 w-9 items-center justify-center rounded-lg border border-rose-200 bg-white text-rose-700 hover:bg-rose-50"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* Published articles pool */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-brand-900">
                Bài viết đã xuất bản của bạn
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Chỉ bài PUBLISHED thuộc sở hữu của bạn mới có thể thêm vào Series (BR-08).
                {poolMeta.total_items > 0 && ` (${publishedPool.length}/${poolMeta.total_items} bài)`}
              </p>
            </div>
          </div>

          <div className="relative mt-3">
            <label htmlFor="series-pool-search" className="sr-only">
              Tìm bài viết đã xuất bản
            </label>
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              id="series-pool-search"
              type="search"
              value={poolQuery}
              onChange={(e) => setPoolQuery(e.target.value)}
              placeholder="Tìm bài viết đã xuất bản theo tiêu đề..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 focus:border-brand-600 focus:bg-white"
            />
          </div>

          {poolError && (
            <div
              role="alert"
              className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800"
            >
              <span>Không tải được danh sách bài viết: {poolError}</span>
              <button
                type="button"
                onClick={() =>
                  void fetchPublishedPool(
                    poolQuery,
                    poolPage > 1 && publishedPool.length > 0 ? poolPage : 1,
                    poolPage > 1 && publishedPool.length > 0
                  )
                }
                className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1 font-semibold text-rose-800 hover:bg-rose-100"
              >
                <RefreshCw className="h-3 w-3" />
                Thử lại
              </button>
            </div>
          )}

          {poolLoading ? (
            <div className="mt-4 flex items-center gap-2 text-xs text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin" />
              Đang tải danh sách bài viết đã xuất bản...
            </div>
          ) : addableArticles.length === 0 ? (
            <p className="mt-3 rounded-xl border border-dashed border-slate-300 p-4 text-sm text-slate-500">
              {poolQuery.trim()
                ? "Không tìm thấy bài viết khả dụng khớp từ khóa."
                : "Không còn bài viết xuất bản khả dụng để thêm."}
            </p>
          ) : (
            <ul className="mt-3 max-h-80 space-y-2 overflow-y-auto">
              {addableArticles.map((art) => (
                <li
                  key={art.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 p-3"
                >
                  <span className="truncate text-sm font-medium text-slate-800">{art.title}</span>
                  <button
                    type="button"
                    onClick={() => addArticle(art)}
                    className="inline-flex min-h-[36px] shrink-0 items-center gap-1 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Thêm
                  </button>
                </li>
              ))}
            </ul>
          )}

          {hasMorePool && !poolLoading && (
            <div className="mt-3 flex justify-center">
              <button
                type="button"
                disabled={poolLoadingMore}
                onClick={() => void fetchPublishedPool(poolQuery, poolPage + 1, true)}
                className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-brand-500/40 bg-brand-50 px-3.5 py-1.5 text-xs font-semibold text-brand-700 hover:bg-brand-100 disabled:opacity-60"
              >
                {poolLoadingMore ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    Đang tải thêm bài viết...
                  </>
                ) : (
                  "Tải thêm bài viết"
                )}
              </button>
            </div>
          )}
        </section>
      </div>

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={saving}
          className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-brand-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
        >
          <Save className="h-4 w-4" />
          {saving ? "Đang lưu Series..." : "Lưu Series"}
        </button>
      </div>
    </form>
  );
}
