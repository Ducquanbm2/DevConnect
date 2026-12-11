"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Bookmark,
  FileText,
  Layers,
  LogOut,
  Menu,
  PenSquare,
  Search,
  ShieldCheck,
  User as UserIcon,
  X,
} from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";

export function Header() {
  const router = useRouter();
  const { user, logout } = useAuth();
  const [searchQuery, setSearchQuery] = useState("");
  const [mobileSearchOpen, setMobileSearchOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);

  useEffect(() => {
    if (!drawerOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setDrawerOpen(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [drawerOpen]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim();
    setMobileSearchOpen(false);
    setDrawerOpen(false);
    router.push(q ? `/search?q=${encodeURIComponent(q)}&page=1` : "/search");
  };

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-3 px-4 sm:h-16 sm:px-6 lg:px-8">
        <div className="flex items-center gap-6">
          <Link
            href="/"
            className="flex items-center gap-2 text-lg font-extrabold tracking-tight text-brand-900"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">
              DC
            </span>
            <span>DevConnect</span>
          </Link>

          <nav aria-label="Điều hướng chính" className="hidden items-center gap-4 md:flex">
            <Link
              href="/search"
              className="text-sm font-medium text-slate-700 hover:text-brand-600"
            >
              Khám phá
            </Link>
            {user && (
              <>
                <Link
                  href="/dashboard/articles"
                  className="text-sm font-medium text-slate-700 hover:text-brand-600"
                >
                  Bài viết của tôi
                </Link>
                <Link
                  href="/dashboard/series"
                  className="text-sm font-medium text-slate-700 hover:text-brand-600"
                >
                  Series
                </Link>
                <Link
                  href="/me/bookmarks"
                  className="text-sm font-medium text-slate-700 hover:text-brand-600"
                >
                  Đã lưu
                </Link>
              </>
            )}
            {user?.role === "ADMIN" && (
              <Link
                href="/admin/articles"
                className="inline-flex items-center gap-1 rounded-md bg-brand-50 px-2.5 py-1 text-xs font-semibold text-brand-700 ring-1 ring-brand-500/20 hover:bg-brand-100"
              >
                <ShieldCheck className="h-3.5 w-3.5" />
                Admin
              </Link>
            )}
          </nav>
        </div>

        {/* Desktop & Tablet search */}
        <form
          onSubmit={handleSearchSubmit}
          className="hidden max-w-md flex-1 items-center md:flex"
          role="search"
        >
          <label htmlFor="header-search-input" className="sr-only">
            Tìm kiếm bài viết
          </label>
          <div className="relative w-full">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              id="header-search-input"
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Tìm bài viết kỹ thuật..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-600 focus:bg-white"
            />
          </div>
        </form>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            aria-label="Mở thanh tìm kiếm"
            onClick={() => setMobileSearchOpen((v) => !v)}
            className="flex h-10 w-10 items-center justify-center rounded-lg text-slate-600 hover:bg-slate-100 md:hidden"
          >
            <Search className="h-5 w-5" />
          </button>

          {user ? (
            <div className="hidden items-center gap-2 md:flex">
              <Link
                href="/editor/new"
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
              >
                <PenSquare className="h-4 w-4" />
                Viết bài
              </Link>
              <Link
                href="/me"
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-800 hover:bg-slate-50"
              >
                <UserIcon className="h-4 w-4 text-brand-600" />
                <span className="max-w-[120px] truncate">{user.username}</span>
              </Link>
              <button
                type="button"
                aria-label="Đăng xuất"
                onClick={() => {
                  logout();
                  router.push("/");
                }}
                className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100 hover:text-rose-700"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div className="hidden items-center gap-2 md:flex">
              <Link
                href="/login"
                className="inline-flex min-h-[40px] items-center rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Đăng nhập
              </Link>
              <Link
                href="/register"
                className="inline-flex min-h-[40px] items-center rounded-lg bg-brand-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
              >
                Đăng ký
              </Link>
            </div>
          )}

          <button
            type="button"
            aria-label="Mở menu điều hướng"
            aria-expanded={drawerOpen}
            onClick={() => setDrawerOpen(true)}
            className="flex h-10 w-10 items-center justify-center rounded-lg text-slate-700 hover:bg-slate-100 md:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>
        </div>
      </div>

      {/* Mobile Search Bar */}
      {mobileSearchOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-3 md:hidden">
          <form onSubmit={handleSearchSubmit} className="flex gap-2" role="search">
            <label htmlFor="mobile-search-input" className="sr-only">
              Từ khóa tìm kiếm
            </label>
            <input
              id="mobile-search-input"
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Tìm bài viết..."
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="min-h-[40px] rounded-lg bg-brand-600 px-4 text-sm font-semibold text-white"
            >
              Tìm
            </button>
          </form>
        </div>
      )}

      {/* Mobile Drawer */}
      {drawerOpen && (
        <div
          className="fixed inset-0 z-50 bg-slate-900/40 md:hidden"
          onClick={(e) => {
            if (e.target === e.currentTarget) setDrawerOpen(false);
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Menu điều hướng"
            className="ml-auto flex h-full w-72 max-w-[85vw] flex-col bg-white p-5 shadow-xl"
          >
            <div className="mb-4 flex items-center justify-between border-b border-slate-200 pb-3">
              <span className="font-bold text-brand-900">DevConnect</span>
              <button
                type="button"
                aria-label="Đóng menu"
                onClick={() => setDrawerOpen(false)}
                className="flex h-10 w-10 items-center justify-center rounded-lg hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="flex flex-1 flex-col gap-1.5 text-sm font-medium">
              <Link
                href="/"
                onClick={() => setDrawerOpen(false)}
                className="rounded-lg px-3 py-2.5 text-slate-700 hover:bg-slate-50"
              >
                Trang chủ
              </Link>
              <Link
                href="/search"
                onClick={() => setDrawerOpen(false)}
                className="rounded-lg px-3 py-2.5 text-slate-700 hover:bg-slate-50"
              >
                Tìm kiếm bài viết
              </Link>
              {user ? (
                <>
                  <Link
                    href="/editor/new"
                    onClick={() => setDrawerOpen(false)}
                    className="flex items-center gap-2 rounded-lg bg-brand-600 px-3 py-2.5 font-semibold text-white"
                  >
                    <PenSquare className="h-4 w-4" />
                    Viết bài mới
                  </Link>
                  <Link
                    href="/dashboard/articles"
                    onClick={() => setDrawerOpen(false)}
                    className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-slate-700 hover:bg-slate-50"
                  >
                    <FileText className="h-4 w-4" />
                    Bài viết của tôi
                  </Link>
                  <Link
                    href="/dashboard/series"
                    onClick={() => setDrawerOpen(false)}
                    className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-slate-700 hover:bg-slate-50"
                  >
                    <Layers className="h-4 w-4" />
                    Quản lý Series
                  </Link>
                  <Link
                    href="/me/bookmarks"
                    onClick={() => setDrawerOpen(false)}
                    className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-slate-700 hover:bg-slate-50"
                  >
                    <Bookmark className="h-4 w-4" />
                    Bài viết đã lưu
                  </Link>
                  <Link
                    href="/me"
                    onClick={() => setDrawerOpen(false)}
                    className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-slate-700 hover:bg-slate-50"
                  >
                    <UserIcon className="h-4 w-4" />
                    Hồ sơ ({user.username})
                  </Link>
                  {user.role === "ADMIN" && (
                    <>
                      <Link
                        href="/admin/articles"
                        onClick={() => setDrawerOpen(false)}
                        className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-brand-700 hover:bg-brand-50"
                      >
                        <ShieldCheck className="h-4 w-4" />
                        Kiểm duyệt bài viết
                      </Link>
                      <Link
                        href="/admin/tags"
                        onClick={() => setDrawerOpen(false)}
                        className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-brand-700 hover:bg-brand-50"
                      >
                        <ShieldCheck className="h-4 w-4" />
                        Quản lý Tag
                      </Link>
                    </>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      logout();
                      setDrawerOpen(false);
                      router.push("/");
                    }}
                    className="mt-2 flex items-center gap-2 rounded-lg px-3 py-2.5 text-left text-rose-700 hover:bg-rose-50"
                  >
                    <LogOut className="h-4 w-4" />
                    Đăng xuất
                  </button>
                </>
              ) : (
                <div className="mt-3 flex flex-col gap-2">
                  <Link
                    href="/login"
                    onClick={() => setDrawerOpen(false)}
                    className="rounded-lg border border-slate-300 px-3 py-2.5 text-center text-slate-800"
                  >
                    Đăng nhập
                  </Link>
                  <Link
                    href="/register"
                    onClick={() => setDrawerOpen(false)}
                    className="rounded-lg bg-brand-600 px-3 py-2.5 text-center font-semibold text-white"
                  >
                    Đăng ký
                  </Link>
                </div>
              )}
            </nav>
          </div>
        </div>
      )}
    </header>
  );
}
