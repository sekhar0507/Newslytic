const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem("token");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers });
  if (res.status === 401) { localStorage.removeItem("token"); window.location.href = "/login"; }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API error");
  }
  return res.json() as Promise<T>;
}

export const authApi = {
  register: (data: any) => apiFetch("/user/register", { method: "POST", body: JSON.stringify(data) }),
  login: (email: string, password: string) =>
    apiFetch<{ access_token: string }>("/user/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  loginWithOtp: (email: string, password: string, otpTicket: string) =>
    apiFetch<{ access_token: string }>("/user/login", { method: "POST", body: JSON.stringify({ email, password, otp_ticket: otpTicket }) }),
  me: () => apiFetch<User>("/user/me"),
  updatePreferences: (data: any) => apiFetch<User>("/user/preferences", { method: "POST", body: JSON.stringify(data) }),
  sendOtp: (email: string) => apiFetch<{ message: string; expires_in_seconds: number }>("/user/send-otp", { method: "POST", body: JSON.stringify({ email }) }),
  verifyOtp: (email: string, otpCode: string) =>
    apiFetch<{ verified: boolean; otp_ticket: string }>("/user/verify-otp", { method: "POST", body: JSON.stringify({ email, otp_code: otpCode }) }),
  checkUsername: (username: string) => apiFetch<{ available: boolean }>(`/user/check-username?username=${encodeURIComponent(username)}`),
  changePassword: (oldPassword: string, newPassword: string) =>
    apiFetch<{ message: string }>("/user/change-password", { method: "POST", body: JSON.stringify({ old_password: oldPassword, new_password: newPassword }) }),
};

export const newsApi = {
  getFeed: (userId: string, limit = 20, language = "en") => apiFetch<FeedItem[]>(`/news/feed/${userId}?limit=${limit}&language=${language}`),
  getLocalFeed: (userId: string, limit = 20, language = "en") => apiFetch<FeedItem[]>(`/news/local/${userId}?limit=${limit}&language=${language}`),
  getArticle: (articleId: string, language = "en") => apiFetch<Article>(`/news/${articleId}?language=${language}`),
  translate: (articleId: string, targetLanguage: string) =>
    apiFetch<{ translated_summary: string }>("/news/translate", {
      method: "POST", body: JSON.stringify({ article_id: articleId, target_language: targetLanguage }),
    }),
};

export const audioApi = {
  generate: (articleId: string, language = "en") =>
    apiFetch<{ audio_id: string; audio_url: string }>("/audio/generate", {
      method: "POST", body: JSON.stringify({ article_id: articleId, language }),
    }),
  getUrl: (audioId: string) => `${BASE_URL}/audio/${audioId}`,
};

export interface User {
  user_id: string;
  name: string;
  username?: string;
  email: string;
  preferred_categories: string[];
  preferred_language: string;
  state?: string;
  city?: string;
  location_state?: string;
  location_country?: string;
}

export interface Article {
  article_id: string;
  title: string;
  summary: string;
  category: string;
  source: string;
  url: string;
  content?: string;
  image_url?: string;
  published_date: string;
  audio_available: boolean;
  region?: string;
}

export interface FeedItem {
  feed_id: string;
  article: Article;
  relevance_score: number;
}

export const INDIAN_STATES = [
  "Tamil Nadu", "Maharashtra", "Delhi", "Karnataka", "Kerala",
  "Andhra Pradesh", "Telangana", "Gujarat", "Rajasthan", "Uttar Pradesh",
  "West Bengal", "Punjab", "Madhya Pradesh", "Bihar", "Odisha", "Other"
];

export const SUPPORTED_LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "Hindi" },
  { code: "ta", label: "Tamil" },
  { code: "te", label: "Telugu" },
  { code: "kn", label: "Kannada" },
  { code: "ml", label: "Malayalam" },
  { code: "bn", label: "Bengali" },
  { code: "mr", label: "Marathi" },
  { code: "gu", label: "Gujarati" },
  { code: "pa", label: "Punjabi" },
  { code: "ur", label: "Urdu" },
];
