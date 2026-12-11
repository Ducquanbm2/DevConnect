"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Layers, PenSquare, Search, Tag as TagIcon } from "lucide-react";
import { apiClient, parseApiError } from "@/lib/api";
import { ArticleCard } from "@/components/ArticleCard";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ArticleSummary, PaginatedResponse, PaginationMeta, SeriesSummary, Tag } from "@/types";

export default function HomePage() {
  const [articles, setArticles] = useState<ArticleSummary[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [tags, setTags] = useState<Tag[]>([]);
  const [seriesList, setSeriesList] = useState<SeriesSummary[]>([]);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);

  const loadData = useCallback(async (targetPage: number) => {
    try {
      const [artRes, tagRes, serRes] = await Promise.all([
        apiClient.get<PaginatedResponse<ArticleSummary>>(
          `/articles?page=${targetPage}&page_size=10`
        ),
        apiClient.get<PaginatedResponse<Tag>>("/tags?page=1&page_size=20"),
        apiClient.get<PaginatedResponse<SeriesSummary>>("/series?scope=public&page=1&page_size=5"),
      ]);
      setError(null);
      setArticles(artRes.data.data);
      setMeta(artRes.data.meta);
      setTags(tagRes.data.data);
      setSeriesList(serRes.data.data);
    } catch (err) {
      const parsed = parseApiError(err);
      setError({ message: parsed.message, requestId: parsed.requestId });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const [artRes, tagRes, serRes] = await Promise.all([
          apiClient.get<PaginatedResponse<ArticleSummary>>(
            `/articles?page=${page}&page_size=10`
          ),
          apiClient.get<PaginatedResponse<Tag>>("/tags?page=1&page_size=20"),
          apiClient.get<PaginatedResponse<SeriesSummary>>("/series?scope=public&page=1&page_size=5"),
        ]);
        if (active) {
          setError(null);
          setArticles(artRes.data.data);
          setMeta(artRes.data.meta);
          setTags(tagRes.data.data);
          setSeriesList(serRes.data.data);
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
  }, [page]);

  return (
    <div className="space-y-8">
      {/* Hero */}
      <section className="rounded-3xl border border-brand-500/20 bg-gradient-to-br from-brand-50 to-white p-6 sm:p-10">
        <div className="grid gap-6 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-8">
            <span className="inline-block rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold text-brand-700">
              Cộng đồng chia sẻ kiến thức kỹ thuật
            </span>
            <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-brand-900 sm:text-4xl">
              Viết, học và thảo luận bài viết lập trình chuẩn Markdown
            </h1>
            <p className="mt-3 max-w-2xl text-sm text-slate-600 sm:text-base">
              Khám phá bài hướng dẫn có tô màu cú pháp, tổ chức lộ trình học theo Series và trao đổi chuyên sâu cùng cộng đồng kỹ sư Việt Nam.
            </p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link
                href="/search"
                className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
              >
                <Search className="h-4 w-4" />
                Khám phá bài viết
              </Link>
              <Link
                href="/editor/new"
                className="inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-brand-900 hover:bg-slate-50"
              >
                <PenSquare className="h-4 w-4 text-brand-600" />
                Bắt đầu viết bài
              </Link>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 lg:col-span-4">
            <div className="flex items-center gap-2 text-sm font-bold text-brand-900">
              <TagIcon className="h-4 w-4 text-brand-600" />
              Chủ đề phổ biến
            </div>
            <div className="mt-3 flex flex-wrap gap-2 overflow-x-auto pb-1">
              {tags.map((tag) => (
                <Link
                  key={tag.id}
                  href={`/tags/${tag.slug}`}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-slate-200 bg-brand-50 px-3 py-1 text-xs font-medium text-slate-700 hover:border-brand-600 hover:text-brand-700"
                >
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: tag.color_hex }}
                  />
                  {tag.name}
                </Link>
              ))}
              {tags.length === 0 && !loading && (
                <p className="text-xs text-slate-500">Chưa có nhãn nào.</p>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Main Content Grid 8/4 */}
      <div className="grid gap-8 lg:grid-cols-12">
        <section className="lg:col-span-8" aria-labelledby="latest-articles-heading">
          <div className="mb-4 flex items-center justify-between">
            <h2 id="latest-articles-heading" className="text-xl font-bold text-brand-900">
              Bài viết mới nhất
            </h2>
            <Link href="/search" className="text-sm font-medium text-brand-600 hover:underline">
              Tìm kiếm nâng cao →
            </Link>
          </div>

          {loading ? (
            <LoadingSkeleton rows={4} />
          ) : error ? (
            <ErrorState
              message={error.message}
              requestId={error.requestId}
              onRetry={() => void loadData(page)}
            />
          ) : articles.length === 0 ? (
            <EmptyState
              title="Chưa có bài viết công khai"
              description="Hãy trở thành tác giả đầu tiên chia sẻ kiến thức trên DevConnect."
              actionLabel="Viết bài mới"
              actionHref="/editor/new"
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
        </section>

        <aside className="lg:col-span-4" aria-labelledby="featured-series-heading">
          <div className="rounded-2xl border border-slate-200 bg-brand-50 p-5">
            <div className="flex items-center gap-2">
              <Layers className="h-5 w-5 text-brand-600" />
              <h2 id="featured-series-heading" className="text-lg font-bold text-brand-900">
                Series học tập
              </h2>
            </div>

            <div className="mt-4 space-y-3">
              {seriesList.length === 0 ? (
                <p className="text-sm text-slate-500">Chưa có Series công khai nào.</p>
              ) : (
                seriesList.map((s) => (
                  <Link
                    key={s.id}
                    href={`/series/${s.slug}`}
                    className="block rounded-xl border border-slate-200 bg-white p-4 transition hover:border-brand-600"
                  >
                    <h3 className="font-semibold text-brand-900">{s.title}</h3>
                    {s.description && (
                      <p className="mt-1 line-clamp-2 text-xs text-slate-600">{s.description}</p>
                    )}
                    <p className="mt-2 text-xs font-medium text-brand-700">
                      {s.article_count} bài viết · {s.author.full_name || s.author.username}
                    </p>
                  </Link>
                ))
              )}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
