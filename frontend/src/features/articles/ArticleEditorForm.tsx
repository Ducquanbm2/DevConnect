"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import dynamic from "next/dynamic";
import { useRouter } from "next/navigation";
import { AlertCircle, ImagePlus, Loader2, RefreshCw, Save, Search, Send, X } from "lucide-react";
import { apiClient, parseApiError } from "@/lib/api";
import { useAuth } from "@/features/auth/AuthContext";
import { useToast } from "@/components/ToastContext";
import { ModalDialog } from "@/components/ModalDialog";
import type {
  ApiResponse,
  ArticleDetail,
  PaginatedResponse,
  PaginationMeta,
  Tag,
  UploadImageResult,
} from "@/types";

const ByteMdEditor = dynamic(
  () => import("@/features/articles/ByteMdEditor").then((mod) => mod.ByteMdEditor),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-[460px] items-center justify-center bg-slate-50 text-sm text-slate-500">
        Đang khởi tạo trình soạn thảo ByteMD...
      </div>
    ),
  }
);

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
  const [selectedTags, setSelectedTags] = useState<Tag[]>(initialArticle?.tags ?? []);

  const [availableTags, setAvailableTags] = useState<Tag[]>([]);
  const [tagQuery, setTagQuery] = useState("");
  const [tagMeta, setTagMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 50,
    total_items: 0,
    total_pages: 0,
  });
  const [tagPage, setTagPage] = useState(1);
  const [tagsLoading, setTagsLoading] = useState(true);
  const [tagsLoadingMore, setTagsLoadingMore] = useState(false);
  const [tagsError, setTagsError] = useState<string | null>(null);
  const tagReqSeqRef = useRef(0);

  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [titleError, setTitleError] = useState<string | null>(null);
  const [contentError, setContentError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [leaveModalOpen, setLeaveModalOpen] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const titleInputRef = useRef<HTMLInputElement>(null);

  const fetchTags = useCallback(async (q: string, page: number, append: boolean) => {
    const seq = ++tagReqSeqRef.current;
    if (append) {
      setTagsLoadingMore(true);
    } else {
      setTagsLoading(true);
    }
    setTagsError(null);
    try {
      const params = new URLSearchParams({
        page: String(page),
        page_size: "50",
      });
      if (q.trim()) params.set("q", q.trim());
      const res = await apiClient.get<PaginatedResponse<Tag>>(`/tags?${params.toString()}`);
      if (seq !== tagReqSeqRef.current) return;
      const incoming = res.data.data;
      setAvailableTags((prev) => {
        if (!append) return incoming;
        const seen = new Set(prev.map((t) => t.id));
        return [...prev, ...incoming.filter((t) => !seen.has(t.id))];
      });
      setTagMeta(res.data.meta);
      setTagPage(page);
    } catch (err) {
      if (seq !== tagReqSeqRef.current) return;
      setTagsError(parseApiError(err).message);
    } finally {
      if (seq === tagReqSeqRef.current) {
        setTagsLoading(false);
        setTagsLoadingMore(false);
      }
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchTags(tagQuery, 1, false);
    }, tagQuery ? 200 : 0);
    return () => window.clearTimeout(timer);
  }, [tagQuery, fetchTags]);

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

  const selectedTagIds = selectedTags.map((t) => t.id);
  const selectedIdSet = new Set(selectedTagIds);
  const hasMoreTags = tagPage < tagMeta.total_pages;

  const toggleTag = (tag: Tag) => {
    setDirty(true);
    setSelectedTags((prev) => {
      if (prev.some((t) => t.id === tag.id)) {
        return prev.filter((t) => t.id !== tag.id);
      }
      if (prev.length >= 5) {
        showToast("Mỗi bài viết chỉ được gắn tối đa 5 Tag (BR-04).", "error");
        return prev;
      }
      return [...prev, tag];
    });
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
      setContentMarkdown((prev) => {
        if (!prev) return `![${file.name}](${imageUrl})\n`;
        const sep = prev.endsWith("\n\n") ? "" : prev.endsWith("\n") ? "\n" : "\n\n";
        return `${prev}${sep}![${file.name}](${imageUrl})\n`;
      });
      setDirty(true);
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
            Soạn thảo với ByteMD (GFM, live preview, syntax highlighting) và tải ảnh an toàn tối đa 5 MB.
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

        {/* Tag Multi-Select (BR-04 max 5, searchable & paginated > 50 tags) */}
        <div className="space-y-3 md:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="text-sm font-semibold text-brand-900">
                Chọn Tag ({selectedTags.length}/5)
              </span>
              <span className="ml-2 text-xs text-slate-500">
                Tối đa 5 Tag mỗi bài viết
                {tagMeta.total_items > 0 && ` · Đang hiển thị ${availableTags.length}/${tagMeta.total_items}`}
              </span>
            </div>
            <div className="relative w-full sm:w-64">
              <label htmlFor="editor-tag-search" className="sr-only">
                Tìm kiếm Tag
              </label>
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                id="editor-tag-search"
                type="search"
                value={tagQuery}
                onChange={(e) => setTagQuery(e.target.value)}
                placeholder="Tìm Tag để gắn..."
                className="w-full rounded-lg border border-slate-300 bg-slate-50 py-1.5 pl-8 pr-3 text-xs text-slate-900 focus:border-brand-600 focus:bg-white"
              />
            </div>
          </div>

          {/* Always preserve & show selected tags */}
          {selectedTags.length > 0 && (
            <div
              data-testid="selected-tags-summary"
              className="flex flex-wrap items-center gap-1.5 rounded-xl border border-brand-200 bg-brand-50/70 p-2.5"
            >
              <span className="mr-1 text-xs font-semibold text-brand-900">Đã chọn:</span>
              {selectedTags.map((tag) => (
                <button
                  key={`selected-${tag.id}`}
                  type="button"
                  onClick={() => toggleTag(tag)}
                  aria-label={`Bỏ chọn Tag ${tag.name}`}
                  className="inline-flex items-center gap-1 rounded-full bg-brand-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-brand-700"
                >
                  {tag.name}
                  <X className="h-3 w-3" />
                </button>
              ))}
            </div>
          )}

          {tagsError && (
            <div
              role="alert"
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800"
            >
              <span>Không tải được danh sách Tag: {tagsError}</span>
              <button
                type="button"
                onClick={() =>
                  void fetchTags(
                    tagQuery,
                    tagPage > 1 && availableTags.length > 0 ? tagPage : 1,
                    tagPage > 1 && availableTags.length > 0
                  )
                }
                className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1 font-semibold text-rose-800 hover:bg-rose-100"
              >
                <RefreshCw className="h-3 w-3" />
                Thử lại
              </button>
            </div>
          )}

          {tagsLoading ? (
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Đang tải danh sách Tag...
            </div>
          ) : availableTags.length === 0 && !tagsError ? (
            <p className="text-xs text-slate-500">Không tìm thấy Tag phù hợp.</p>
          ) : (
            <div className="flex flex-wrap items-center gap-2">
              {availableTags.map((tag) => {
                const selected = selectedIdSet.has(tag.id);
                const disabled = !selected && selectedTags.length >= 5;
                return (
                  <button
                    key={tag.id}
                    type="button"
                    disabled={disabled}
                    aria-pressed={selected}
                    onClick={() => toggleTag(tag)}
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

              {hasMoreTags && (
                <button
                  type="button"
                  disabled={tagsLoadingMore}
                  onClick={() => void fetchTags(tagQuery, tagPage + 1, true)}
                  className="inline-flex min-h-[36px] items-center gap-1 rounded-full border border-brand-500/50 bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700 hover:bg-brand-100 disabled:opacity-60"
                >
                  {tagsLoadingMore ? (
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
          )}
        </div>
      </div>

      {/* ByteMD Editor + Upload Bar */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-brand-50 px-4 py-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-brand-900">
              Nội dung Markdown (ByteMD + GFM + Syntax Highlighting)
            </span>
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
          <span className="text-xs text-slate-500">Hỗ trợ PNG/JPEG/WebP ≤ 5 MB</span>
        </div>

        {uploadError && (
          <div role="alert" className="border-b border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-800">
            {uploadError}
          </div>
        )}

        <ByteMdEditor
          value={contentMarkdown}
          onChange={(nextVal) => {
            setContentMarkdown(nextVal);
            setDirty(true);
            if (contentError && nextVal.trim()) setContentError(null);
          }}
          onImageUploaded={(url) => {
            if (!coverImageUrl.trim()) setCoverImageUrl(url);
            setDirty(true);
          }}
          onUploadError={(msg) => setUploadError(msg)}
        />

        {contentError && (
          <p id="article-content-error" role="alert" className="border-t border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-700">
            {contentError}
          </p>
        )}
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
