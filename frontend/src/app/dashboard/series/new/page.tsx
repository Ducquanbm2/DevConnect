"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/features/auth/AuthContext";
import { SeriesEditorForm } from "@/features/series/SeriesEditorForm";
import { LoadingSkeleton } from "@/components/StateBlocks";

export default function NewSeriesPage() {
  const router = useRouter();
  const { user, loading } = useAuth();

  useEffect(() => {
    if (!loading && !user) {
      router.push("/login?next=/dashboard/series/new");
    }
  }, [loading, user, router]);

  if (loading || !user) return <LoadingSkeleton rows={2} />;
  return <SeriesEditorForm />;
}
