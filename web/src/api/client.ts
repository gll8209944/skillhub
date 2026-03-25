import type {
  PaginatedSkills,
  SearchParams,
  SkillDetail,
  StatsTopResponse,
  StatsTrendsResponse,
  VersionDetailResponse,
  DependencyTreeResponse,
  MarketplaceResponse,
  SkillPackageDownloadResponse,
} from "./types";
import { getAccessToken } from "../auth/oidc-config";

const BASE = "/api/v1";

export class RateLimitError extends Error {
  retryAfterSeconds: number;
  constructor(seconds: number) {
    super(`Rate limited. Retry after ${seconds}s`);
    this.name = "RateLimitError";
    this.retryAfterSeconds = seconds;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = await getAccessToken();
  const headers = new Headers(init?.headers);
  headers.set("Content-Type", "application/json");
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${BASE}${path}`, {
    headers,
    ...init,
  });
  if (res.status === 429) {
    const retryAfter = res.headers.get("Retry-After");
    throw new RateLimitError(retryAfter ? parseInt(retryAfter, 10) : 30);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.error?.message ?? `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export function fetchSkills(params: SearchParams = {}): Promise<PaginatedSkills> {
  const sp = new URLSearchParams();
  if (params.q) sp.set("q", params.q);
  if (params.category) sp.set("category", params.category);
  if (params.tags) sp.set("tags", params.tags);
  if (params.sort) sp.set("sort", params.sort);
  if (params.order) sp.set("order", params.order);
  if (params.page) sp.set("page", String(params.page));
  if (params.size) sp.set("size", String(params.size));
  if (params.owner === "me") sp.set("owner", "me");
  const qs = sp.toString();
  return request<PaginatedSkills>(`/skills${qs ? `?${qs}` : ""}`);
}

export function fetchSkillDetail(name: string): Promise<SkillDetail> {
  return request<SkillDetail>(`/skills/${encodeURIComponent(name)}`);
}

export function fetchStatsTop(limit = 20): Promise<StatsTopResponse> {
  return request<StatsTopResponse>(`/stats/top?limit=${limit}`);
}

export function fetchStatsTrends(days = 30): Promise<StatsTrendsResponse> {
  return request<StatsTrendsResponse>(`/stats/trends?days=${days}`);
}

export function fetchVersionDetail(
  name: string,
  version: string,
): Promise<VersionDetailResponse> {
  return request<VersionDetailResponse>(
    `/skills/${encodeURIComponent(name)}/versions/${encodeURIComponent(version)}`,
  );
}

export function fetchDependencyTree(
  name: string,
  version: string,
): Promise<DependencyTreeResponse> {
  return request<DependencyTreeResponse>(
    `/skills/${encodeURIComponent(name)}/deps?version=${encodeURIComponent(version)}`,
  );
}

export function fetchMarketplaceJson(): Promise<MarketplaceResponse> {
  return request<MarketplaceResponse>("/marketplace.json");
}

/** Returns a short-lived presigned URL; open it in a new tab to save the .tar.gz locally. */
export function fetchSkillPackageDownloadUrl(
  name: string,
  version: string,
): Promise<SkillPackageDownloadResponse> {
  return request<SkillPackageDownloadResponse>(
    `/skills/${encodeURIComponent(name)}/versions/${encodeURIComponent(version)}/download`,
  );
}
