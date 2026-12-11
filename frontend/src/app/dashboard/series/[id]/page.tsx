"use client";

import { use, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiClient, parseApiError } from "@/lib/api";
import { useAuth } from "@/features/auth/AuthContext";
import { SeriesEditorForm } from "@/features/series/SeriesEditorForm";
import { ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ApiResponse, PaginatedResponse, SeriesOwnerDetail, SeriesSummary } from "@/types";

export default function EditSeriesPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const [series, setSeries] = useState<SeriesOwnerDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);

  const loadSeries = useCallback(async () => {
    try {
      const listRes = await apiClient.get<PaginatedResponse<SeriesSummary>>(
        `/series?scope=mine&id=${encodeURIComponent(id)}&page=1&page_size=1`
      );
      if (listRes.data.data.length === 0) {
        setError({ message: "Không tìm thấy Series hoặc bạn không có quyền chỉnh sửa." });
        return;
      }
      const slug = listRes.data.data[0].slug;
      const detailRes = await apiClient.get<ApiResponse<SeriesOwnerDetail>>(
        `/series/${encodeURIComponent(slug)}`
      );
      setError(null);
      setSeries(detailRes.data.data);
    } catch (err) {
      const parsed = parseApiError(err);
      setError({ message: parsed.message, requestId: parsed.requestId });
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push(`/login?next=${encodeURIComponent(`/dashboard/series/${id}`)}`);
      return;
    }
    if (!user) return;
    let active = true;
    const run = async () => {
      try {
        const listRes = await apiClient.get<PaginatedResponse<SeriesSummary>>(
          `/series?scope=mine&id=${encodeURIComponent(id)}&page=1&page_size=1`
        );
        if (listRes.data.data.length === 0) {
          if (active) setError({ message: "Không tìm thấy Series hoặc bạn không có quyền chỉnh sửa." });
          return;
        }
        const slug = listRes.data.data[0].slug;
        const detailRes = await apiClient.get<ApiResponse<SeriesOwnerDetail>>(
          `/series/${encodeURIComponent(slug)}`
        );
        if (active) {
          setError(null);
          setSeries(detailRes.data.data);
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
  }, [authLoading, user, id, router]);

  if (authLoading || loading) return <LoadingSkeleton rows={3} />;
  if (error || !series) {
    return (
      <ErrorState
        message={error?.message || "Không thể tải Series."}
        requestId={error?.requestId}
        onRetry={() => void loadSeries()}
      />
    );
  }
  return <SeriesEditorForm initialSeries={series} />;
}
