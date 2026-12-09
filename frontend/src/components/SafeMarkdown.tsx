"use client";

import React, { useEffect, useMemo, useRef } from "react";
import { TOKEN_STORAGE_KEY } from "@/lib/api";
import { sanitizeHtml } from "@/lib/sanitize";

export function SafeMarkdown({ html }: { html: string }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const safeHtml = useMemo(() => sanitizeHtml(html), [html]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) return;

    const createdUrls: string[] = [];
    let cancelled = false;

    const resolveMediaImages = async () => {
      const imgs = Array.from(container.querySelectorAll("img"));
      for (const img of imgs) {
        const src = img.getAttribute("src") || "";
        if (!src.startsWith("/api/v1/media/")) continue;
        try {
          const res = await fetch(src, {
            headers: { Authorization: `Bearer ${token}` },
          });
          if (!res.ok || cancelled) continue;
          const blob = await res.blob();
          if (cancelled) continue;
          const objectUrl = URL.createObjectURL(blob);
          createdUrls.push(objectUrl);
          img.src = objectUrl;
        } catch {
          // Keep original src if fetch fails
        }
      }
    };

    void resolveMediaImages();

    return () => {
      cancelled = true;
      for (const url of createdUrls) {
        URL.revokeObjectURL(url);
      }
    };
  }, [safeHtml]);

  return (
    <div
      ref={containerRef}
      className="devconnect-prose"
      dangerouslySetInnerHTML={{ __html: safeHtml }}
    />
  );
}
