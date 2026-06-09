import { useRef, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Database, Download, Plus, Trash2, Upload } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { datasetsApi } from "@/api/datasets";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/utils";

const schema = z.object({ name: z.string().min(1), description: z.string().optional(), tags: z.string().optional() });
type FormData = z.infer<typeof schema>;

export function DatasetsPage() {
  const qc = useQueryClient();
  const [creating, setCreating] = useState(false);
  const [uploading, setUploading] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const { data: datasets = [], isLoading } = useQuery({ queryKey: ["datasets"], queryFn: () => datasetsApi.list() });

  const createMutation = useMutation({
    mutationFn: (d: FormData) => datasetsApi.create({ name: d.name, description: d.description, tags: d.tags?.split(",").map((t) => t.trim()).filter(Boolean) }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["datasets"] }); setCreating(false); },
  });
  const deleteMutation = useMutation({
    mutationFn: datasetsApi.delete,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["datasets"] }),
  });

  const { register, handleSubmit, reset } = useForm<FormData>({ resolver: zodResolver(schema) });

  const handleImport = async (datasetId: string, file: File) => {
    setUploading(datasetId);
    try {
      await datasetsApi.importJsonl(datasetId, file);
      qc.invalidateQueries({ queryKey: ["datasets"] });
    } finally {
      setUploading(null);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Database className="w-6 h-6 text-primary" />
            Datasets
          </h1>
          <p className="text-muted-foreground mt-1">Manage evaluation datasets and versions.</p>
        </div>
        <Button onClick={() => { setCreating(true); reset(); }}>
          <Plus className="w-4 h-4 mr-2" />
          New Dataset
        </Button>
      </div>

      {creating && (
        <div className="rounded-xl border border-border bg-card p-6 space-y-4">
          <h2 className="font-semibold">Create Dataset</h2>
          <form onSubmit={handleSubmit((d) => createMutation.mutate(d))} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">Name *</label>
              <input {...register("name")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" placeholder="e.g. RAG Evaluation Set" />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">Description</label>
                <input {...register("description")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Tags (comma-separated)</label>
                <input {...register("tags")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" placeholder="rag, qa, v2" />
              </div>
            </div>
            <div className="flex gap-3">
              <Button type="submit" disabled={createMutation.isPending}>{createMutation.isPending ? "Creating…" : "Create"}</Button>
              <Button type="button" variant="outline" onClick={() => setCreating(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      )}

      <input ref={fileRef} type="file" accept=".jsonl,.ndjson" className="hidden" onChange={(e) => {
        const file = e.target.files?.[0];
        if (file && uploading !== null) handleImport(uploading, file);
        e.target.value = "";
      }} />

      {isLoading ? (
        <div className="text-center py-12 text-muted-foreground">Loading…</div>
      ) : datasets.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border p-16 text-center">
          <Database className="w-10 h-10 text-muted-foreground mx-auto mb-4" />
          <p className="font-medium">No datasets yet</p>
          <p className="text-muted-foreground text-sm mt-1">Create a dataset and upload JSONL evaluation data.</p>
        </div>
      ) : (
        <div className="rounded-xl border border-border bg-card divide-y divide-border overflow-hidden">
          {datasets.map((ds) => (
            <div key={ds.id} className="flex items-center justify-between px-6 py-4 hover:bg-accent/30 transition-colors group">
              <Link to={`/datasets/${ds.id}`} className="flex-1">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                    <Database className="w-4 h-4 text-primary" />
                  </div>
                  <div>
                    <p className="font-medium text-sm">{ds.name}</p>
                    <div className="flex items-center gap-2 text-xs text-muted-foreground">
                      <span>{ds.version_count} version{ds.version_count !== 1 ? "s" : ""}</span>
                      {ds.tags.length > 0 && <span>· {ds.tags.join(", ")}</span>}
                    </div>
                  </div>
                </div>
              </Link>
              <div className="flex items-center gap-3 opacity-0 group-hover:opacity-100 transition-opacity">
                <button
                  onClick={() => { setUploading(ds.id); fileRef.current?.click(); }}
                  className="text-muted-foreground hover:text-foreground"
                  title="Import JSONL"
                >
                  {uploading === ds.id ? <span className="text-xs">Uploading…</span> : <Upload className="w-4 h-4" />}
                </button>
                <button
                  onClick={() => { if (confirm("Delete this dataset?")) deleteMutation.mutate(ds.id); }}
                  className="text-destructive hover:text-destructive/80"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              <span className="text-xs text-muted-foreground ml-4">{formatDate(ds.created_at)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
