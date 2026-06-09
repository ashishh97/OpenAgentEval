import { useQuery } from "@tanstack/react-query";
import { BarChart3, Database, FlaskConical, MessageSquare, TrendingUp, Zap } from "lucide-react";
import { Link } from "react-router-dom";
import { experimentsApi } from "@/api/experiments";
import { datasetsApi } from "@/api/datasets";
import { formatDate, formatCost, statusColor } from "@/lib/utils";
import { useAuthStore } from "@/store/auth";

function StatCard({ label, value, icon: Icon, href }: {
  label: string; value: string | number; icon: React.ElementType; href: string;
}) {
  return (
    <Link to={href} className="block rounded-xl border border-border bg-card p-6 hover:border-primary/50 transition-colors">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm text-muted-foreground">{label}</span>
        <Icon className="w-4 h-4 text-muted-foreground" />
      </div>
      <p className="text-3xl font-bold">{value}</p>
    </Link>
  );
}

export function DashboardPage() {
  const { user } = useAuthStore();
  const { data: experiments = [] } = useQuery({ queryKey: ["experiments"], queryFn: experimentsApi.list });
  const { data: datasets = [] } = useQuery({ queryKey: ["datasets"], queryFn: () => datasetsApi.list() });

  const recentRuns = experiments
    .flatMap((e) => [] as { experiment: string; id: string; name: string; status: string; created_at: string; total_cost_usd: number; aggregate_scores: Record<string, number> }[])
    .slice(0, 5);

  const totalCost = 0;
  const totalRuns = experiments.reduce((sum, e) => sum + (e.run_count || 0), 0);

  return (
    <div className="max-w-7xl mx-auto space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold">Welcome back, {user?.username}!</h1>
        <p className="text-muted-foreground mt-1">Here's an overview of your evaluation activity.</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Experiments" value={experiments.length} icon={FlaskConical} href="/experiments" />
        <StatCard label="Datasets" value={datasets.length} icon={Database} href="/datasets" />
        <StatCard label="Total Runs" value={totalRuns} icon={TrendingUp} href="/experiments" />
        <StatCard label="Total Cost" value={formatCost(totalCost)} icon={Zap} href="/experiments" />
      </div>

      {/* Recent experiments */}
      <div className="rounded-xl border border-border bg-card">
        <div className="flex items-center justify-between px-6 py-4 border-b border-border">
          <h2 className="font-semibold flex items-center gap-2">
            <FlaskConical className="w-4 h-4 text-primary" />
            Recent Experiments
          </h2>
          <Link to="/experiments" className="text-sm text-primary hover:underline">View all</Link>
        </div>
        <div className="divide-y divide-border">
          {experiments.slice(0, 5).map((exp) => (
            <Link
              key={exp.id}
              to={`/experiments/${exp.id}`}
              className="flex items-center justify-between px-6 py-4 hover:bg-accent/50 transition-colors"
            >
              <div>
                <p className="font-medium text-sm">{exp.name}</p>
                <p className="text-xs text-muted-foreground">{formatDate(exp.created_at)}</p>
              </div>
              <div className="text-right">
                <p className="text-sm font-medium">{exp.run_count} runs</p>
                {exp.description && (
                  <p className="text-xs text-muted-foreground truncate max-w-[200px]">{exp.description}</p>
                )}
              </div>
            </Link>
          ))}
          {experiments.length === 0 && (
            <div className="px-6 py-12 text-center">
              <FlaskConical className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
              <p className="text-muted-foreground text-sm">No experiments yet.</p>
              <Link to="/experiments" className="text-primary text-sm hover:underline mt-2 block">
                Create your first experiment →
              </Link>
            </div>
          )}
        </div>
      </div>

      {/* Quick links */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {[
          { to: "/experiments", icon: FlaskConical, title: "New Experiment", desc: "Run model evaluations" },
          { to: "/datasets", icon: Database, title: "Upload Dataset", desc: "Import JSONL evaluation data" },
          { to: "/prompts", icon: MessageSquare, title: "Create Prompt", desc: "Version your prompts" },
        ].map(({ to, icon: Icon, title, desc }) => (
          <Link key={to} to={to} className="rounded-xl border border-dashed border-border p-6 text-center hover:border-primary/50 hover:bg-accent/30 transition-colors group">
            <Icon className="w-8 h-8 text-muted-foreground group-hover:text-primary mx-auto mb-3 transition-colors" />
            <p className="font-medium text-sm">{title}</p>
            <p className="text-xs text-muted-foreground mt-1">{desc}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
