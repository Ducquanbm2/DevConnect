import { CheckCircle2, EyeOff, FileEdit } from "lucide-react";
import type { ArticleStatus } from "@/types";

export function ArticleStatusBadge({
  status,
  isHidden,
}: {
  status: ArticleStatus;
  isHidden?: boolean;
}) {
  if (isHidden) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-800">
        <EyeOff className="h-3.5 w-3.5" />
        Đã ẩn
      </span>
    );
  }
  if (status === "DRAFT") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800">
        <FileEdit className="h-3.5 w-3.5" />
        Bản nháp
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-800">
      <CheckCircle2 className="h-3.5 w-3.5" />
      Đã xuất bản
    </span>
  );
}
