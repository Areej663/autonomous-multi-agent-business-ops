const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export interface Task {
  id: number; title: string; description: string;
  assigned_agent: string; status: string; sort_order: number;
}
export interface AgentRun {
  id: number; agent_name: string; status: string;
  output_summary: string; error: string; started_at: string;
}
export interface Goal {
  id: number; title: string; description: string; status: string;
  created_at: string; tasks: Task[]; runs: AgentRun[];
}
export interface Health {
  status: string; version: string;
  database: { kind: string; connected: boolean };
  llm: { provider: string; model: string; configured: boolean };
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" }, ...init,
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || `Backend returned ${res.status}`);
  }
  return res.json();
}

export const api = {
  health: () => request<Health>("/health"),
  listGoals: () => request<Goal[]>("/goals"),
  createGoal: (title: string, description: string) =>
    request<Goal>("/goals", { method: "POST", body: JSON.stringify({ title, description }) }),
  planGoal: (id: number) => request<Goal>(`/goals/${id}/plan`, { method: "POST" }),
};
