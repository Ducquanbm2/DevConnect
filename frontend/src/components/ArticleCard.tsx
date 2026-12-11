import Link from "next/link";
import { ThumbsUp } from "lucide-react";
import type { ArticleSummary } from "@/types";

export function ArticleCard({ article }: { article: ArticleSummary }) {
  const dateLabel = article.published_at || article.created_at;
  const formattedDate = new Date(dateLabel).toLocaleDateString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 transition hover:border-brand-500/50 hover:shadow-sm">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
          <span className="font-medium text-slate-700">
            {article.author.full_name || article.author.username}
          </span>
          <time dateTime={dateLabel}>{formattedDate}</time>
        </div>

        <Link href={`/articles/${article.slug}`} className="mt-2 block group">
          <h3 className="text-lg font-bold text-brand-900 group-hover:text-brand-600">
            {article.title}
          </h3>
        </Link>

        {article.summary && (
          <p className="mt-2 line-clamp-2 text-sm text-slate-600">{article.summary}</p>
        )}
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
        <div className="flex flex-wrap gap-1.5">
          {article.tags.map((tag) => (
            <Link
              key={tag.id}
              href={`/tags/${tag.slug}`}
              className="rounded-full border border-slate-200 bg-brand-50 px-2.5 py-0.5 text-xs font-medium text-slate-700 hover:border-brand-500 hover:text-brand-700"
            >
              <span
                className="mr-1.5 inline-block h-2 w-2 rounded-full"
                style={{ backgroundColor: tag.color_hex }}
              />
              {tag.name}
            </Link>
          ))}
        </div>

        <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600">
          <ThumbsUp className="h-3.5 w-3.5 text-brand-600" />
          {article.vote_score}
        </span>
      </div>
    </article>
  );
}
