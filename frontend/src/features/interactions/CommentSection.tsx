"use client";

import React, { useCallback, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { MessageSquare, Reply, Trash2 } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import { Pagination } from "@/components/Pagination";
import type { ApiResponse, CommentItem, PaginatedResponse, PaginationMeta } from "@/types";

export function CommentSection({ articleId }: { articleId: number }) {
  const { user } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const { showToast } = useToast();

  const [comments, setComments] = useState<CommentItem[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);

  const [rootContent, setRootContent] = useState("");
  const [rootError, setRootError] = useState<string | null>(null);
  const [submittingRoot, setSubmittingRoot] = useState(false);

  const [replyTargetId, setReplyTargetId] = useState<number | null>(null);
  const [replyContent, setReplyContent] = useState("");
  const [replyError, setReplyError] = useState<string | null>(null);
  const [submittingReply, setSubmittingReply] = useState(false);

  const loadComments = useCallback(
    async (targetPage: number) => {
      try {
        const res = await apiClient.get<PaginatedResponse<CommentItem>>(
          `/articles/${articleId}/comments?page=${targetPage}&page_size=10`
        );
        setComments(res.data.data);
        setMeta(res.data.meta);
      } catch (err) {
        showToast(parseApiError(err).message, "error");
      } finally {
        setLoading(false);
      }
    },
    [articleId, showToast]
  );

  useEffect(() => {
    let active = true;
    const fetchInitial = async () => {
      try {
        const res = await apiClient.get<PaginatedResponse<CommentItem>>(
          `/articles/${articleId}/comments?page=${page}&page_size=10`
        );
        if (active) {
          setComments(res.data.data);
          setMeta(res.data.meta);
        }
      } catch (err) {
        if (active) showToast(parseApiError(err).message, "error");
      } finally {
        if (active) setLoading(false);
      }
    };
    void fetchInitial();
    return () => {
      active = false;
    };
  }, [articleId, page, showToast]);

  const handleCreateRoot = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      router.push(`/login?next=${encodeURIComponent(pathname || "/")}`);
      return;
    }
    const trimmed = rootContent.trim();
    if (!trimmed) {
      setRootError("Nội dung bình luận không được để trống.");
      return;
    }
    if (trimmed.length > 2000) {
      setRootError("Nội dung bình luận tối đa 2.000 ký tự.");
      return;
    }
    setRootError(null);
    setSubmittingRoot(true);
    try {
      await apiClient.post<ApiResponse<CommentItem>>(`/articles/${articleId}/comments`, {
        content: trimmed,
        parent_id: null,
      });
      setRootContent("");
      showToast("Đã đăng bình luận.", "success");
      await loadComments(page);
    } catch (err) {
      const parsed = parseApiError(err);
      // NFR-09: preserve user text on validation/network error
      setRootError(parsed.message);
    } finally {
      setSubmittingRoot(false);
    }
  };

  const handleCreateReply = async (e: React.FormEvent, parentId: number) => {
    e.preventDefault();
    if (!user) {
      router.push(`/login?next=${encodeURIComponent(pathname || "/")}`);
      return;
    }
    const trimmed = replyContent.trim();
    if (!trimmed) {
      setReplyError("Nội dung trả lời không được để trống.");
      return;
    }
    if (trimmed.length > 2000) {
      setReplyError("Nội dung bình luận tối đa 2.000 ký tự.");
      return;
    }
    setReplyError(null);
    setSubmittingReply(true);
    try {
      await apiClient.post<ApiResponse<CommentItem>>(`/articles/${articleId}/comments`, {
        content: trimmed,
        parent_id: parentId,
      });
      setReplyContent("");
      setReplyTargetId(null);
      showToast("Đã gửi câu trả lời.", "success");
      await loadComments(page);
    } catch (err) {
      const parsed = parseApiError(err);
      setReplyError(parsed.message);
    } finally {
      setSubmittingReply(false);
    }
  };

  const handleDelete = async (commentId: number) => {
    try {
      await apiClient.delete(`/comments/${commentId}`);
      showToast("Đã xóa bình luận.", "success");
      await loadComments(page);
    } catch (err) {
      showToast(parseApiError(err).message, "error");
    }
  };

  const canDelete = (item: CommentItem) =>
    Boolean(user && !item.is_deleted && (user.role === "ADMIN" || item.author?.id === user.id));

  return (
    <section aria-labelledby="comments-heading" className="mt-10 border-t border-slate-200 pt-8">
      <div className="flex items-center gap-2">
        <MessageSquare className="h-5 w-5 text-brand-600" />
        <h2 id="comments-heading" className="text-xl font-bold text-brand-900">
          Thảo luận ({meta.total_items})
        </h2>
      </div>

      {/* Composer */}
      <form onSubmit={handleCreateRoot} className="mt-4 rounded-2xl border border-slate-200 bg-brand-50 p-4">
        <label htmlFor="root-comment-input" className="block text-sm font-semibold text-brand-900">
          Viết bình luận của bạn
        </label>
        <textarea
          id="root-comment-input"
          rows={3}
          value={rootContent}
          onChange={(e) => setRootContent(e.target.value)}
          aria-invalid={Boolean(rootError)}
          aria-describedby={rootError ? "root-comment-error" : undefined}
          placeholder={
            user ? "Chia sẻ góc nhìn kỹ thuật của bạn..." : "Đăng nhập để tham gia thảo luận..."
          }
          className="mt-2 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900"
        />
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs text-slate-500">{rootContent.trim().length} / 2.000 ký tự</span>
          <button
            type="submit"
            disabled={submittingRoot}
            className="min-h-[40px] rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
          >
            {user ? (submittingRoot ? "Đang gửi..." : "Gửi bình luận") : "Đăng nhập để bình luận"}
          </button>
        </div>
        {rootError && (
          <p id="root-comment-error" role="alert" className="mt-2 text-sm text-rose-700">
            {rootError}
          </p>
        )}
      </form>

      {/* Comment list */}
      <div className="mt-6 space-y-4">
        {loading ? (
          <p className="text-sm text-slate-500">Đang tải bình luận...</p>
        ) : comments.length === 0 ? (
          <p className="rounded-xl border border-dashed border-slate-300 px-4 py-6 text-center text-sm text-slate-500">
            Chưa có bình luận nào. Hãy mở đầu cuộc thảo luận!
          </p>
        ) : (
          comments.map((root) => (
            <div key={root.id} className="rounded-2xl border border-slate-200 bg-white p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="text-sm font-semibold text-brand-900">
                    {root.is_deleted
                      ? "Người dùng"
                      : root.author?.full_name || root.author?.username}
                  </span>
                  <span className="ml-2 text-xs text-slate-400">
                    {new Date(root.created_at).toLocaleString("vi-VN")}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {!root.is_deleted && (
                    <button
                      type="button"
                      onClick={() => {
                        if (!user) {
                          router.push(`/login?next=${encodeURIComponent(pathname || "/")}`);
                          return;
                        }
                        setReplyTargetId(replyTargetId === root.id ? null : root.id);
                        setReplyError(null);
                      }}
                      className="inline-flex min-h-[36px] items-center gap-1 rounded-lg px-2.5 text-xs font-medium text-brand-700 hover:bg-brand-50"
                    >
                      <Reply className="h-3.5 w-3.5" />
                      Trả lời
                    </button>
                  )}
                  {canDelete(root) && (
                    <button
                      type="button"
                      onClick={() => void handleDelete(root.id)}
                      className="inline-flex min-h-[36px] items-center gap-1 rounded-lg px-2.5 text-xs font-medium text-rose-700 hover:bg-rose-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Xóa
                    </button>
                  )}
                </div>
              </div>

              <p
                className={`mt-2 whitespace-pre-wrap text-sm ${
                  root.is_deleted ? "italic text-slate-500" : "text-slate-800"
                }`}
              >
                {root.content}
              </p>

              {/* Level-2 reply form */}
              {replyTargetId === root.id && (
                <form
                  onSubmit={(e) => void handleCreateReply(e, root.id)}
                  className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3"
                >
                  <label htmlFor={`reply-input-${root.id}`} className="sr-only">
                    Nội dung trả lời
                  </label>
                  <textarea
                    id={`reply-input-${root.id}`}
                    rows={2}
                    value={replyContent}
                    onChange={(e) => setReplyContent(e.target.value)}
                    placeholder="Nhập câu trả lời..."
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                  {replyError && (
                    <p role="alert" className="mt-1 text-xs text-rose-700">
                      {replyError}
                    </p>
                  )}
                  <div className="mt-2 flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setReplyTargetId(null)}
                      className="rounded-lg px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-200"
                    >
                      Hủy
                    </button>
                    <button
                      type="submit"
                      disabled={submittingReply}
                      className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                    >
                      {submittingReply ? "Đang gửi..." : "Gửi trả lời"}
                    </button>
                  </div>
                </form>
              )}

              {/* Level-2 replies: BR-06 hides Reply button on level 2 */}
              {root.replies.length > 0 && (
                <div className="mt-3 space-y-2.5 border-l-2 border-brand-100 pl-4 sm:pl-8">
                  {root.replies.map((reply) => (
                    <div
                      key={reply.id}
                      className="rounded-xl border border-slate-100 bg-slate-50 p-3"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <span className="text-xs font-semibold text-brand-900">
                            {reply.is_deleted
                              ? "Người dùng"
                              : reply.author?.full_name || reply.author?.username}
                          </span>
                          <span className="ml-2 text-xs text-slate-400">
                            {new Date(reply.created_at).toLocaleString("vi-VN")}
                          </span>
                        </div>
                        {canDelete(reply) && (
                          <button
                            type="button"
                            onClick={() => void handleDelete(reply.id)}
                            className="inline-flex items-center gap-1 rounded px-2 py-1 text-xs text-rose-700 hover:bg-rose-100"
                          >
                            <Trash2 className="h-3 w-3" />
                            Xóa
                          </button>
                        )}
                      </div>
                      <p
                        className={`mt-1 whitespace-pre-wrap text-sm ${
                          reply.is_deleted ? "italic text-slate-500" : "text-slate-800"
                        }`}
                      >
                        {reply.content}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))
        )}
      </div>

      <Pagination meta={meta} onPageChange={(p) => setPage(p)} />
    </section>
  );
}
