"use client";

import Link from "next/link";

export default function GlobalErrorPage({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto max-w-lg rounded-2xl border border-rose-200 bg-rose-50 px-6 py-12 text-center">
      <h1 className="text-xl font-bold text-rose-900">Đã xảy ra lỗi hệ thống</h1>
      <p className="mt-2 text-sm text-rose-800">{error.message || "Vui lòng thử lại sau."}</p>
      <div className="mt-5 flex justify-center gap-3">
        <button
          type="button"
          onClick={() => reset()}
          className="min-h-[40px] rounded-lg bg-rose-700 px-4 py-2 text-sm font-semibold text-white"
        >
          Thử lại
        </button>
        <Link
          href="/"
          className="inline-flex min-h-[40px] items-center rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700"
        >
          Trang chủ
        </Link>
      </div>
    </div>
  );
}
