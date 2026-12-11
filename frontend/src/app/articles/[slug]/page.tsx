"use client";

import { use, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ChevronLeft, ChevronRight, Edit3, Layers } from "lucide-react";
import { apiClient, parseApiError } from "@/lib/api";
import { hydrateAuthenticatedMediaImages } from "@/lib/media";
import { isSafeUrl } from "@/lib/sanitize";
import { useAuth } from "@/features/auth/AuthContext";
import { SafeMarkdown } from "@/components/SafeMarkdown";
import { ArticleStatusBadge } from "@/components/ArticleStatusBadge";
import { VoteControl } from "@/features/interactions/VoteControl";
import { BookmarkButton } from "@/features/interactions/BookmarkButton";
import { CommentSection } from "@/features/interactions/CommentSection";
import { ErrorState, LoadingSkeleton } from "@/components/StateBlocks";
import type { ApiResponse, ArticleDetail } from "@/types";

export default function ArticleDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = use(params);
  const { user } = useAuth();
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFoundState, setNotFoundState] = useState(false);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);
  const coverContainerRef = useRef<HTMLDivElement>(null);

  const safeCoverUrl =
    article?.cover_image_url && isSafeUrl(article.cover_image_url, true)
      ? article.cover_image_url.trim()
      : null;

  useEffect(() => {
    const container = coverContainerRef.current;
    if (!container || !safeCoverUrl) return;
    return hydrateAuthenticatedMediaImages(container);
  }, [safeCoverUrl, user?.id]);

  const loadArticle = useCallback(async () => {
    try {
      const res = await apiClient.get<ApiResponse<ArticleDetail>>(
        `/articles/${encodeURIComponent(slug)}`
      );
      setError(null);
      setNotFoundState(false);
      setArticle(res.data.data);
    } catch (err) {
      const parsed = parseApiError(err);
      if (parsed.status === 404) {
        setNotFoundState(true);
      } else {
        setError({ message: parsed.message, requestId: parsed.requestId });
      }
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.get<ApiResponse<ArticleDetail>>(
          `/articles/${encodeURIComponent(slug)}`
        );
        if (active) {
          setError(null);
          setNotFoundState(false);
          setArticle(res.data.data);
        }
      } catch (err) {
        if (active) {
          const parsed = parseApiError(err);
          if (parsed.status === 404) {
            setNotFoundState(true);
          } else {
            setError({ message: parsed.message, requestId: parsed.requestId });
          }
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [slug, user?.id]);

  if (loading) {
    return <LoadingSkeleton rows={4} />;
  }

  if (notFoundState) {
    return (
      <div className="mx-auto max-w-lg rounded-2xl border border-slate-200 bg-brand-50 px-6 py-12 text-center">
        <p className="text-sm font-bold text-brand-600">404</p>
        <h1 className="mt-2 text-xl font-bold text-brand-900">Không tìm thấy bài viết</h1>
        <p className="mt-2 text-sm text-slate-600">
          Bài viết không tồn tại, đang ở trạng thái riêng tư hoặc đã bị gỡ bỏ.
        </p>
        <Link
          href="/"
          className="mt-5 inline-flex min-h-[42px] items-center rounded-lg bg-brand-600 px-5 py-2 text-sm font-semibold text-white"
        >
          Về trang chủ
        </Link>
      </div>
    );
  }

  if (error || !article) {
    return (
      <ErrorState
        message={error?.message || "Không thể tải bài viết."}
        requestId={error?.requestId}
        onRetry={() => void loadArticle()}
      />
    );
  }

  const isOwner = Boolean(user && user.id === article.author.id);
  const isPublic = article.status === "PUBLISHED" && !article.is_hidden;

  return (
    <div className="grid gap-8 lg:grid-cols-12">
      <article className="min-w-0 lg:col-span-8">
        <header className="border-b border-slate-200 pb-6">
          <div className="flex flex-wrap items-center gap-2">
            {(article.status !== "PUBLISHED" || article.is_hidden) && (
              <ArticleStatusBadge status={article.status} isHidden={article.is_hidden} />
            )}
            {article.tags.map((tag) => (
              <Link
                key={tag.id}
                href={`/tags/${tag.slug}`}
                className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-brand-50 px-3 py-0.5 text-xs font-medium text-slate-700 hover:border-brand-600"
              >
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: tag.color_hex }}
                />
                {tag.name}
              </Link>
            ))}
          </div>

          <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-brand-900 sm:text-4xl">
            {article.title || "(Chưa đặt tiêu đề)"}
          </h1>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-sm text-slate-600">
            <div>
              <span className="font-semibold text-brand-900">
                {article.author.full_name || article.author.username}
              </span>
              <span className="mx-2 text-slate-300">·</span>
              <time dateTime={article.published_at || article.created_at}>
                {new Date(article.published_at || article.created_at).toLocaleDateString("vi-VN")}
              </time>
            </div>
            {isOwner && (
              <Link
                href={`/editor/${article.id}`}
                className="inline-flex min-h-[38px] items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Edit3 className="h-3.5 w-3.5" />
                Chỉnh sửa bài
              </Link>
            )}
          </div>
        </header>

        <div className="mt-6">
          {safeCoverUrl && (
            <div ref={coverContainerRef} className="mb-6 overflow-hidden rounded-2xl border border-slate-200 bg-slate-50">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={safeCoverUrl}
                alt={`Ảnh bìa của ${article.title || "bài viết"}`}
                className="max-h-96 w-full object-cover"
              />
            </div>
          )}
          <SafeMarkdown html={article.content_html} />
        </div>

        {/* Series Navigation */}
        {article.series_navigation && (
          <nav
            aria-label="Điều hướng Series"
            className="mt-8 rounded-2xl border border-slate-200 bg-brand-50 p-5"
          >
            <div className="flex items-center gap-2 text-sm font-bold text-brand-900">
              <Layers className="h-4 w-4 text-brand-600" />
              <Link
                href={`/series/${article.series_navigation.series_slug}`}
                className="hover:text-brand-600 hover:underline"
              >
                Series: {article.series_navigation.series_title} (Bài #{article.series_navigation.position})
              </Link>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {article.series_navigation.previous_slug ? (
                <Link
                  href={`/articles/${article.series_navigation.previous_slug}`}
                  className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white p-3 text-sm font-medium text-brand-900 hover:border-brand-600"
                >
                  <ChevronLeft className="h-4 w-4 shrink-0 text-brand-600" />
                  <span className="truncate">
                    Bài trước: {article.series_navigation.previous_title}
                  </span>
                </Link>
              ) : (
                <button
                  type="button"
                  disabled
                  className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-100 p-3 text-sm text-slate-400"
                >
                  <ChevronLeft className="h-4 w-4 shrink-0" />
                  Bài trước (Đầu chuỗi)
                </button>
              )}

              {article.series_navigation.next_slug ? (
                <Link
                  href={`/articles/${article.series_navigation.next_slug}`}
                  className="flex items-center justify-end gap-2 rounded-xl border border-slate-200 bg-white p-3 text-sm font-medium text-brand-900 hover:border-brand-600"
                >
                  <span className="truncate">
                    Bài sau: {article.series_navigation.next_title}
                  </span>
                  <ChevronRight className="h-4 w-4 shrink-0 text-brand-600" />
                </Link>
              ) : (
                <button
                  type="button"
                  disabled
                  className="flex items-center justify-end gap-2 rounded-xl border border-slate-200 bg-slate-100 p-3 text-sm text-slate-400"
                >
                  Bài sau (Cuối chuỗi)
                  <ChevronRight className="h-4 w-4 shrink-0" />
                </button>
              )}
            </div>
          </nav>
        )}

        {/* Interactions */}
        {isPublic && (
          <div className="mt-8 flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 lg:hidden">
            <VoteControl
              key={`m-vote-${article.id}-${user?.id ?? "guest"}`}
              articleId={article.id}
              initialScore={article.vote_score}
              initialUserVote={article.viewer_state?.user_vote ?? 0}
            />
            <BookmarkButton
              key={`m-bm-${article.id}-${user?.id ?? "guest"}`}
              articleId={article.id}
              initialSaved={article.viewer_state?.saved ?? false}
            />
          </div>
        )}

        {isPublic && <CommentSection articleId={article.id} />}
      </article>

      {/* Desktop Sticky Sidebar */}
      <aside className="hidden lg:col-span-4 lg:block">
        <div className="sticky top-24 space-y-4 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500">
            Tương tác bài viết
          </h2>
          {isPublic ? (
            <div className="flex flex-wrap items-center gap-3">
              <VoteControl
                key={`d-vote-${article.id}-${user?.id ?? "guest"}`}
                articleId={article.id}
                initialScore={article.vote_score}
                initialUserVote={article.viewer_state?.user_vote ?? 0}
              />
              <BookmarkButton
                key={`d-bm-${article.id}-${user?.id ?? "guest"}`}
                articleId={article.id}
                initialSaved={article.viewer_state?.saved ?? false}
              />
            </div>
          ) : (
            <p className="text-xs text-slate-500">
              Bài viết đang ở trạng thái riêng tư/bị ẩn; tương tác công khai tạm khóa.
            </p>
          )}
        </div>
      </aside>
    </div>
  );
}
