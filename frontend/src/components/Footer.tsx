import Link from "next/link";

export function Footer() {
  return (
    <footer className="mt-16 border-t border-slate-200 bg-brand-50 py-8">
      <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-4 px-4 text-sm text-slate-600 sm:flex-row sm:items-center sm:px-6 lg:px-8">
        <div>
          <p className="font-semibold text-brand-900">DevConnect</p>
          <p className="mt-0.5 text-xs text-slate-500">
            Nền tảng chia sẻ bài viết kỹ thuật Markdown, Series học tập và thảo luận chuyên môn.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-4 text-xs">
          <Link href="/" className="hover:text-brand-600">
            Trang chủ
          </Link>
          <Link href="/search" className="hover:text-brand-600">
            Tìm kiếm
          </Link>
          <Link href="/dashboard/articles" className="hover:text-brand-600">
            Quản lý bài viết
          </Link>
        </div>
      </div>
    </footer>
  );
}
