/**
 * API client for the WSB Tracker backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || '/api';

export interface User {
  id: number;
  reddit_username: string;
  first_seen: string | null;
  last_seen: string | null;
  total_recommendations?: number;
  avg_return_current?: number;
}

export interface UserStats {
  total_recommendations: number;
  avg_return_1mo: number | null;
  avg_return_1yr: number | null;
  avg_return_current: number | null;
  winning_1mo: number;
  winning_1yr: number;
  winning_current: number;
  win_rate_1mo: number | null;
  win_rate_1yr: number | null;
  win_rate_current: number | null;
  first_recommendation: string | null;
  last_recommendation: string | null;
}

export interface UserDetail extends User {
  stats: UserStats | null;
}

export interface Recommendation {
  id: number;
  ticker: string;
  recommended_at: string;
  user_id: number;
  reddit_username: string | null;
  post_id: number;
  post_type: string | null;
  post_title: string | null;
  permalink: string | null;
  price_at_recommendation: number | null;
  price_1mo: number | null;
  price_1yr: number | null;
  price_current: number | null;
  return_1mo: number | null;
  return_1yr: number | null;
  return_current: number | null;
  prices_updated_at: string | null;
}

export interface LeaderboardEntry {
  rank: number;
  user_id: number;
  reddit_username: string;
  total_recommendations: number;
  avg_return_1mo: number | null;
  avg_return_1yr: number | null;
  avg_return_current: number | null;
  winning_current: number;
  win_rate: number | null;
  first_seen: string | null;
  last_seen: string | null;
}

export interface GlobalStats {
  total_users: number;
  total_recommendations: number;
  unique_tickers: number;
  avg_return_1mo: number | null;
  avg_return_1yr: number | null;
  avg_return_current: number | null;
}

export interface TickerStats {
  ticker: string;
  total_mentions: number;
  unique_users: number;
  avg_return_1mo: number | null;
  avg_return_1yr: number | null;
  avg_return_current: number | null;
  first_mention: string | null;
  last_mention: string | null;
}

// API functions

async function fetchAPI<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

// Leaderboard
export async function getLeaderboard(params?: {
  sort_by?: string;
  order?: string;
  min_recommendations?: number;
  limit?: number;
}): Promise<{ entries: LeaderboardEntry[]; total_qualified_users: number }> {
  const searchParams = new URLSearchParams();
  if (params?.sort_by) searchParams.set('sort_by', params.sort_by);
  if (params?.order) searchParams.set('order', params.order);
  if (params?.min_recommendations) searchParams.set('min_recommendations', params.min_recommendations.toString());
  if (params?.limit) searchParams.set('limit', params.limit.toString());

  const query = searchParams.toString();
  return fetchAPI(`/leaderboard${query ? `?${query}` : ''}`);
}

export async function getGlobalStats(): Promise<GlobalStats> {
  return fetchAPI('/stats');
}

// Users
export async function getUsers(params?: {
  sort_by?: string;
  order?: string;
  limit?: number;
  offset?: number;
}): Promise<{ users: User[]; total: number }> {
  const searchParams = new URLSearchParams();
  if (params?.sort_by) searchParams.set('sort_by', params.sort_by);
  if (params?.order) searchParams.set('order', params.order);
  if (params?.limit) searchParams.set('limit', params.limit.toString());
  if (params?.offset) searchParams.set('offset', params.offset.toString());

  const query = searchParams.toString();
  return fetchAPI(`/users${query ? `?${query}` : ''}`);
}

export async function getUser(username: string): Promise<UserDetail> {
  return fetchAPI(`/users/${encodeURIComponent(username)}`);
}

export async function getUserRecommendations(
  username: string,
  params?: {
    sort_by?: string;
    order?: string;
    limit?: number;
    offset?: number;
  }
): Promise<{ recommendations: Recommendation[]; total: number }> {
  const searchParams = new URLSearchParams();
  if (params?.sort_by) searchParams.set('sort_by', params.sort_by);
  if (params?.order) searchParams.set('order', params.order);
  if (params?.limit) searchParams.set('limit', params.limit.toString());
  if (params?.offset) searchParams.set('offset', params.offset.toString());

  const query = searchParams.toString();
  return fetchAPI(`/users/${encodeURIComponent(username)}/recommendations${query ? `?${query}` : ''}`);
}

// Recommendations
export async function getRecommendations(params?: {
  sort_by?: string;
  order?: string;
  ticker?: string;
  user?: string;
  from_date?: string;
  to_date?: string;
  limit?: number;
  offset?: number;
}): Promise<{ recommendations: Recommendation[]; total: number }> {
  const searchParams = new URLSearchParams();
  if (params?.sort_by) searchParams.set('sort_by', params.sort_by);
  if (params?.order) searchParams.set('order', params.order);
  if (params?.ticker) searchParams.set('ticker', params.ticker);
  if (params?.user) searchParams.set('user', params.user);
  if (params?.from_date) searchParams.set('from_date', params.from_date);
  if (params?.to_date) searchParams.set('to_date', params.to_date);
  if (params?.limit) searchParams.set('limit', params.limit.toString());
  if (params?.offset) searchParams.set('offset', params.offset.toString());

  const query = searchParams.toString();
  return fetchAPI(`/recommendations${query ? `?${query}` : ''}`);
}

export async function getTopRecommendations(params?: {
  period?: string;
  limit?: number;
}): Promise<{ recommendations: Recommendation[] }> {
  const searchParams = new URLSearchParams();
  if (params?.period) searchParams.set('period', params.period);
  if (params?.limit) searchParams.set('limit', params.limit.toString());

  const query = searchParams.toString();
  return fetchAPI(`/recommendations/top${query ? `?${query}` : ''}`);
}

// Tickers
export async function getTicker(ticker: string): Promise<{
  stats: TickerStats;
  recent_recommendations: Recommendation[];
}> {
  return fetchAPI(`/tickers/${encodeURIComponent(ticker)}`);
}

export async function getTickers(params?: {
  sort_by?: string;
  order?: string;
  limit?: number;
  offset?: number;
}): Promise<{ tickers: TickerStats[]; total: number }> {
  const searchParams = new URLSearchParams();
  if (params?.sort_by) searchParams.set('sort_by', params.sort_by);
  if (params?.order) searchParams.set('order', params.order);
  if (params?.limit) searchParams.set('limit', params.limit.toString());
  if (params?.offset) searchParams.set('offset', params.offset.toString());

  const query = searchParams.toString();
  return fetchAPI(`/tickers${query ? `?${query}` : ''}`);
}

// Utility functions
export function formatReturn(value: number | null | undefined): string {
  if (value === null || value === undefined) return '-';
  const sign = value >= 0 ? '+' : '';
  return `${sign}${value.toFixed(2)}%`;
}

export function formatPrice(value: number | null | undefined): string {
  if (value === null || value === undefined) return '-';
  return `$${value.toFixed(2)}`;
}

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return '-';
  return value.toLocaleString();
}

export function formatDate(dateString: string | null | undefined): string {
  if (!dateString) return '-';
  return new Date(dateString).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

export function getReturnColor(value: number | null | undefined): string {
  if (value === null || value === undefined) return 'text-gray-500';
  return value >= 0 ? 'text-wsb-green' : 'text-wsb-red';
}
