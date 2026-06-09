import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { FlaskConical, Plus, Trash2 } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { experimentsApi } from "@/api/experiments";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/utils";

const schema = z.object({
  name: z.string().min(1),
  description: z.string().optional(),
});
type FormData = z.infer<typeof schema>;

export function ExperimentsPage() {
  const qc = useQueryClient();
  const [creating, setCreating] = useState(false);

  const { data: experiments = [], isLoading } = useQuery({
    queryKey: ["experiments"],
    queryFn: experimentsApi.list,
  });

  const createMutation = useMutation({
    mutationFn: experimentsApi.create,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["experiments"] }); setCreating(false); },
  });

  const deleteMutation = useMutation({
    mutationFn: experimentsApi.delete,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["experiments"] }),
  });

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = (data: FormData) => createMutation.mutate(data);

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <FlaskConical className="w-6 h-6 text-primary" />
            Experiments
          </h1>
          <p className="text-muted-foreground mt-1">Group evaluation runs into experiments for comparison.</p>
        </div>
        <Button onClick={() => { setCreating(true); reset(); }}>
          <Plus className="w-4 h-4 mr-2" />
          New Experiment
        </Button>
      </div>

      {creating && (
        <div className="rounded-xl border border-border bg-card p-6 space-y-4">
          <h2 className="font-semibold">Create Experiment</h2>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">Name *</label>
              <input {...register("name")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" placeholder="e.g. GPT-4 vs Claude comparison" />
              {errors.name && <p className="text-destructive text-xs mt-1">{errors.name.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Description</label>
              <textarea {...register("description")} rows={2} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
            </div>
            <div className="flex gap-3">
              <Button type="submit" disabled={createMutation.isPending}>
                {createMutation.isPending ? "Creating…" : "Create"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setCreating(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      )}

      {isLoading ? (
        <div className="text-center py-12 text-muted-foreground">Loading…</div>
      ) : experiments.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border p-16 text-center">
          <FlaskConical className="w-10 h-10 text-muted-foreground mx-auto mb-4" />
          <p className="font-medium">No experiments yet</p>
          <p className="text-muted-foreground text-sm mt-1">Create your first experiment to start evaluating.</p>
        </div>
      ) : (
        <div className="rounded-xl border border-border bg-card divide-y divide-border overflow-hidden">
          {experiments.map((exp) => (
            <div key={exp.id} className="flex items-center justify-between px-6 py-4 hover:bg-accent/30 transition-colors group">
              <Link to={`/experiments/${exp.id}`} className="flex-1">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                    <FlaskConical className="w-4 h-4 text-primary" />
                  </div>
                  <div>
                    <p className="font-medium text-sm">{exp.name}</p>
                    {exp.description && <p className="text-xs text-muted-foreground">{exp.description}</p>}
                  </div>
                </div>
              </Link>
              <div className="flex items-center gap-6 text-sm text-muted-foreground">
                <span>{exp.run_count} runs</span>
                <span className="hidden sm:block">{formatDate(exp.created_at)}</span>
                <button
                  onClick={() => { if (confirm("Delete this experiment?")) deleteMutation.mutate(exp.id); }}
                  className="opacity-0 group-hover:opacity-100 text-destructive hover:text-destructive/80 transition-all"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
