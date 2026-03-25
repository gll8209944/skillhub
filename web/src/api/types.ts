export interface SkillSummary {
  name: string;
  namespace: string;
  display_name: string;
  description: string;
  category: string;
  latest_version: string | null;
  download_count: number;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface VersionSummary {
  version: string;
  changelog: string;
  checksum_sha256: string;
  file_size: number;
  published_at: string | null;
}

export interface SkillDetail extends SkillSummary {
  versions: VersionSummary[];
}

export interface PaginatedSkills {
  items: SkillSummary[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface SearchParams {
  q?: string;
  category?: string;
  tags?: string;
  sort?: "downloads" | "updated" | "name" | "relevance";
  order?: "asc" | "desc";
  page?: number;
  size?: number;
  /** SH-20: server resolves from JWT; requires login */
  owner?: "me";
}

export interface StatsTopResponse {
  items: Array<{
    name: string;
    download_count: number;
  }>;
  limit: number;
}

export interface StatsTrendPoint {
  date: string;
  downloads: number;
}

export interface StatsTrendsResponse {
  trends: StatsTrendPoint[];
  days: number;
}

export interface DependencyInfo {
  name: string;
  version_constraint: string;
  optional: boolean;
}

export interface VersionDetailResponse {
  version: string;
  changelog: string;
  checksum_sha256: string;
  s3_key: string;
  file_size: number;
  skill_meta: Record<string, unknown> | null;
  published_at: string | null;
  dependencies: DependencyInfo[];
}

export interface DependencyTreeNode {
  name: string;
  version: string;
  dependencies?: DependencyTreeNode[];
  optional_dependencies?: DependencyTreeNode[];
  cycle?: boolean;
}

export interface DependencyTreeResponse {
  tree: DependencyTreeNode;
}

export interface ReverseDepsResponse {
  skill: string;
  dependents: string[];
}

export interface MarketplaceSkill {
  name: string;
  namespace: string;
  display_name: string;
  description: string;
  category: string;
  latest_version: string | null;
  download_count: number;
  tags: string[];
}

export interface MarketplaceResponse {
  schema_version: string;
  skills: MarketplaceSkill[];
  generated_at: string;
}

/** Presigned URL for raw skill package (.tar.gz) from object storage */
export interface SkillPackageDownloadResponse {
  download_url: string;
}
