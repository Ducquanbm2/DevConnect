"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Edit3, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import { ModalDialog } from "@/components/ModalDialog";
import { Pagination } from "@/components/Pagination";
import { EmptyState, ErrorState, ForbiddenState, LoadingSkeleton } from "@/components/StateBlocks";
import type { PaginatedResponse, PaginationMeta, Tag } from "@/types";

export default function AdminTagsPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const { showToast } = useToast();

  const [tags, setTags] = useState<Tag[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; requestId?: string } | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [editingTag, setEditingTag] = useState<Tag | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [colorHex, setColorHex] = useState("#3B82F6");
  const [nameError, setNameError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [deleteState, setDeleteState] = useState<{
    tag: Tag;
    usageCount: number;
    warningMessage?: string;
  } | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadTags = useCallback(async (targetPage: number) => {
    try {
      const res = await apiClient.get<PaginatedResponse<Tag>>(
        `/tags?page=${targetPage}&page_size=10`
      );
      setError(null);
      setTags(res.data.data);
      setMeta(res.data.meta);
    } catch (err) {
      const parsed = parseApiError(err);
      setError({ message: parsed.message, requestId: parsed.requestId });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login?next=/admin/tags");
      return;
    }
    if (!user) return;
    let active = true;
    const run = async () => {
      if (user.role !== "ADMIN") {
        if (active) setLoading(false);
        return;
      }
      try {
        const res = await apiClient.get<PaginatedResponse<Tag>>(
          `/tags?page=${page}&page_size=10`
        );
        if (active) {
          setError(null);
          setTags(res.data.data);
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
  }, [authLoading, user, page, router]);

  if (authLoading || loading) return <LoadingSkeleton rows={4} />;
  if (user && user.role !== "ADMIN") {
    return <ForbiddenState message="Chỉ Quản trị viên (ADMIN) mới được quản lý danh mục Tag." />;
  }
  if (error) {
    return (
      <ErrorState
        message={error.message}
        requestId={error.requestId}
        onRetry={() => void loadTags(page)}
      />
    );
  }

  const openCreateModal = () => {
    setEditingTag(null);
    setName("");
    setDescription("");
    setColorHex("#3B82F6");
    setNameError(null);
    setFormOpen(true);
  };

  const openEditModal = (tag: Tag) => {
    setEditingTag(tag);
    setName(tag.name);
    setDescription(tag.description || "");
    setColorHex(tag.color_hex);
    setNameError(null);
    setFormOpen(true);
  };

  const handleSaveTag = async (e: React.FormEvent) => {
    e.preventDefault();
    setNameError(null);
    if (!name.trim()) {
      setNameError("Tên Tag không được để trống.");
      return;
    }
    setSaving(true);
    try {
      const payload = {
        name: name.trim(),
        description: description.trim() || null,
        color_hex: colorHex,
      };
      if (editingTag) {
        await apiClient.put(`/admin/tags/${editingTag.id}`, payload);
        showToast("Đã cập nhật Tag.", "success");
      } else {
        await apiClient.post("/admin/tags", payload);
        showToast("Đã tạo Tag mới.", "success");
      }
      setFormOpen(false);
      await loadTags(page);
    } catch (err) {
      const parsed = parseApiError(err);
      setNameError(parsed.message);
    } finally {
      setSaving(false);
    }
  };

  const startDeleteFlow = async (tag: Tag) => {
    try {
      await apiClient.delete(`/admin/tags/${tag.id}`);
      await loadTags(page);
    } catch (err) {
      const parsed = parseApiError(err);
      if (parsed.status === 409 && parsed.details && typeof parsed.details === "object") {
        const usage = Number((parsed.details as { usage_count?: number }).usage_count ?? 0);
        setDeleteState({ tag, usageCount: usage });
      } else {
        showToast(parsed.message, "error");
      }
    }
  };

  const confirmDeleteFlow = async () => {
    if (!deleteState) return;
    setDeleting(true);
    try {
      await apiClient.delete(
        `/admin/tags/${deleteState.tag.id}?confirm=true&expected_usage=${deleteState.usageCount}`
      );
      showToast("Đã xóa Tag thành công.", "success");
      setDeleteState(null);
      await loadTags(page);
    } catch (err) {
      const parsed = parseApiError(err);
      if (parsed.status === 409 && parsed.details && typeof parsed.details === "object") {
        const newUsage = Number((parsed.details as { usage_count?: number }).usage_count ?? 0);
        setDeleteState({
          tag: deleteState.tag,
          usageCount: newUsage,
          warningMessage:
            "Số lượng bài viết trong phạm vi kiểm duyệt vừa thay đổi. Vui lòng kiểm tra và xác nhận lại.",
        });
      } else {
        showToast(parsed.message, "error");
      }
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-brand-50 p-5">
        <div>
          <div className="inline-flex items-center gap-1.5 rounded-full bg-brand-600 px-2.5 py-0.5 text-xs font-bold text-white">
            <ShieldCheck className="h-3.5 w-3.5" />
            ADMIN
          </div>
          <h1 className="mt-2 text-2xl font-bold text-brand-900">Quản lý danh mục Tag</h1>
          <p className="text-sm text-slate-600">
            Tên Tag được chuẩn hóa trim() và kiểm tra trùng không phân biệt hoa/thường (BR-10).
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            href="/admin/articles"
            className="inline-flex min-h-[42px] items-center rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Kiểm duyệt bài viết
          </Link>
          <button
            type="button"
            onClick={openCreateModal}
            className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" />
            Tạo Tag
          </button>
        </div>
      </div>

      {tags.length === 0 ? (
        <EmptyState
          title="Chưa có nhãn phân loại nào"
          description="Tạo Tag mới để tác giả phân loại bài viết kỹ thuật."
          actionLabel="+ Tạo Tag"
          onAction={openCreateModal}
        />
      ) : (
        <>
          <div className="space-y-3">
            {tags.map((tag) => (
              <div
                key={tag.id}
                className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-4 sm:flex-row sm:items-center"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span
                      className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-brand-50 px-3 py-1 text-xs font-semibold text-slate-800"
                    >
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: tag.color_hex }}
                      />
                      {tag.name}
                    </span>
                    <span className="font-mono text-xs text-slate-500">/{tag.slug}</span>
                  </div>
                  {tag.description && (
                    <p className="mt-1 text-xs text-slate-600">{tag.description}</p>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => openEditModal(tag)}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    Sửa
                  </button>
                  <button
                    type="button"
                    onClick={() => void startDeleteFlow(tag)}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Xóa
                  </button>
                </div>
              </div>
            ))}
          </div>
          <Pagination meta={meta} onPageChange={(p) => setPage(p)} />
        </>
      )}

      {/* Create / Edit Tag Modal */}
      <ModalDialog
        open={formOpen}
        title={editingTag ? "Cập nhật Tag" : "Tạo Tag mới"}
        onClose={() => setFormOpen(false)}
      >
        <form onSubmit={handleSaveTag} className="space-y-4">
          <div>
            <label htmlFor="tag-name-input" className="block text-sm font-semibold text-brand-900">
              Tên Tag
            </label>
            <input
              id="tag-name-input"
              type="text"
              maxLength={64}
              value={name}
              onChange={(e) => setName(e.target.value)}
              aria-invalid={Boolean(nameError)}
              aria-describedby={nameError ? "tag-name-error" : undefined}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
            {nameError && (
              <p id="tag-name-error" role="alert" className="mt-1 text-xs text-rose-700">
                {nameError}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="tag-desc-input" className="block text-sm font-semibold text-brand-900">
              Mô tả (tùy chọn)
            </label>
            <input
              id="tag-desc-input"
              type="text"
              maxLength={255}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="tag-color-input" className="block text-sm font-semibold text-brand-900">
              Màu hiển thị (#RRGGBB)
            </label>
            <div className="mt-1.5 flex items-center gap-3">
              <input
                id="tag-color-input"
                type="text"
                value={colorHex}
                onChange={(e) => setColorHex(e.target.value)}
                className="w-36 rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm"
              />
              <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-brand-50 px-3 py-1 text-xs font-medium">
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: /^#[0-9A-Fa-f]{6}$/.test(colorHex) ? colorHex : "#3B82F6" }}
                />
                {name || "Xem trước Tag"}
              </span>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setFormOpen(false)}
              className="min-h-[40px] rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={saving}
              className="min-h-[40px] rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white"
            >
              {saving ? "Đang lưu..." : "Lưu Tag"}
            </button>
          </div>
        </form>
      </ModalDialog>

      {/* Two-phase Delete Confirmation Modal */}
      <ModalDialog
        open={Boolean(deleteState)}
        title="Xác nhận xóa Tag"
        onClose={() => setDeleteState(null)}
      >
        <div className="space-y-3">
          <p className="text-sm text-slate-700">
            Tag <strong>{deleteState?.tag.name}</strong> hiện đang gắn với{" "}
            <strong>{deleteState?.usageCount}</strong> bài viết trong phạm vi kiểm duyệt (bài đã xuất bản chưa xóa).
          </p>
          <p className="text-xs text-slate-500">
            Thao tác xóa sẽ gỡ liên kết Tag khỏi các bài viết liên quan nhưng không xóa bài viết.
          </p>
          {deleteState?.warningMessage && (
            <p role="alert" className="rounded-lg bg-amber-50 p-2.5 text-xs text-amber-800">
              {deleteState.warningMessage}
            </p>
          )}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setDeleteState(null)}
              className="min-h-[40px] rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
            >
              Hủy
            </button>
            <button
              type="button"
              disabled={deleting}
              onClick={() => void confirmDeleteFlow()}
              className="min-h-[40px] rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white"
            >
              {deleting ? "Đang xóa..." : "Xác nhận xóa Tag"}
            </button>
          </div>
        </div>
      </ModalDialog>
    </div>
  );
}
