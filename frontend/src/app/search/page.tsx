"use client";

import React, { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Loader2, RefreshCw, Search, Tag as TagIcon, X } from "lucide-react";
import { apiClient, parseApiError } from "@/lib/api";
import { ArticleCard } from "@/components/ArticleCard";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ArticleSummary, PaginatedResponse, PaginationMeta, Tag } from "@/types";

function SearchTagFilter({
  selectedTagSlug,
  onSelectTag,
}: {
  selectedTagSlug: string;
  onSelectTag: (nextTagSlug: string) => void;
}) {
  const [tagQuery, setTagQuery] = useState("");
  const [tags, setTags] = useState<Tag[]>([]);
  const [tagMeta, setTagMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 50,
    total_items: 0,
    total_pages: 0,
  });
  const [tagPage, setTagPage] = useState(1);
  const [loadingTags, setLoadingTags] = useState(true);
  const [loadingMoreTags, setLoadingMoreTags] = useState(false);
  const [tagError, setTagError] = useState<string | null>(null);
  const requestSeqRef = useRef(0);

  const fetchTags = useCallback(async (q: string, page: number, append: boolean) => {
    const seq = ++requestSeqRef.current;
    if (append) {
      setLoadingMoreTags(true);
    } else {
      setLoadingTags(true);
    }
    setTagError(null);
    try {
      const params = new URLSearchParams({
        page: String(page),
        page_size: "50",
      });
      if (q.trim()) params.set("q", q.trim());
      const res = await apiClient.get<PaginatedResponse<Tag>>(`/tags?${params.toString()}`);
      if (seq !== requestSeqRef.current) return;
      const incoming = res.data.data;
      setTags((prev) => {
        if (!append) return incoming;
        const seen = new Set(prev.map((t) => t.id));
        return [...prev, ...incoming.filter((t) => !seen.has(t.id))];
      });
      setTagMeta(res.data.meta);
      setTagPage(page);
    } catch (err) {
      if (seq !== requestSeqRef.current) return;
      setTagError(parseApiError(err).message);
    } finally {
      if (seq === requestSeqRef.current) {
        setLoadingTags(false);
        setLoadingMoreTags(false);
      }
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchTags(tagQuery, 1, false);
    }, tagQuery ? 200 : 0);
    return () => window.clearTimeout(timer);
  }, [tagQuery, fetchTags]);

  const hasMore = tagPage < tagMeta.total_pages;
  const selectedInList = tags.some((t) => t.slug === selectedTagSlug);

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <TagIcon className="h-4 w-4 text-brand-600" />
          <span className="text-sm font-semibold text-brand-900">Lọc theo Tag</span>
          {tagMeta.total_items > 0 && (
            <span className="text-xs text-slate-500">
              (hiển thị {tags.length}/{tagMeta.total_items} Tag)
            </span>
          )}
        </div>
        <div className="relative w-full sm:w-64">
          <label htmlFor="search-tag-filter-input" className="sr-only">
            Tìm Tag
          </label>
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
          <input
            id="search-tag-filter-input"
            type="search"
            value={tagQuery}
            onChange={(e) => setTagQuery(e.target.value)}
            placeholder="Tìm tên hoặc slug Tag..."
            className="w-full rounded-lg border border-slate-300 bg-slate-50 py-1.5 pl-8 pr-3 text-xs text-slate-900 focus:border-brand-600 focus:bg-white"
          />
        </div>
      </div>

      {tagError && (
        <div
          role="alert"
          className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800"
        >
          <span>Không tải được danh sách Tag: {tagError}</span>
          <button
            type="button"
            onClick={() => void fetchTags(tagQuery, tagPage > 1 && tags.length > 0 ? tagPage : 1, tags.length > 0 && tagPage > 1)}
            className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1 font-semibold text-rose-800 hover:bg-rose-100"
          >
            <RefreshCw className="h-3 w-3" />
            Thử lại
          </button>
        </div>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => onSelectTag("")}
          className={`rounded-full border px-3 py-1 text-xs font-medium ${
            !selectedTagSlug
              ? "border-brand-600 bg-brand-600 text-white"
              : "border-slate-300 bg-white text-slate-700 hover:border-brand-500"
          }`}
        >
          Tất cả Tag
        </button>

        {selectedTagSlug && !selectedInList && (
          <button
            type="button"
            onClick={() => onSelectTag("")}
            className="inline-flex items-center gap-1 rounded-full border border-brand-600 bg-brand-600 px-3 py-1 text-xs font-medium text-white"
          >
            Đang lọc: {selectedTagSlug}
            <X className="h-3 w-3" />
          </button>
        )}

        {loadingTags ? (
          <span className="inline-flex items-center gap-1.5 px-2 py-1 text-xs text-slate-500">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            Đang tải Tag...
          </span>
        ) : tags.length === 0 && !tagError ? (
          <span className="px-2 py-1 text-xs text-slate-500">Không tìm thấy Tag phù hợp.</span>
        ) : (
          tags.map((tag) => (
            <button
              key={tag.id}
              type="button"
              onClick={() => onSelectTag(selectedTagSlug === tag.slug ? "" : tag.slug)}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
                selectedTagSlug === tag.slug
                  ? "border-brand-600 bg-brand-600 text-white"
                  : "border-slate-300 bg-white text-slate-700 hover:border-brand-500"
              }`}
            >
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: selectedTagSlug === tag.slug ? "#FFFFFF" : tag.color_hex }}
              />
              {tag.name}
            </button>
          ))
        )}

        {hasMore && !loadingTags && (
          <button
            type="button"
            disabled={loadingMoreTags}
            onClick={() => void fetchTags(tagQuery, tagPage + 1, true)}
            className="inline-flex items-center gap-1 rounded-full border border-brand-500/50 bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700 hover:bg-brand-100 disabled:opacity-60"
          >
            {loadingMoreTags ? (
              <>
                <Loader2 className="h-3 w-3 animate-spin" />
                Đang tải thêm...
              </>
            ) : (
              "Tải thêm Tag"
            )}
          </button>
        )}
      </div>
    </div>
  );
}

function SearchResults({
  urlQ,
  urlTag,
  urlPage,
  onNavigate,
}: {
  urlQ: string;
  urlTag: string;
  urlPage: number;
  onNavigate: (nextQ: string, nextTag: string, nextPage: number) => void;
}) {
  const [articles, setArticles] = useState<ArticleSummary[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);

  const fetchResults = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (urlQ.trim()) params.set("q", urlQ.trim());
      if (urlTag.trim()) params.set("tag", urlTag.trim());
      params.set("page", String(urlPage));
      params.set("page_size", "10");

      const artRes = await apiClient.get<PaginatedResponse<ArticleSummary>>(
        `/articles?${params.toString()}`
      );
      setError(null);
      setArticles(artRes.data.data);
      setMeta(artRes.data.meta);
    } catch (err) {
      const parsed = parseApiError(err);
      setError({ message: parsed.message, requestId: parsed.requestId });
    } finally {
      setLoading(false);
    }
  }, [urlQ, urlTag, urlPage]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const params = new URLSearchParams();
        if (urlQ.trim()) params.set("q", urlQ.trim());
        if (urlTag.trim()) params.set("tag", urlTag.trim());
        params.set("page", String(urlPage));
        params.set("page_size", "10");

        const artRes = await apiClient.get<PaginatedResponse<ArticleSummary>>(
          `/articles?${params.toString()}`
        );
        if (active) {
          setError(null);
          setArticles(artRes.data.data);
          setMeta(artRes.data.meta);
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
  }, [urlQ, urlTag, urlPage]);

  return (
    <div className="mt-6">
      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState
          message={error.message}
          requestId={error.requestId}
          onRetry={() => void fetchResults()}
        />
      ) : articles.length === 0 ? (
        <EmptyState
          title="Không tìm thấy bài viết phù hợp"
          description="Không tìm thấy bài viết phù hợp với từ khóa và Tag hiện tại."
          actionLabel={meta.total_items > 0 && urlPage > 1 ? "Về trang 1" : "Xóa bộ lọc"}
          onAction={() =>
            meta.total_items > 0 && urlPage > 1
              ? onNavigate(urlQ, urlTag, 1)
              : onNavigate("", "", 1)
          }
        />
      ) : (
        <>
          <div className="space-y-4">
            {articles.map((article) => (
              <ArticleCard key={article.id} article={article} />
            ))}
          </div>
          <Pagination
            meta={meta}
            onPageChange={(nextPage) => onNavigate(urlQ, urlTag, nextPage)}
          />
        </>
      )}
    </div>
  );
}

function SearchContent() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const urlQ = searchParams.get("q") || "";
  const urlTag = searchParams.get("tag") || "";
  const urlPage = Math.max(1, Number(searchParams.get("page") || "1") || 1);

  const [inputQ, setInputQ] = useState(urlQ);

  const pushFilters = (nextQ: string, nextTag: string, nextPage: number) => {
    setInputQ(nextQ);
    const params = new URLSearchParams();
    if (nextQ.trim()) params.set("q", nextQ.trim());
    if (nextTag.trim()) params.set("tag", nextTag.trim());
    params.set("page", String(nextPage));
    router.push(`/search?${params.toString()}`);
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-brand-50 p-5">
        <h1 className="text-2xl font-bold text-brand-900">Tìm kiếm & Lọc bài viết</h1>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            pushFilters(inputQ, urlTag, 1);
          }}
          className="mt-4 flex flex-col gap-3 sm:flex-row"
        >
          <div className="relative flex-1">
            <label htmlFor="search-page-input" className="sr-only">
              Từ khóa tiêu đề
            </label>
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              id="search-page-input"
              type="search"
              value={inputQ}
              onChange={(e) => setInputQ(e.target.value)}
              placeholder="Nhập từ khóa theo tiêu đề bài viết..."
              className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900"
            />
          </div>
          <button
            type="submit"
            className="min-h-[44px] rounded-xl bg-brand-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
          >
            Tìm kiếm
          </button>
          {(urlQ || urlTag) && (
            <button
              type="button"
              onClick={() => pushFilters("", "", 1)}
              className="inline-flex min-h-[44px] items-center justify-center gap-1 rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <X className="h-4 w-4" />
              Xóa bộ lọc
            </button>
          )}
        </form>
      </div>

      <SearchTagFilter
        selectedTagSlug={urlTag}
        onSelectTag={(nextTag) => pushFilters(urlQ, nextTag, 1)}
      />

      <SearchResults
        key={`${urlQ}|${urlTag}|${urlPage}`}
        urlQ={urlQ}
        urlTag={urlTag}
        urlPage={urlPage}
        onNavigate={pushFilters}
      />
    </div>
  );
}

export default function SearchPage() {
  return (
    <Suspense fallback={<LoadingSkeleton rows={4} />}>
      <SearchContent />
    </Suspense>
  );
}
