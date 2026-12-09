"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Code, Eye, ImagePlus, Save, Send, AlertCircle } from "lucide-react";
import { apiClient, parseApiError } from "@/lib/api";
import { renderMarkdownPreview } from "@/lib/sanitize";
import { useAuth } from "@/features/auth/AuthContext";
import { useToast } from "@/components/ToastContext";
import { SafeMarkdown } from "@/components/SafeMarkdown";
import { ModalDialog } from "@/components/ModalDialog";
import type { ApiResponse, ArticleDetail, PaginatedResponse, Tag, UploadImageResult } from "@/types";

interface ArticleEditorFormProps {
  initialArticle?: ArticleDetail | null;
}

const ALLOWED_IMAGE_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);
const MAX_IMAGE_BYTES = 5 * 1024 * 1024;

export function ArticleEditorForm({ initialArticle }: ArticleEditorFormProps) {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const { showToast } = useToast();

  const [title, setTitle] = useState(initialArticle?.title ?? "");
  const [summary, setSummary] = useState(initialArticle?.summary ?? "");
  const [coverImageUrl, setCoverImageUrl] = useState(initialArticle?.cover_image_url ?? "");
  const [contentMarkdown, setContentMarkdown] = useState(
    initialArticle?.content_markdown ?? ""
  );
  const [selectedTagIds, setSelectedTagIds] = useState<number[]>(
    initialArticle?.tags.map((t) => t.id) ?? []
  );

  const [availableTags, setAvailableTags] = useState<Tag[]>([]);
  const [mobileTab, setMobileTab] = useState<"write" | "preview">("write");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [titleError, setTitleError] = useState<string | null>(null);
  const [contentError, setContentError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [leaveModalOpen, setLeaveModalOpen] = useState(false);

  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const titleInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let active = true;
    const loadTags = async () => {
      try {
        const res = await apiClient.get<PaginatedResponse<Tag>>("/tags?page=1&page_size=50");
        if (active) setAvailableTags(res.data.data);
      } catch {
        // Keep empty list on failure
      }
    };
    void loadTags();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const onBeforeUnload = (e: BeforeUnloadEvent) => {
      if (!dirty) return;
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [dirty]);

  if (!authLoading && !user) {
    return (
      <div className="mx-auto max-w-xl rounded-2xl border border-slate-200 bg-white p-8 text-center">
        <h1 className="text-xl font-bold text-brand-900">Yêu cầu đăng nhập</h1>
        <p className="mt-2 text-sm text-slate-600">
          Vui lòng đăng nhập để sử dụng trình soạn thảo bài viết.
        </p>
        <button
          type="button"
          onClick={() =>
            router.push(
              `/login?next=${encodeURIComponent(
                initialArticle ? `/editor/${initialArticle.id}` : "/editor/new"
              )}`
            )
          }
          className="mt-4 min-h-[42px] rounded-lg bg-brand-600 px-5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
        >
          Đến trang đăng nhập
        </button>
      </div>
    );
  }

  const toggleTag = (tagId: number) => {
    setDirty(true);
    setSelectedTagIds((prev) => {
      if (prev.includes(tagId)) {
        return prev.filter((id) => id !== tagId);
      }
      if (prev.length >= 5) {
        showToast("Mỗi bài viết chỉ được gắn tối đa 5 Tag (BR-04).", "error");
        return prev;
      }
      return [...prev, tagId];
    });
  };

  const insertAtCursor = (snippet: string) => {
    const el = textareaRef.current;
    if (!el) {
      setContentMarkdown((prev) => prev + snippet);
      setDirty(true);
      return;
    }
    const start = el.selectionStart ?? contentMarkdown.length;
    const end = el.selectionEnd ?? contentMarkdown.length;
    const next = contentMarkdown.slice(0, start) + snippet + contentMarkdown.slice(end);
    setContentMarkdown(next);
    setDirty(true);
    window.setTimeout(() => {
      el.focus();
      el.setSelectionRange(start + snippet.length, start + snippet.length);
    }, 0);
  };

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;

    setUploadError(null);
    if (!ALLOWED_IMAGE_TYPES.has(file.type)) {
      setUploadError("Chỉ hỗ trợ ảnh định dạng PNG, JPEG hoặc WebP (415).");
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      setUploadError("Kích thước ảnh vượt quá giới hạn 5 MB (413).");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);
    setUploading(true);
    try {
      const res = await apiClient.post<ApiResponse<UploadImageResult>>(
        "/uploads/images",
        formData,
        {
          headers: { "Content-Type": "multipart/form-data" },
        }
      );
      const imageUrl = res.data.data.url;
      insertAtCursor(`\n![${file.name}](${imageUrl})\n`);
      if (!coverImageUrl.trim()) {
        setCoverImageUrl(imageUrl);
      }
      showToast("Đã tải ảnh lên và chèn vào bài viết.", "success");
    } catch (err) {
      const parsed = parseApiError(err);
      setUploadError(parsed.message);
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (targetStatus: "DRAFT" | "PUBLISHED") => {
    setFormError(null);
    setTitleError(null);
    setContentError(null);

    if (targetStatus === "PUBLISHED") {
      if (!title.trim()) {
        setTitleError("Bài viết xuất bản phải có tiêu đề.");
        titleInputRef.current?.focus();
        return;
      }
      if (!contentMarkdown.trim()) {
        setContentError("Bài viết xuất bản phải có nội dung Markdown.");
        textareaRef.current?.focus();
        return;
      }
    }

    setSaving(true);
    try {
      const payload = {
        title: title.trim(),
        summary: summary.trim() || null,
        cover_image_url: coverImageUrl.trim() || null,
        content_markdown: contentMarkdown,
        status: targetStatus,
        tag_ids: selectedTagIds,
      };
      const res = initialArticle
        ? await apiClient.put<ApiResponse<ArticleDetail>>(
            `/articles/${initialArticle.id}`,
            payload
          )
        : await apiClient.post<ApiResponse<ArticleDetail>>("/articles", payload);

      setDirty(false);
      const savedArticle = res.data.data;
      if (targetStatus === "PUBLISHED") {
        showToast("Đã xuất bản bài viết thành công!", "success");
        router.push(`/articles/${savedArticle.slug}`);
      } else {
        showToast("Đã lưu bản nháp thành công.", "success");
        router.push("/dashboard/articles");
      }
    } catch (err) {
      const parsed = parseApiError(err);
      // Keep client content intact on 401 or network errors
      if (parsed.status === 401) {
        setFormError(
          "Phiên đăng nhập đã hết hạn. Nội dung của bạn vẫn được giữ trên màn hình, vui lòng đăng nhập lại."
        );
      } else {
        setFormError(parsed.message);
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-brand-900">
            {initialArticle ? "Chỉnh sửa bài viết" : "Viết bài kỹ thuật mới"}
          </h1>
          <p className="text-sm text-slate-600">
            Hỗ trợ GFM Markdown, syntax highlighting và tải ảnh an toàn tối đa 5 MB.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            if (dirty) setLeaveModalOpen(true);
            else router.push("/dashboard/articles");
          }}
          className="min-h-[40px] rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          Quay lại Dashboard
        </button>
      </div>

      {formError && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{formError}</span>
        </div>
      )}

      {/* Metadata fields */}
      <div className="grid gap-4 rounded-2xl border border-slate-200 bg-white p-5 md:grid-cols-2">
        <div className="md:col-span-2">
          <label htmlFor="article-title-input" className="block text-sm font-semibold text-brand-900">
            Tiêu đề bài viết
          </label>
          <input
            ref={titleInputRef}
            id="article-title-input"
            type="text"
            value={title}
            maxLength={255}
            aria-invalid={Boolean(titleError)}
            aria-describedby={titleError ? "article-title-error" : undefined}
            onChange={(e) => {
              setTitle(e.target.value);
              setDirty(true);
            }}
            placeholder="Ví dụ: Kiến trúc 3 tầng chuẩn mực với FastAPI và PostgreSQL"
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900"
          />
          {titleError && (
            <p id="article-title-error" role="alert" className="mt-1 text-xs text-rose-700">
              {titleError}
            </p>
          )}
        </div>

        <div>
          <label htmlFor="article-summary-input" className="block text-sm font-semibold text-brand-900">
            Tóm tắt ngắn (tùy chọn)
          </label>
          <input
            id="article-summary-input"
            type="text"
            value={summary}
            maxLength={500}
            onChange={(e) => {
              setSummary(e.target.value);
              setDirty(true);
            }}
            placeholder="Mô tả ngắn gọn nội dung chính..."
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900"
          />
        </div>

        <div>
          <label htmlFor="article-cover-input" className="block text-sm font-semibold text-brand-900">
            URL ảnh bìa (tùy chọn)
          </label>
          <input
            id="article-cover-input"
            type="text"
            value={coverImageUrl}
            maxLength={500}
            onChange={(e) => {
              setCoverImageUrl(e.target.value);
              setDirty(true);
            }}
            placeholder="https://... hoặc /api/v1/media/..."
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900"
          />
        </div>

        {/* Tag Multi-Select (BR-04 max 5) */}
        <div className="md:col-span-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-brand-900">
              Chọn Tag ({selectedTagIds.length}/5)
            </span>
            <span className="text-xs text-slate-500">Tối đa 5 Tag mỗi bài viết</span>
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {availableTags.map((tag) => {
              const selected = selectedTagIds.includes(tag.id);
              const disabled = !selected && selectedTagIds.length >= 5;
              return (
                <button
                  key={tag.id}
                  type="button"
                  disabled={disabled}
                  aria-pressed={selected}
                  onClick={() => toggleTag(tag.id)}
                  className={`inline-flex min-h-[36px] items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition ${
                    selected
                      ? "border-brand-600 bg-brand-600 text-white"
                      : "border-slate-300 bg-white text-slate-700 hover:border-brand-500 disabled:cursor-not-allowed disabled:opacity-45"
                  }`}
                >
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: selected ? "#FFFFFF" : tag.color_hex }}
                  />
                  {tag.name}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Markdown Editor Toolbar + Split / Tabbed Pane */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-brand-50 px-4 py-2.5">
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => insertAtCursor("\n## Tiêu đề mục\n")}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              H2
            </button>
            <button
              type="button"
              onClick={() => insertAtCursor("**chữ đậm**")}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-bold text-slate-700 hover:bg-slate-50"
            >
              B
            </button>
            <button
              type="button"
              onClick={() => insertAtCursor("\n```python\nprint('DevConnect')\n```\n")}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <Code className="h-3.5 w-3.5" />
              Code
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={(e) => void handleImageUpload(e)}
              className="hidden"
            />
            <button
              type="button"
              disabled={uploading}
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-500/40 bg-white px-3 py-1.5 text-xs font-semibold text-brand-700 hover:bg-brand-50 disabled:opacity-60"
            >
              <ImagePlus className="h-3.5 w-3.5" />
              {uploading ? "Đang tải ảnh..." : "Tải ảnh lên"}
            </button>
          </div>

          <div className="flex items-center gap-1 lg:hidden">
            <button
              type="button"
              onClick={() => setMobileTab("write")}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                mobileTab === "write" ? "bg-brand-600 text-white" : "text-slate-600"
              }`}
            >
              Viết
            </button>
            <button
              type="button"
              onClick={() => setMobileTab("preview")}
              className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                mobileTab === "preview" ? "bg-brand-600 text-white" : "text-slate-600"
              }`}
            >
              <Eye className="h-3.5 w-3.5" />
              Xem trước
            </button>
          </div>
        </div>

        {uploadError && (
          <div role="alert" className="border-b border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-800">
            {uploadError}
          </div>
        )}

        <div className="grid lg:grid-cols-2 lg:divide-x lg:divide-slate-200">
          <div className={`${mobileTab === "write" ? "block" : "hidden lg:block"} p-4`}>
            <label htmlFor="article-content-input" className="sr-only">
              Nội dung Markdown
            </label>
            <textarea
              ref={textareaRef}
              id="article-content-input"
              rows={18}
              value={contentMarkdown}
              aria-invalid={Boolean(contentError)}
              aria-describedby={contentError ? "article-content-error" : undefined}
              onChange={(e) => {
                setContentMarkdown(e.target.value);
                setDirty(true);
              }}
              placeholder="# Bắt đầu viết nội dung Markdown tại đây..."
              className="w-full resize-y rounded-xl border border-slate-200 p-3 font-mono text-sm text-slate-900"
            />
            {contentError && (
              <p id="article-content-error" role="alert" className="mt-1.5 text-xs text-rose-700">
                {contentError}
              </p>
            )}
          </div>

          <div
            data-testid="editor-preview"
            className={`${mobileTab === "preview" ? "block" : "hidden lg:block"} max-h-[540px] overflow-y-auto bg-slate-50/50 p-5`}
          >
            <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
              Xem trước trực tiếp
            </p>
            {contentMarkdown.trim() ? (
              <SafeMarkdown html={renderMarkdownPreview(contentMarkdown)} />
            ) : (
              <p className="text-sm italic text-slate-400">
                Nội dung xem trước sẽ hiển thị tại đây...
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Sticky action bar */}
      <div className="sticky bottom-0 z-30 flex flex-wrap items-center justify-end gap-3 rounded-2xl border border-slate-200 bg-white/95 p-4 shadow-sm backdrop-blur">
        <button
          type="button"
          disabled={saving}
          onClick={() => void handleSubmit("DRAFT")}
          className="inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-60"
        >
          <Save className="h-4 w-4" />
          Lưu nháp
        </button>
        <button
          type="button"
          disabled={saving}
          onClick={() => void handleSubmit("PUBLISHED")}
          className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-brand-600 px-5 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
        >
          <Send className="h-4 w-4" />
          Xuất bản
        </button>
      </div>

      <ModalDialog
        open={leaveModalOpen}
        title="Rời trình soạn thảo?"
        onClose={() => setLeaveModalOpen(false)}
      >
        <p className="text-sm text-slate-600">
          Bạn có thay đổi chưa lưu. Nếu rời trang bây giờ, các chỉnh sửa vừa nhập sẽ bị mất.
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={() => setLeaveModalOpen(false)}
            className="min-h-[40px] rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
          >
            Ở lại soạn tiếp
          </button>
          <button
            type="button"
            onClick={() => {
              setDirty(false);
              setLeaveModalOpen(false);
              router.push("/dashboard/articles");
            }}
            className="min-h-[40px] rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white"
          >
            Rời trang
          </button>
        </div>
      </ModalDialog>
    </div>
  );
}
