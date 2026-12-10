import { API_BASE_URL, TOKEN_STORAGE_KEY } from "@/lib/api";

const MEDIA_PATH_RE =
  /^\/api\/v1\/media\/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/;

/**
 * Resolve controlled media URLs consistently for both same-origin Nginx (/api/v1)
 * and direct local debugging (when NEXT_PUBLIC_API_URL is an absolute URL).
 */
export function resolveMediaUrl(src: string): string {
  const trimmed = src.trim();
  if (!MEDIA_PATH_RE.test(trimmed)) return trimmed;
  if (API_BASE_URL.startsWith("http://") || API_BASE_URL.startsWith("https://")) {
    try {
      const origin = new URL(API_BASE_URL).origin;
      return `${origin}${trimmed}`;
    } catch {
      return trimmed;
    }
  }
  return trimmed;
}

/**
 * Hydrate protected /api/v1/media/{uuid} images inside a DOM container using
 * Authorization Bearer JWT when a user is signed in (needed for Draft/orphan images).
 * Guests keep original relative URL so Published images load via Nginx and Drafts stay 404.
 */
export function hydrateAuthenticatedMediaImages(container: HTMLElement): () => void {
  if (typeof window === "undefined") return () => {};
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  const imgs = Array.from(container.querySelectorAll("img"));

  if (!token) {
    for (const img of imgs) {
      const rawSrc = img.getAttribute("src") || "";
      if (MEDIA_PATH_RE.test(rawSrc)) {
        const resolved = resolveMediaUrl(rawSrc);
        if (resolved !== rawSrc) {
          img.setAttribute("src", resolved);
        }
      }
    }
    return () => {};
  }

  const createdUrls: string[] = [];
  let cancelled = false;

  const hydrate = async () => {
    for (const img of imgs) {
      const storedPath = img.getAttribute("data-media-src");
      const currentAttr = img.getAttribute("src") || "";
      const mediaPath =
        storedPath && MEDIA_PATH_RE.test(storedPath)
          ? storedPath
          : MEDIA_PATH_RE.test(currentAttr)
            ? currentAttr
            : null;
      if (!mediaPath) continue;
      if (currentAttr.startsWith("blob:")) continue;

      img.setAttribute("data-media-src", mediaPath);
      try {
        const res = await fetch(resolveMediaUrl(mediaPath), {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok || cancelled) continue;
        const blob = await res.blob();
        if (cancelled) continue;
        const objectUrl = URL.createObjectURL(blob);
        createdUrls.push(objectUrl);
        img.src = objectUrl;
      } catch {
        // Keep original src if authenticated fetch fails
      }
    }
  };

  void hydrate();

  return () => {
    cancelled = true;
    for (const url of createdUrls) {
      URL.revokeObjectURL(url);
    }
  };
}
