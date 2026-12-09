"use client";

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiClient, parseApiError } from "@/lib/api";
import { ArticleCard } from "@/components/ArticleCard";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ArticleSummary, PaginatedResponse, PaginationMeta } from "@/types";

export default function TagArticlesPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = use(params);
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

  const loadByTag = useCallback(
    async (targetPage: number) => {
      try {
        const res = await apiClient.get<PaginatedResponse<ArticleSummary>>(
          `/articles?tag=${encodeURIComponent(slug)}&page=${targetPage}&page_size=10`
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
    },
    [slug]
  );

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.get<PaginatedResponse<ArticleSummary>>(
          `/articles?tag=${encodeURIComponent(slug)}&page=${page}&page_size=10`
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
  }, [slug, page]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-brand-50 p-5">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-brand-700">Chủ đề</p>
          <h1 className="mt-1 text-2xl font-bold text-brand-900">Tag: {slug}</h1>
        </div>
        <Link href="/search" className="text-sm font-medium text-brand-600 hover:underline">
          Mở tìm kiếm nâng cao →
        </Link>
      </div>

      {loading ? (
        <LoadingSkeleton rows={3} />
      ) : error ? (
        <ErrorState
          message={error.message}
          requestId={error.requestId}
          onRetry={() => void loadByTag(page)}
        />
      ) : articles.length === 0 ? (
        <EmptyState
          title="Chưa có bài viết cho Tag này"
          description="Hiện chưa có bài viết công khai nào được gắn Tag này."
          actionLabel="Xem tất cả bài viết"
          actionHref="/search"
        />
      ) : (
        <>
          <div className="space-y-4">
            {articles.map((article) => (
              <ArticleCard key={article.id} article={article} />
            ))}
          </div>
          <Pagination meta={meta} onPageChange={(p) => setPage(p)} />
        </>
      )}
    </div>
  );
}
