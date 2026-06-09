import { Routes, Route } from "react-router-dom";
import { Layout } from "@/components/layout/Layout";
import { LoginPage } from "@/pages/LoginPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ExperimentsPage } from "@/pages/ExperimentsPage";
import { ExperimentDetailPage } from "@/pages/ExperimentDetailPage";
import { DatasetsPage } from "@/pages/DatasetsPage";
import { PromptsPage } from "@/pages/PromptsPage";
import { ProvidersPage } from "@/pages/ProvidersPage";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Layout />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/experiments" element={<ExperimentsPage />} />
        <Route path="/experiments/:id" element={<ExperimentDetailPage />} />
        <Route path="/datasets" element={<DatasetsPage />} />
        <Route path="/prompts" element={<PromptsPage />} />
        <Route path="/providers" element={<ProvidersPage />} />
        <Route path="/api-keys" element={<div className="p-8 text-muted-foreground">API Keys page — coming soon</div>} />
        <Route path="/leaderboard" element={<div className="p-8 text-muted-foreground">Global Leaderboard — coming soon</div>} />
        <Route path="/docs" element={<div className="p-8"><a href="/docs" className="text-primary underline" target="_blank">Open API docs ↗</a></div>} />
      </Route>
    </Routes>
  );
}
