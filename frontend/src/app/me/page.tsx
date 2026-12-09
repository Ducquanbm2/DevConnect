"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Save, ShieldCheck } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import { LoadingSkeleton } from "@/components/StateBlocks";
import type { ApiResponse, User } from "@/types";

function ProfileForm({
  user,
  refreshUser,
}: {
  user: User;
  refreshUser: () => Promise<User | null>;
}) {
  const { showToast } = useToast();
  const [fullName, setFullName] = useState(user.full_name || "");
  const [bio, setBio] = useState(user.bio || "");
  const [avatarUrl, setAvatarUrl] = useState(user.avatar_url || "");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await apiClient.patch<ApiResponse<User>>("/users/me", {
        full_name: fullName.trim() || null,
        bio: bio.trim() || null,
        avatar_url: avatarUrl.trim() || null,
      });
      await refreshUser();
      showToast("Đã cập nhật hồ sơ cá nhân.", "success");
    } catch (err) {
      setError(parseApiError(err).message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-brand-50 p-6">
        <div>
          <h1 className="text-2xl font-bold text-brand-900">Hồ sơ cá nhân</h1>
          <p className="mt-1 text-sm text-slate-600">
            {user.email} · <span className="font-mono">@{user.username}</span> · Vai trò:{" "}
            <span className="font-semibold text-brand-700">{user.role}</span>
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            href="/dashboard/articles"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Bài viết của tôi
          </Link>
          <Link
            href="/me/bookmarks"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Bài đã lưu
          </Link>
          {user.role === "ADMIN" && (
            <Link
              href="/admin/articles"
              className="inline-flex items-center gap-1 rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white"
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              Admin Panel
            </Link>
          )}
        </div>
      </div>

      <form
        onSubmit={handleSave}
        className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6"
      >
        {error && (
          <div
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
          >
            {error}
          </div>
        )}

        <div>
          <label htmlFor="me-fullname" className="block text-sm font-semibold text-brand-900">
            Họ và tên
          </label>
          <input
            id="me-fullname"
            type="text"
            maxLength={120}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
        </div>

        <div>
          <label htmlFor="me-bio" className="block text-sm font-semibold text-brand-900">
            Giới thiệu bản thân
          </label>
          <textarea
            id="me-bio"
            rows={4}
            maxLength={2000}
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
        </div>

        <div>
          <label htmlFor="me-avatar" className="block text-sm font-semibold text-brand-900">
            URL ảnh đại diện (HTTP/HTTPS)
          </label>
          <input
            id="me-avatar"
            type="url"
            maxLength={500}
            value={avatarUrl}
            onChange={(e) => setAvatarUrl(e.target.value)}
            placeholder="https://example.com/avatar.png"
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
        </div>

        <button
          type="submit"
          disabled={saving}
          className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
        >
          <Save className="h-4 w-4" />
          {saving ? "Đang lưu..." : "Lưu thay đổi"}
        </button>
      </form>
    </div>
  );
}

export default function ProfileMePage() {
  const router = useRouter();
  const { user, loading, refreshUser } = useAuth();

  useEffect(() => {
    if (!loading && !user) {
      router.push("/login?next=/me");
    }
  }, [loading, user, router]);

  if (loading || !user) {
    return <LoadingSkeleton rows={2} />;
  }

  return <ProfileForm key={user.id} user={user} refreshUser={refreshUser} />;
}
