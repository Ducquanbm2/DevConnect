"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Search, X } from "lucide-react";
import { apiClient, parseApiError } from "@/lib/api";
import { ArticleCard } from "@/components/ArticleCard";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ArticleSummary, PaginatedResponse, PaginationMeta, Tag } from "@/types";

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
  const [tags, setTags] = useState<Tag[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);

  const fetchResults = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (urlQ.trim()) params.set("q", urlQ.trim());
      if (urlTag.trim()) params.set("tag", urlTag.trim());
      params.set("page", String(urlPage));
      params.set("page_size", "10");

      const [artRes, tagRes] = await Promise.all([
        apiClient.get<PaginatedResponse<ArticleSummary>>(`/articles?${params.toString()}`),
        apiClient.get<PaginatedResponse<Tag>>("/tags?page=1&page_size=50"),
      ]);
      setError(null);
      setArticles(artRes.data.data);
      setMeta(artRes.data.meta);
      setTags(tagRes.data.data);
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

        const [artRes, tagRes] = await Promise.all([
          apiClient.get<PaginatedResponse<ArticleSummary>>(`/articles?${params.toString()}`),
          apiClient.get<PaginatedResponse<Tag>>("/tags?page=1&page_size=50"),
        ]);
        if (active) {
          setError(null);
          setArticles(artRes.data.data);
          setMeta(artRes.data.meta);
          setTags(tagRes.data.data);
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
    <>
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => onNavigate(urlQ, "", 1)}
          className={`rounded-full border px-3 py-1 text-xs font-medium ${
            !urlTag
              ? "border-brand-600 bg-brand-600 text-white"
              : "border-slate-300 bg-white text-slate-700"
          }`}
        >
          Tất cả Tag
        </button>
        {tags.map((tag) => (
          <button
            key={tag.id}
            type="button"
            onClick={() => onNavigate(urlQ, urlTag === tag.slug ? "" : tag.slug, 1)}
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
              urlTag === tag.slug
                ? "border-brand-600 bg-brand-600 text-white"
                : "border-slate-300 bg-white text-slate-700 hover:border-brand-500"
            }`}
          >
            <span
              className="h-2 w-2 rounded-full"
              style={{ backgroundColor: urlTag === tag.slug ? "#FFFFFF" : tag.color_hex }}
            />
            {tag.name}
          </button>
        ))}
      </div>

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
    </>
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
