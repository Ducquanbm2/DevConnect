"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Editor } from "@bytemd/react";
import gfm from "@bytemd/plugin-gfm";
import highlight from "@bytemd/plugin-highlight";
import type { Schema } from "hast-util-sanitize";
import "bytemd/dist/index.css";
import "highlight.js/styles/github-dark.css";
import { apiClient, parseApiError } from "@/lib/api";
import { hydrateAuthenticatedMediaImages } from "@/lib/media";
import type { ApiResponse, UploadImageResult } from "@/types";

const ALLOWED_IMAGE_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);
const MAX_IMAGE_BYTES = 5 * 1024 * 1024;

const STRICT_TAG_NAMES = [
  "p",
  "br",
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "strong",
  "em",
  "del",
  "code",
  "pre",
  "blockquote",
  "ul",
  "ol",
  "li",
  "a",
  "img",
  "hr",
  "table",
  "thead",
  "tbody",
  "tr",
  "th",
  "td",
  "span",
  "input",
];

function sanitizeByteMdSchema(schema: Schema): Schema {
  return {
    ...schema,
    strip: ["script", "style", "iframe", "object"],
    clobberPrefix: "devconnect-",
    tagNames: STRICT_TAG_NAMES,
    protocols: {
      href: ["http", "https"],
      src: ["http", "https"],
    },
    attributes: {
      a: ["href", "title"],
      img: ["src", "alt", "title"],
      code: [["className", /^language-/, /^hljs/]],
      pre: [["className", /^language-/, /^hljs/]],
      span: [["className", /^hljs/]],
      th: ["align"],
      td: ["align"],
      input: [["type", "checkbox"], "checked", "disabled"],
      "*": [],
    },
  };
}

interface ByteMdEditorProps {
  value: string;
  onChange: (nextValue: string) => void;
  onImageUploaded?: (imageUrl: string) => void;
  onUploadError?: (message: string | null) => void;
  placeholder?: string;
}

export function ByteMdEditor({
  value,
  onChange,
  onImageUploaded,
  onUploadError,
  placeholder = "# Bắt đầu viết nội dung Markdown tại đây...",
}: ByteMdEditorProps) {
  const rootRef = useRef<HTMLDivElement>(null);
  const [mode, setMode] = useState<"split" | "tab">("split");

  const plugins = useMemo(() => [gfm(), highlight()], []);

  useEffect(() => {
    const syncMode = () => {
      setMode(window.innerWidth >= 1024 ? "split" : "tab");
    };
    syncMode();
    window.addEventListener("resize", syncMode);
    return () => window.removeEventListener("resize", syncMode);
  }, []);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;

    let cleanupImages: (() => void) | null = null;
    const hydratePreview = () => {
      const previewEl = root.querySelector<HTMLElement>(".bytemd-preview");
      if (!previewEl) return;
      cleanupImages?.();
      cleanupImages = hydrateAuthenticatedMediaImages(previewEl);
    };

    hydratePreview();

    const observer = new MutationObserver(() => {
      const previewEl = root.querySelector<HTMLElement>(".bytemd-preview");
      if (!previewEl) return;
      const pendingMediaImgs = previewEl.querySelectorAll(
        'img[src^="/api/v1/media/"]:not([data-media-src])'
      );
      if (pendingMediaImgs.length > 0) {
        hydratePreview();
      }
    });
    observer.observe(root, { childList: true, subtree: true });

    return () => {
      observer.disconnect();
      cleanupImages?.();
    };
  }, [value, mode]);

  const handleUploadImages = useCallback(
    async (files: File[]) => {
      onUploadError?.(null);
      const uploaded: Array<{ url: string; alt: string; title: string }> = [];

      for (const file of files) {
        if (!ALLOWED_IMAGE_TYPES.has(file.type)) {
          onUploadError?.("Chỉ hỗ trợ ảnh định dạng PNG, JPEG hoặc WebP (415).");
          continue;
        }
        if (file.size > MAX_IMAGE_BYTES) {
          onUploadError?.("Kích thước ảnh vượt quá giới hạn 5 MB (413).");
          continue;
        }
        const formData = new FormData();
        formData.append("file", file);
        try {
          const res = await apiClient.post<ApiResponse<UploadImageResult>>(
            "/uploads/images",
            formData,
            { headers: { "Content-Type": "multipart/form-data" } }
          );
          const url = res.data.data.url;
          onImageUploaded?.(url);
          uploaded.push({ url, alt: file.name, title: file.name });
        } catch (err) {
          onUploadError?.(parseApiError(err).message);
        }
      }

      return uploaded;
    },
    [onImageUploaded, onUploadError]
  );

  return (
    <div ref={rootRef} data-testid="bytemd-editor-root" className="devconnect-bytemd-wrapper">
      <Editor
        value={value}
        plugins={plugins}
        mode={mode}
        previewDebounce={100}
        placeholder={placeholder}
        sanitize={sanitizeByteMdSchema}
        uploadImages={handleUploadImages}
        onChange={onChange}
      />
    </div>
  );
}
