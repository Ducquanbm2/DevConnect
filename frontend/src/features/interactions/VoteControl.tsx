"use client";

import { useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { ArrowBigDown, ArrowBigUp } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient, parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";
import type { ApiResponse } from "@/types";

interface VoteControlProps {
  articleId: number;
  initialScore: number;
  initialUserVote: -1 | 0 | 1;
}

export function VoteControl({
  articleId,
  initialScore,
  initialUserVote,
}: VoteControlProps) {
  const { user } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const { showToast } = useToast();
  const [score, setScore] = useState(initialScore);
  const [userVote, setUserVote] = useState<-1 | 0 | 1>(initialUserVote);
  const [submitting, setSubmitting] = useState(false);

  const handleVote = async (target: -1 | 1) => {
    if (!user) {
      router.push(`/login?next=${encodeURIComponent(pathname || "/")}`);
      return;
    }
    if (submitting) return;

    // ADR D01-07: clicking active button sends value=0 to cancel
    const payloadValue: -1 | 0 | 1 = userVote === target ? 0 : target;
    setSubmitting(true);
    try {
      const res = await apiClient.post<
        ApiResponse<{ article_id: number; user_vote: -1 | 0 | 1; vote_score: number }>
      >(`/articles/${articleId}/vote`, { value: payloadValue });
      setUserVote(res.data.data.user_vote);
      setScore(res.data.data.vote_score);
    } catch (err) {
      showToast(parseApiError(err).message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white p-1">
      <button
        type="button"
        disabled={submitting}
        aria-label="Upvote bài viết"
        aria-pressed={userVote === 1}
        onClick={() => void handleVote(1)}
        className={`inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-lg px-2.5 text-sm font-semibold transition ${
          userVote === 1
            ? "bg-brand-600 text-white"
            : "text-slate-700 hover:bg-slate-100"
        } disabled:opacity-60`}
      >
        <ArrowBigUp className="h-5 w-5" />
      </button>

      <span
        data-testid="vote-score"
        className="min-w-[2.25rem] text-center text-sm font-bold text-brand-900"
      >
        {score}
      </span>

      <button
        type="button"
        disabled={submitting}
        aria-label="Downvote bài viết"
        aria-pressed={userVote === -1}
        onClick={() => void handleVote(-1)}
        className={`inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-lg px-2.5 text-sm font-semibold transition ${
          userVote === -1
            ? "bg-rose-600 text-white"
            : "text-slate-700 hover:bg-slate-100"
        } disabled:opacity-60`}
      >
        <ArrowBigDown className="h-5 w-5" />
      </button>
    </div>
  );
}
