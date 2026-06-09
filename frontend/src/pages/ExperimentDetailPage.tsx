import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, BarChart3, Play, RefreshCw } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { experimentsApi } from "@/api/experiments";
import { datasetsApi } from "@/api/datasets";
import { Button } from "@/components/ui/button";
import { formatDate, formatCost, formatLatency, statusColor, scoreBg } from "@/lib/utils";
import type { EvaluationRun } from "@/types";

const runSchema = z.object({
  name: z.string().min(1),
  provider: z.string().min(1),
  model: z.string().min(1),
  evaluators: z.string(),
  dataset_version_id: z.string().optional(),
  api_key: z.string().optional(),
});
type RunForm = z.infer<typeof runSchema>;

const PROVIDERS = ["openai", "anthropic", "gemini"];
const EVALUATORS = ["exact_match", "semantic_similarity", "llm_judge", "hallucination", "toxicity"];

function RunCard({ run, experimentId }: { run: EvaluationRun; experimentId: string }) {
  const [expanded, setExpanded] = useState(false);
  const { data: results } = useQuery({
    queryKey: ["results", run.id],
    queryFn: () => experimentsApi.listResults(experimentId, run.id),
    enabled: expanded && run.status === "completed",
  });

  const scoreEntries = Object.entries(run.aggregate_scores);

  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <div
        className="flex items-center justify-between px-6 py-4 cursor-pointer hover:bg-accent/30 transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-4">
          <div>
            <p className="font-medium text-sm">{run.name}</p>
            <p className="text-xs text-muted-foreground">
              {run.model} · {run.provider} · {formatDate(run.created_at)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-6 text-sm">
          <span className={`font-medium ${statusColor(run.status)}`}>
            {run.status}
          </span>
          <span className="text-muted-foreground">{run.completed_items}/{run.total_items}</span>
          <span className="text-muted-foreground">{formatCost(run.total_cost_usd)}</span>
          <span className="text-muted-foreground">{formatLatency(run.avg_latency_ms)}</span>
        </div>
      </div>

      {/* Score badges */}
      {scoreEntries.length > 0 && (
        <div className="px-6 pb-3 flex gap-2 flex-wrap">
          {scoreEntries.map(([name, score]) => (
            <span key={name} className={`text-xs px-2 py-0.5 rounded-full border ${scoreBg(score)}`}>
              {name}: {(score * 100).toFixed(1)}%
            </span>
          ))}
        </div>
      )}

      {/* Results table */}
      {expanded && results && (
        <div className="border-t border-border overflow-auto max-h-96">
          <table className="w-full text-sm">
            <thead className="bg-muted/30 sticky top-0">
              <tr>
                <th className="text-left px-4 py-2 font-medium">#</th>
                <th className="text-left px-4 py-2 font-medium">Status</th>
                <th className="text-left px-4 py-2 font-medium">Latency</th>
                <th className="text-left px-4 py-2 font-medium">Cost</th>
                <th className="text-left px-4 py-2 font-medium">Scores</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {results.map((r) => (
                <tr key={r.id} className="hover:bg-accent/30 transition-colors">
                  <td className="px-4 py-2 text-muted-foreground font-mono">{r.index}</td>
                  <td className="px-4 py-2">
                    <span className={statusColor(r.status)}>{r.status}</span>
                  </td>
                  <td className="px-4 py-2 font-mono">{formatLatency(r.latency_ms)}</td>
                  <td className="px-4 py-2 font-mono">{formatCost(r.cost_usd)}</td>
                  <td className="px-4 py-2">
                    <div className="flex gap-1.5 flex-wrap">
                      {r.scores.map((s) => (
                        <span key={s.id} className={`text-xs px-1.5 py-0.5 rounded border ${scoreBg(s.score)}`}>
                          {s.evaluator}: {(s.score * 100).toFixed(0)}%
                        </span>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function ExperimentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [showRunForm, setShowRunForm] = useState(false);

  const { data: experiment, isLoading } = useQuery({
    queryKey: ["experiment", id],
    queryFn: () => experimentsApi.get(id!),
  });
  const { data: runs = [] } = useQuery({
    queryKey: ["runs", id],
    queryFn: () => experimentsApi.listRuns(id!),
    refetchInterval: (data) =>
      (data ?? []).some((r) => r.status === "running" || r.status === "pending") ? 3000 : false,
  });
  const { data: datasets = [] } = useQuery({ queryKey: ["datasets"], queryFn: () => datasetsApi.list() });
  const { data: versions = [] } = useQuery({
    queryKey: ["versions", datasets[0]?.id],
    queryFn: () => (datasets[0]?.id ? datasetsApi.listVersions(datasets[0].id) : Promise.resolve([])),
    enabled: datasets.length > 0,
  });
  const { data: leaderboard = [] } = useQuery({
    queryKey: ["leaderboard", id],
    queryFn: () => experimentsApi.leaderboard(id!),
  });

  const createRun = useMutation({
    mutationFn: (payload: RunForm) => experimentsApi.createRun(id!, {
      name: payload.name,
      provider: payload.provider,
      model: payload.model,
      evaluators: payload.evaluators.split(",").map((e) => e.trim()).filter(Boolean),
      dataset_version_id: payload.dataset_version_id || undefined,
      config: payload.api_key ? { api_key: payload.api_key } : {},
    }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["runs", id] }); setShowRunForm(false); },
  });

  const { register, handleSubmit, formState: { errors } } = useForm<RunForm>({ resolver: zodResolver(runSchema) });

  if (isLoading) return <div className="text-center py-12 text-muted-foreground">Loading…</div>;
  if (!experiment) return <div className="text-center py-12 text-muted-foreground">Experiment not found</div>;

  // Build chart data from leaderboard
  const allEvaluators = [...new Set(leaderboard.flatMap((e) => Object.keys(e.scores)))];
  const chartData = leaderboard.map((e) => ({
    name: e.model,
    ...Object.fromEntries(allEvaluators.map((ev) => [ev, (e.scores[ev] ?? 0) * 100])),
  }));

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/experiments" className="text-muted-foreground hover:text-foreground transition-colors">
          <ArrowLeft className="w-5 h-5" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold">{experiment.name}</h1>
          {experiment.description && <p className="text-muted-foreground mt-0.5">{experiment.description}</p>}
        </div>
      </div>

      {/* Leaderboard chart */}
      {chartData.length > 1 && (
        <div className="rounded-xl border border-border bg-card p-6">
          <h2 className="font-semibold mb-4 flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-primary" />
            Score Comparison
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                <XAxis dataKey="name" className="text-xs" />
                <YAxis domain={[0, 100]} className="text-xs" />
                <Tooltip formatter={(v: number) => `${v.toFixed(1)}%`} />
                {allEvaluators.map((ev, i) => (
                  <Bar key={ev} dataKey={ev} fill={`hsl(${(i * 60) % 360}, 70%, 50%)`} radius={[4, 4, 0, 0]} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Create run form */}
      <div className="flex items-center justify-between">
        <h2 className="font-semibold">Evaluation Runs</h2>
        <Button onClick={() => setShowRunForm(true)}>
          <Play className="w-4 h-4 mr-2" />
          New Run
        </Button>
      </div>

      {showRunForm && (
        <div className="rounded-xl border border-border bg-card p-6 space-y-4">
          <h3 className="font-semibold">Configure Evaluation Run</h3>
          <form onSubmit={handleSubmit((d) => createRun.mutate(d))} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Run Name *</label>
              <input {...register("name")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" placeholder="e.g. GPT-4o baseline" />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Provider *</label>
              <select {...register("provider")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring">
                {PROVIDERS.map((p) => <option key={p} value={p}>{p}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Model *</label>
              <input {...register("model")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" placeholder="e.g. gpt-4o" />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Evaluators (comma-separated)</label>
              <input {...register("evaluators")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" placeholder="exact_match,semantic_similarity" defaultValue="exact_match" />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Dataset Version (optional)</label>
              <select {...register("dataset_version_id")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring">
                <option value="">— Inline items only —</option>
                {versions.map((v) => <option key={v.id} value={v.id}>v{v.version} ({v.item_count} items)</option>)}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">API Key (optional)</label>
              <input {...register("api_key")} type="password" className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" placeholder="sk-..." />
            </div>
            <div className="sm:col-span-2 flex gap-3">
              <Button type="submit" disabled={createRun.isPending}>
                {createRun.isPending ? "Launching…" : "Launch Run"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setShowRunForm(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      )}

      {/* Runs list */}
      <div className="space-y-4">
        {runs.length === 0 ? (
          <div className="rounded-xl border border-dashed border-border p-12 text-center">
            <Play className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
            <p className="text-muted-foreground text-sm">No runs yet. Launch your first evaluation.</p>
          </div>
        ) : (
          runs.map((run) => <RunCard key={run.id} run={run} experimentId={id!} />)
        )}
      </div>
    </div>
  );
}
