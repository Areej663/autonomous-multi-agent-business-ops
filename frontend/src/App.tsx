import { useEffect, useState } from "react";
import { api, Goal, Health } from "./api";

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [selected, setSelected] = useState<Goal | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function refresh() {
    try {
      setHealth(await api.health());
      setGoals(await api.listGoals());
      setError("");
    } catch (e) {
      setError(`Backend unreachable. Is it running on port 8000? (${(e as Error).message})`);
    }
  }
  useEffect(() => { refresh(); }, []);

  async function submit(ev: React.FormEvent) {
    ev.preventDefault();
    setBusy(true); setError("");
    try {
      const goal = await api.createGoal(title, description);
      setTitle(""); setDescription("");
      await refresh();
      setSelected(goal);
    } catch (e) { setError((e as Error).message); }
    setBusy(false);
  }

  async function plan(goal: Goal) {
    setBusy(true); setError("");
    try {
      const updated = await api.planGoal(goal.id);
      setSelected(updated);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
      await refresh();
    }
    setBusy(false);
  }

  return (
    <main style={{ fontFamily: "system-ui", maxWidth: 900, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>Autonomous Multi-Agent Business Operations</h1>
      <p>
        {health
          ? <>Backend: {health.status} · Database: {health.database.kind} ({health.database.connected ? "connected" : "not connected"}) ·
              LLM: {health.llm.provider} / {health.llm.model} ({health.llm.configured ? "configured" : "NOT configured — set LLM_API_KEY in backend/.env"})</>
          : "Checking backend…"}
      </p>
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      <h2>New business goal</h2>
      <form onSubmit={submit}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} required
          placeholder="e.g. Analyze why online store sales dropped this month"
          style={{ width: "100%", padding: 8, marginBottom: 8 }} />
        <textarea value={description} onChange={(e) => setDescription(e.target.value)}
          placeholder="Details (optional)" style={{ width: "100%", padding: 8, marginBottom: 8 }} />
        <button disabled={busy} type="submit">Create goal</button>
      </form>

      <h2>Goals</h2>
      {goals.length === 0 && <p>No goals yet. Create your first goal above.</p>}
      <ul>
        {goals.map((g) => (
          <li key={g.id}>
            <button onClick={() => setSelected(g)}>{g.title}</button> — {g.status}
            {" "}<button disabled={busy} onClick={() => plan(g)}>Run Planning Agent</button>
          </li>
        ))}
      </ul>

      {selected && (
        <section>
          <h2>Goal detail: {selected.title}</h2>
          <p>Status: {selected.status}</p>
          <h3>Tasks</h3>
          {selected.tasks.length === 0
            ? <p>No tasks yet. Run the Planning Agent to generate a real plan.</p>
            : <ol>{selected.tasks.map((t) => (
                <li key={t.id}><strong>{t.title}</strong> — agent: {t.assigned_agent}, status: {t.status}
                  {t.description && <div>{t.description}</div>}</li>))}
              </ol>}
          <h3>Agent runs</h3>
          {selected.runs.length === 0
            ? <p>No agent runs yet.</p>
            : <ul>{selected.runs.map((r) => (
                <li key={r.id}>{r.agent_name}: {r.status}
                  {r.output_summary && <> — {r.output_summary}</>}
                  {r.error && <span style={{ color: "crimson" }}> — {r.error}</span>}</li>))}
              </ul>}
        </section>
      )}
      <footer style={{ marginTop: 40, color: "#666" }}>Phase 1 foundation v0.1.0</footer>
    </main>
  );
}
