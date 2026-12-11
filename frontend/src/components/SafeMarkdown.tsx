"use client";

import React, { useEffect, useMemo, useRef } from "react";
import "highlight.js/styles/github-dark.css";
import { hydrateAuthenticatedMediaImages } from "@/lib/media";
import { highlightAndSanitizeHtml } from "@/lib/sanitize";

export function SafeMarkdown({ html }: { html: string }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const safeHtml = useMemo(() => highlightAndSanitizeHtml(html), [html]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    return hydrateAuthenticatedMediaImages(container);
  }, [safeHtml]);

  return (
    <div
      ref={containerRef}
      className="devconnect-prose"
      dangerouslySetInnerHTML={{ __html: safeHtml }}
    />
  );
}
