import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { MessageSquare, Plus, Trash2 } from "lucide-react";
import { useForm, useFieldArray } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import apiClient from "@/api/client";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/utils";
import type { Prompt } from "@/types";

const schema = z.object({
  name: z.string().min(1),
  description: z.string().optional(),
  messages: z.array(z.object({ role: z.string(), content: z.string() })).min(1),
});
type FormData = z.infer<typeof schema>;

export function PromptsPage() {
  const qc = useQueryClient();
  const [creating, setCreating] = useState(false);

  const { data: prompts = [], isLoading } = useQuery({
    queryKey: ["prompts"],
    queryFn: () => apiClient.get<Prompt[]>("/prompts").then((r) => r.data),
  });

  const createMutation = useMutation({
    mutationFn: (d: FormData) => apiClient.post<Prompt>("/prompts", d).then((r) => r.data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["prompts"] }); setCreating(false); },
  });
  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiClient.delete(`/prompts/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["prompts"] }),
  });

  const { register, handleSubmit, control, reset } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { messages: [{ role: "system", content: "" }, { role: "user", content: "{{input}}" }] },
  });
  const { fields, append, remove } = useFieldArray({ control, name: "messages" });

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <MessageSquare className="w-6 h-6 text-primary" />
            Prompts
          </h1>
          <p className="text-muted-foreground mt-1">Version and manage your evaluation prompts.</p>
        </div>
        <Button onClick={() => { setCreating(true); reset(); }}>
          <Plus className="w-4 h-4 mr-2" />
          New Prompt
        </Button>
      </div>

      {creating && (
        <div className="rounded-xl border border-border bg-card p-6 space-y-4">
          <h2 className="font-semibold">Create Prompt</h2>
          <form onSubmit={handleSubmit((d) => createMutation.mutate(d))} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">Name *</label>
                <input {...register("name")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Description</label>
                <input {...register("description")} className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
              </div>
            </div>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <label className="block text-sm font-medium">Messages</label>
                <button type="button" className="text-xs text-primary hover:underline" onClick={() => append({ role: "user", content: "" })}>
                  + Add message
                </button>
              </div>
              {fields.map((field, i) => (
                <div key={field.id} className="flex gap-2">
                  <select {...register(`messages.${i}.role`)} className="rounded-md border border-input bg-background px-2 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring w-28">
                    <option value="system">system</option>
                    <option value="user">user</option>
                    <option value="assistant">assistant</option>
                  </select>
                  <textarea {...register(`messages.${i}.content`)} rows={2} className="flex-1 rounded-md border border-input bg-background px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-ring" placeholder="Use {{variable}} for template vars" />
                  {fields.length > 1 && (
                    <button type="button" onClick={() => remove(i)} className="text-destructive hover:text-destructive/80 self-start mt-2">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              ))}
            </div>
            <div className="flex gap-3">
              <Button type="submit" disabled={createMutation.isPending}>{createMutation.isPending ? "Creating…" : "Create"}</Button>
              <Button type="button" variant="outline" onClick={() => setCreating(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      )}

      {isLoading ? (
        <div className="text-center py-12 text-muted-foreground">Loading…</div>
      ) : prompts.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border p-16 text-center">
          <MessageSquare className="w-10 h-10 text-muted-foreground mx-auto mb-4" />
          <p className="font-medium">No prompts yet</p>
          <p className="text-muted-foreground text-sm mt-1">Create versioned prompts with template variables.</p>
        </div>
      ) : (
        <div className="rounded-xl border border-border bg-card divide-y divide-border overflow-hidden">
          {prompts.map((p) => (
            <div key={p.id} className="flex items-center justify-between px-6 py-4 hover:bg-accent/30 group">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center">
                  <MessageSquare className="w-4 h-4 text-primary" />
                </div>
                <div>
                  <p className="font-medium text-sm">{p.name}</p>
                  <p className="text-xs text-muted-foreground">v{p.current_version} · {formatDate(p.updated_at)}</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                {p.tags.length > 0 && (
                  <div className="flex gap-1">
                    {p.tags.map((t) => (
                      <span key={t} className="text-xs bg-secondary text-secondary-foreground px-2 py-0.5 rounded-full">{t}</span>
                    ))}
                  </div>
                )}
                <button
                  onClick={() => { if (confirm("Delete this prompt?")) deleteMutation.mutate(p.id); }}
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
