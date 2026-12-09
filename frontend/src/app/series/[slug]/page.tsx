"use client";

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Layers } from "lucide-react";
import { apiClient, parseApiError } from "@/lib/api";
import { ArticleCard } from "@/components/ArticleCard";
import { ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ApiResponse, SeriesPublicDetail } from "@/types";

export default function PublicSeriesDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = use(params);
  const [series, setSeries] = useState<SeriesPublicDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);

  const loadSeries = useCallback(async () => {
    try {
      const res = await apiClient.get<ApiResponse<SeriesPublicDetail>>(
        `/series/${encodeURIComponent(slug)}`
      );
      setError(null);
      setNotFound(false);
      setSeries(res.data.data);
    } catch (err) {
      const parsed = parseApiError(err);
      if (parsed.status === 404) setNotFound(true);
      else setError({ message: parsed.message, requestId: parsed.requestId });
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.get<ApiResponse<SeriesPublicDetail>>(
          `/series/${encodeURIComponent(slug)}`
        );
        if (active) {
          setError(null);
          setNotFound(false);
          setSeries(res.data.data);
        }
      } catch (err) {
        if (active) {
          const parsed = parseApiError(err);
          if (parsed.status === 404) setNotFound(true);
          else setError({ message: parsed.message, requestId: parsed.requestId });
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [slug]);

  if (loading) return <LoadingSkeleton rows={3} />;

  if (notFound) {
    return (
      <div className="mx-auto max-w-lg rounded-2xl border border-slate-200 bg-brand-50 px-6 py-12 text-center">
        <p className="text-sm font-bold text-brand-600">404</p>
        <h1 className="mt-2 text-xl font-bold text-brand-900">Không tìm thấy Series</h1>
        <Link
          href="/"
          className="mt-5 inline-flex min-h-[42px] items-center rounded-lg bg-brand-600 px-5 py-2 text-sm font-semibold text-white"
        >
          Về trang chủ
        </Link>
      </div>
    );
  }

  if (error || !series) {
    return (
      <ErrorState
        message={error?.message || "Không thể tải Series."}
        requestId={error?.requestId}
        onRetry={() => void loadSeries()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-brand-50 p-6">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-brand-700">
          <Layers className="h-4 w-4" />
          Series học tập · {series.articles.length} bài công khai
        </div>
        <h1 className="mt-2 text-2xl font-extrabold text-brand-900 sm:text-3xl">{series.title}</h1>
        {series.description && <p className="mt-2 text-sm text-slate-600">{series.description}</p>}
        <p className="mt-3 text-xs text-slate-500">
          Tác giả: <span className="font-semibold text-slate-700">{series.author.full_name || series.author.username}</span>
        </p>
      </div>

      <div className="space-y-4">
        {series.articles.map((article, idx) => (
          <div key={article.id} className="flex items-start gap-3">
            <span className="mt-5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-600 text-sm font-bold text-white">
              {idx + 1}
            </span>
            <div className="min-w-0 flex-1">
              <ArticleCard article={article} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
