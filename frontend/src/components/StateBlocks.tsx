"use client";

import Link from "next/link";
import { AlertTriangle, FileX, Lock, RefreshCw } from "lucide-react";

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-4" aria-busy="true" aria-label="Đang tải dữ liệu">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="animate-pulse rounded-2xl border border-slate-200 bg-white p-5"
        >
          <div className="h-5 w-2/3 rounded bg-slate-200" />
          <div className="mt-3 h-4 w-full rounded bg-slate-100" />
          <div className="mt-2 h-4 w-1/2 rounded bg-slate-100" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  actionLabel,
  actionHref,
  onAction,
}: {
  title: string;
  description: string;
  actionLabel?: string;
  actionHref?: string;
  onAction?: () => void;
}) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-brand-50 px-6 py-10 text-center">
      <FileX className="mx-auto h-10 w-10 text-slate-400" />
      <h3 className="mt-3 text-base font-semibold text-brand-900">{title}</h3>
      <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">{description}</p>
      {actionLabel && actionHref && (
        <Link
          href={actionHref}
          className="mt-4 inline-flex min-h-[40px] items-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
        >
          {actionLabel}
        </Link>
      )}
      {actionLabel && onAction && !actionHref && (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 inline-flex min-h-[40px] items-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}

export function ErrorState({
  title = "Đã xảy ra lỗi khi tải dữ liệu",
  message,
  requestId,
  onRetry,
}: {
  title?: string;
  message: string;
  requestId?: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="rounded-2xl border border-rose-200 bg-rose-50 px-6 py-8 text-center"
    >
      <AlertTriangle className="mx-auto h-9 w-9 text-rose-600" />
      <h3 className="mt-3 text-base font-semibold text-rose-900">{title}</h3>
      <p className="mt-1 text-sm text-rose-800">{message}</p>
      {requestId && (
        <p className="mt-2 font-mono text-xs text-rose-700">Request ID: {requestId}</p>
      )}
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 inline-flex min-h-[40px] items-center gap-1.5 rounded-lg bg-rose-700 px-4 py-2 text-sm font-medium text-white hover:bg-rose-800"
        >
          <RefreshCw className="h-4 w-4" />
          Thử lại
        </button>
      )}
    </div>
  );
}

export function ForbiddenState({
  message = "Bạn không có quyền truy cập khu vực này.",
}: {
  message?: string;
}) {
  return (
    <div className="mx-auto max-w-lg rounded-2xl border border-amber-200 bg-amber-50 px-6 py-10 text-center">
      <Lock className="mx-auto h-10 w-10 text-amber-700" />
      <h1 className="mt-3 text-xl font-bold text-brand-900">403 — Không đủ quyền truy cập</h1>
      <p className="mt-2 text-sm text-slate-700">{message}</p>
      <Link
        href="/"
        className="mt-5 inline-flex min-h-[40px] items-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
      >
        Về trang chủ
      </Link>
    </div>
  );
}
