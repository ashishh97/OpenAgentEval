export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string | null;
  is_active: boolean;
  role: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Dataset {
  id: string;
  owner_id: string;
  name: string;
  description: string | null;
  tags: string[];
  metadata: Record<string, unknown>;
  is_public: boolean;
  created_at: string;
  updated_at: string;
  version_count: number;
}

export interface DatasetVersion {
  id: string;
  dataset_id: string;
  version: number;
  description: string | null;
  item_count: number;
  schema: Record<string, unknown>;
  created_at: string;
}

export interface DatasetItem {
  id: string;
  version_id: string;
  index: number;
  input: Record<string, unknown>;
  expected_output: Record<string, unknown> | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface Experiment {
  id: string;
  owner_id: string;
  name: string;
  description: string | null;
  tags: string[];
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  run_count: number;
}

export type RunStatus = "pending" | "running" | "completed" | "failed" | "cancelled";

export interface EvaluationRun {
  id: string;
  experiment_id: string;
  name: string;
  status: RunStatus;
  provider: string;
  model: string;
  evaluators: string[];
  config: Record<string, unknown>;
  total_items: number;
  completed_items: number;
  failed_items: number;
  total_cost_usd: number;
  avg_latency_ms: number | null;
  aggregate_scores: Record<string, number>;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface MetricScore {
  id: string;
  evaluator: string;
  score: number;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface EvaluationResult {
  id: string;
  run_id: string;
  index: number;
  input: Record<string, unknown>;
  expected_output: Record<string, unknown> | null;
  actual_output: Record<string, unknown> | null;
  trace: Array<Record<string, unknown>>;
  tool_calls: Array<Record<string, unknown>>;
  status: string;
  error_message: string | null;
  latency_ms: number | null;
  prompt_tokens: number;
  completion_tokens: number;
  cost_usd: number;
  scores: MetricScore[];
  created_at: string;
}

export interface LeaderboardEntry {
  run_id: string;
  run_name: string;
  model: string;
  provider: string;
  created_at: string;
  scores: Record<string, number>;
  total_cost_usd: number;
  avg_latency_ms: number | null;
}

export interface Prompt {
  id: string;
  owner_id: string;
  name: string;
  description: string | null;
  tags: string[];
  is_public: boolean;
  current_version: number;
  created_at: string;
  updated_at: string;
}

export interface PromptVersion {
  id: string;
  prompt_id: string;
  version: number;
  messages: Array<{ role: string; content: string }>;
  variables: string[];
  prompt_config: Record<string, unknown>;
  commit_message: string | null;
  created_at: string;
}

export interface APIKey {
  id: string;
  name: string;
  key_prefix: string;
  scopes: string[];
  is_active: boolean;
  last_used_at: string | null;
  created_at: string;
}
