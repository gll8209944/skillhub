import { useQuery, keepPreviousData } from "@tanstack/react-query";
import {
  fetchSkills,
  fetchSkillDetail,
  fetchStatsTop,
  fetchStatsTrends,
  fetchVersionDetail,
  fetchDependencyTree,
  fetchMarketplaceJson,
} from "../api/client";
import type { SearchParams } from "../api/types";

export function useSkillList(
  params: SearchParams,
  options?: { enabled?: boolean; keepPreviousData?: boolean },
) {
  const usePrev = options?.keepPreviousData !== false;
  return useQuery({
    queryKey: ["skills", params],
    queryFn: () => fetchSkills(params),
    enabled: options?.enabled ?? true,
    placeholderData: usePrev ? keepPreviousData : undefined,
    staleTime: 30_000,
  });
}

export function useSkillDetail(name: string) {
  return useQuery({
    queryKey: ["skill", name],
    queryFn: () => fetchSkillDetail(name),
    enabled: !!name,
    staleTime: 60_000,
  });
}

export function useStatsTop(limit = 20) {
  return useQuery({
    queryKey: ["stats-top", limit],
    queryFn: () => fetchStatsTop(limit),
    staleTime: 60_000,
  });
}

export function useStatsTrends(days = 30) {
  return useQuery({
    queryKey: ["stats-trends", days],
    queryFn: () => fetchStatsTrends(days),
    staleTime: 60_000,
    retry: false,
  });
}

export function useVersionDetail(name: string, version: string) {
  return useQuery({
    queryKey: ["version-detail", name, version],
    queryFn: () => fetchVersionDetail(name, version),
    enabled: !!name && !!version,
    staleTime: 60_000,
  });
}

export function useDependencyTree(name: string, version: string) {
  return useQuery({
    queryKey: ["dep-tree", name, version],
    queryFn: () => fetchDependencyTree(name, version),
    enabled: !!name && !!version,
    staleTime: 60_000,
  });
}

export function useMarketplaceJson() {
  return useQuery({
    queryKey: ["marketplace-json"],
    queryFn: () => fetchMarketplaceJson(),
    staleTime: 120_000,
  });
}
