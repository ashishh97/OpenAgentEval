import { useQuery } from "@tanstack/react-query";
import { Zap } from "lucide-react";
import apiClient from "@/api/client";

export function ProvidersPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["providers"],
    queryFn: () => apiClient.get<{ providers: string[]; evaluators: Array<{ name: string; description: string; config_schema: object }> }>("/providers").then((r) => r.data),
  });

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Zap className="w-6 h-6 text-primary" />
          Providers & Evaluators
        </h1>
        <p className="text-muted-foreground mt-1">Available LLM providers and evaluation metrics.</p>
      </div>

      {isLoading ? <div className="text-center py-12 text-muted-foreground">Loading…</div> : (
        <>
          <div>
            <h2 className="font-semibold mb-3">LLM Providers</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              {(data?.providers || []).map((p) => (
                <div key={p} className="rounded-xl border border-border bg-card p-4 flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center">
                    <Zap className="w-4 h-4 text-primary" />
                  </div>
                  <span className="font-medium capitalize">{p}</span>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h2 className="font-semibold mb-3">Evaluators</h2>
            <div className="space-y-3">
              {(data?.evaluators || []).map((ev) => (
                <div key={ev.name} className="rounded-xl border border-border bg-card p-5">
                  <div className="flex items-center gap-2 mb-2">
                    <code className="text-sm font-mono text-primary bg-primary/10 px-2 py-0.5 rounded">{ev.name}</code>
                  </div>
                  <p className="text-sm text-muted-foreground">{ev.description}</p>
                  {Object.keys(ev.config_schema).length > 0 && (
                    <details className="mt-3">
                      <summary className="text-xs text-muted-foreground cursor-pointer hover:text-foreground">Config schema</summary>
                      <pre className="mt-2 text-xs bg-muted/50 rounded p-3 overflow-auto font-mono">
                        {JSON.stringify(ev.config_schema, null, 2)}
                      </pre>
                    </details>
                  )}
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
