import Link from "next/link";

export default function NotFoundPage() {
  return (
    <div className="mx-auto max-w-lg rounded-2xl border border-slate-200 bg-brand-50 px-6 py-12 text-center">
      <p className="text-sm font-bold text-brand-600">404</p>
      <h1 className="mt-2 text-2xl font-bold text-brand-900">Không tìm thấy trang hoặc nội dung</h1>
      <p className="mt-2 text-sm text-slate-600">
        Tài nguyên bạn truy cập không tồn tại, đang ở trạng thái riêng tư hoặc đã bị gỡ bỏ.
      </p>
      <Link
        href="/"
        className="mt-6 inline-flex min-h-[42px] items-center rounded-lg bg-brand-600 px-5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
      >
        Về trang chủ
      </Link>
    </div>
  );
}
