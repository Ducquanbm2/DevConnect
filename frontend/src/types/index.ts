export type UserRole = "USER" | "ADMIN";
export type ArticleStatus = "DRAFT" | "PUBLISHED";

export interface User {
  id: number;
  email: string;
  username: string;
  full_name?: string | null;
  bio?: string | null;
  avatar_url?: string | null;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface AuthorSummary {
  id: number;
  username: string;
  full_name?: string | null;
  avatar_url?: string | null;
}

export interface Tag {
  id: number;
  name: string;
  normalized_name: string;
  slug: string;
  color_hex: string;
  description?: string | null;
  created_at: string;
}

export interface ArticleSeriesNav {
  series_id: number;
  series_title: string;
  series_slug: string;
  position: number;
  previous_slug?: string | null;
  previous_title?: string | null;
  next_slug?: string | null;
  next_title?: string | null;
}

export interface ArticleSummary {
  id: number;
  title: string;
  slug: string;
  summary?: string | null;
  cover_image_url?: string | null;
  status: ArticleStatus;
  is_hidden: boolean;
  view_count: number;
  vote_score: number;
  published_at?: string | null;
  created_at: string;
  updated_at: string;
  author: AuthorSummary;
  tags: Tag[];
}

export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface ArticleDetail extends ArticleSummary {
  content_markdown: string;
  content_html: string;
  viewer_state: { user_vote: -1 | 0 | 1; saved: boolean } | null;
  deleted_at?: string | null;
  series_navigation?: ArticleSeriesNav | null;
}

export interface SeriesSummary {
  id: number;
  title: string;
  slug: string;
  description?: string | null;
  author: AuthorSummary;
  article_count: number;
  created_at: string;
  updated_at: string;
}

export interface SeriesNavigationItem {
  article_id: number;
  position: number;
  previous_slug?: string | null;
  next_slug?: string | null;
}

export interface SeriesPublicDetail extends SeriesSummary {
  articles: ArticleSummary[];
  navigation: SeriesNavigationItem[];
}

export interface SeriesOwnerMember {
  article_id: number;
  position: number;
  state: "PUBLISHED" | "DRAFT" | "HIDDEN" | "DELETED";
  article: ArticleSummary | null;
}

export interface SeriesOwnerDetail extends SeriesPublicDetail {
  article_ids: number[];
  memberships: SeriesOwnerMember[];
}

export interface CommentItem {
  id: number;
  article_id: number;
  parent_id: number | null;
  content: string;
  is_deleted: boolean;
  author: AuthorSummary | null;
  created_at: string;
  updated_at: string;
  replies: CommentItem[];
}

export interface BookmarkListItem {
  id: number;
  article_id: number;
  created_at: string;
  article: ArticleSummary | null;
}

export interface UploadImageResult {
  id: string;
  url: string;
  mime_type: "image/png" | "image/jpeg" | "image/webp";
  size_bytes: number;
  width: number;
  height: number;
}

export interface ModerationResult {
  id: number;
  status: ArticleStatus;
  is_hidden: boolean;
  deleted_at?: string | null;
  updated_at: string;
}

export interface ApiResponse<T> {
  success: boolean;
  message?: string;
  data: T;
}

export interface PaginatedResponse<T> {
  success: boolean;
  data: T[];
  meta: PaginationMeta;
}

export interface ApiErrorResponse {
  success: false;
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}
