import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const starter = 'Project Tower A needs 500 bricks and 20 bags of cement for the foundation. Requested by Priya, required by 2026-12-20. Project budget is 1000 USD.';

function App() {
  const [text, setText] = useState(starter);
  const [confirm, setConfirm] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [health, setHealth] = useState(null);
  const [cases, setCases] = useState([]);
  const [evalSummary, setEvalSummary] = useState(null);
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState('');
  const [newProjectName, setNewProjectName] = useState('');
  const [newProjectBudget, setNewProjectBudget] = useState('2500');
  const [runs, setRuns] = useState([]);

  async function refreshMeta() {
    fetch(`${API}/api/health`).then(r => r.json()).then(setHealth).catch(() => setHealth({ api: 'offline' }));
    fetch(`${API}/api/evaluations/cases`).then(r => r.json()).then(setCases).catch(() => {});
    fetch(`${API}/api/projects`).then(r => r.json()).then(data => { if (Array.isArray(data)) setProjects(data); }).catch(() => {});
    fetch(`${API}/api/runs`).then(r => r.json()).then(data => { if (Array.isArray(data)) setRuns(data); }).catch(() => {});
  }

  useEffect(() => { refreshMeta(); }, []);

  async function createProject(e) {
    e.preventDefault();
    if (!newProjectName.trim()) return;
    try {
      const res = await fetch(`${API}/api/projects`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newProjectName.trim(), budget_usd: Number(newProjectBudget) || 1000, owner_id: 'demo-user' })
      });
      const created = await res.json();
      if (created?.id) {
        setProjects(prev => [created, ...prev]);
        setSelectedProjectId(created.id);
        setNewProjectName('');
      }
    } catch {}
  }

  async function analyze(customText) {
    const payloadText = typeof customText === 'string' ? customText : text;
    if (typeof customText === 'string') setText(customText);
    setLoading(true); setResult(null);
    try {
      const response = await fetch(`${API}/api/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: payloadText, user_id: 'demo-user', project_id: selectedProjectId || null, confirm_action: confirm })
      });
      const data = await response.json();
      setResult(data);
      fetch(`${API}/api/runs`).then(r => r.json()).then(d => { if (Array.isArray(d)) setRuns(d); }).catch(() => {});
    } catch (error) {
      setResult({ status: 'failed', business_decision: { reason: error.message } });
    } finally {
      setLoading(false);
    }
  }

  async function runAllEvals() {
    setLoading(true);
    try {
      const response = await fetch(`${API}/api/evaluations/run`, { method: 'POST' });
      const data = await response.json();
      setEvalSummary(data);
      fetch(`${API}/api/runs`).then(r => r.json()).then(d => { if (Array.isArray(d)) setRuns(d); }).catch(() => {});
    } catch {} finally {
      setLoading(false);
    }
  }

  const events = result?.audit_events || [];
  const evalMap = Object.fromEntries((evalSummary?.results || []).map(r => [r.id, r]));

  return <div className="app">
    <header>
      <div><span className="eyebrow">BUILDSENSE AI</span><h1>Procurement intelligence for the jobsite</h1><p>Turn construction requests into verified, governed material actions.</p></div>
      <div className="health">{health?.database?.connected ? '● MongoDB connected' : health?.database?.mode === 'demo' ? '● Demo mode' : '○ API checking'}</div>
    </header>
    <main>
      <section className="card projects-bar">
        <form onSubmit={createProject} className="project-form">
          <select value={selectedProjectId} onChange={e => setSelectedProjectId(e.target.value)}>
            <option value="">Default Project (Inline Budget)</option>
            {projects.map(p => <option key={p.id} value={p.id}>{p.name} (${p.budget_usd})</option>)}
          </select>
          <input value={newProjectName} onChange={e => setNewProjectName(e.target.value)} placeholder="New project name..." />
          <input type="number" value={newProjectBudget} onChange={e => setNewProjectBudget(e.target.value)} placeholder="Budget USD" style={{width: '120px'}} />
          <button type="submit" className="secondary">+ Create Project</button>
        </form>
      </section>

      <section className="hero card">
        <div className="section-title"><div><span className="eyebrow">WORKFLOW INTAKE</span><h2>Describe the material need</h2></div><span className="pill">Backend-controlled AI</span></div>
        <textarea value={text} onChange={e => setText(e.target.value)} placeholder="Describe a project material request..." />
        <div className="actions">
          <label><input type="checkbox" checked={confirm} onChange={e => setConfirm(e.target.checked)} /> Confirm database action if all rules pass</label>
          <button onClick={() => analyze()} disabled={loading || !text.trim()}>{loading ? 'Running workflow…' : 'Analyze request →'}</button>
        </div>
        <p className="hint">User/document content is treated as untrusted data. AI recommendations never bypass deterministic rules.</p>
      </section>

      <section className="grid">
        <div className="card">
          <div className="section-title"><div><span className="eyebrow">TRACE</span><h2>Workflow status</h2></div>{result && <span className={`status ${result.status}`}>{result.status.replaceAll('_', ' ')}</span>}</div>
          {events.length ? <div className="timeline">{events.map((e, i) => <div className="event" key={i}><span className={`dot ${e.status}`}></span><div><strong>{e.stage.replaceAll('_', ' ')}</strong><small>{e.status}</small><p>{e.details?.reason || e.details?.provider || e.details?.operation || ''}</p></div></div>)}</div> : <div className="empty">Run a request to see preprocessing, model selection, validation, verification, rules, and audit events.</div>}
        </div>
        <div className="card">
          <div className="section-title"><div><span className="eyebrow">DECISION</span><h2>Validated result</h2></div></div>
          {result ? <div className="result">
            <div className="decision"><span>Business decision</span><strong>{result.business_decision?.decision || 'pending'}</strong><p>{result.business_decision?.reason}</p></div>
            <pre>{JSON.stringify(result.extracted || { message: 'No validated extraction' }, null, 2)}</pre>
            <div className="metrics">
              <span><b>{result.selected_model?.provider || '—'}</b> selected model</span>
              <span><b>${(result.usage?.estimated_cost_usd || 0).toFixed(4)}</b> estimated cost</span>
              <span><b>{result.verification?.agreement === true ? 'Agreed' : result.verification?.agreement === false ? 'Review' : '—'}</b> verification</span>
            </div>
          </div> : <div className="empty">The structured extraction and independent verification will appear here.</div>}
        </div>
      </section>

      <section className="card evaluation">
        <div className="section-title">
          <div><span className="eyebrow">CA-4 EVIDENCE</span><h2>Mandatory evaluation coverage</h2></div>
          <div style={{display:'flex', gap:'10px', alignItems:'center'}}>
            {evalSummary && <span className="pill">{evalSummary.passed}/{evalSummary.total} Passed</span>}
            <button onClick={runAllEvals} disabled={loading}>Run All 10 Evaluations</button>
          </div>
        </div>
        <div className="case-grid">
          {cases.map(c => {
            const ev = evalMap[c.id];
            return <div className="case clickable" key={c.id} onClick={() => analyze(c.input)} title="Click to load and run this test case">
              <div style={{display:'flex', justifyContent:'space-between', alignItems:'center'}}>
                <span>{String(c.id).padStart(2, '0')}</span>
                {ev && <span className={`status ${ev.passed ? 'completed' : 'failed'}`}>{ev.passed ? 'PASS' : 'FAIL'}</span>}
              </div>
              <strong>{c.name}</strong>
              <p>{c.expected}</p>
            </div>;
          })}
        </div>
      </section>

      {runs.length > 0 && <section className="card evaluation">
        <div className="section-title"><div><span className="eyebrow">AUDIT LOG</span><h2>Recent workflow runs</h2></div><span className="pill">{runs.length} recorded</span></div>
        <div className="runs-list">
          {runs.slice(0, 8).map(r => <div key={r.id} className="run-row" onClick={() => setResult(r)}>
            <span className={`status ${r.status}`}>{r.status.replaceAll('_', ' ')}</span>
            <span className="run-text">{r.request?.text?.slice(0, 90)}...</span>
            <small>{r.selected_model?.provider || 'demo'}</small>
          </div>)}
        </div>
      </section>}
    </main>
    <footer>BuildSense AI · CA-4 Final Project · Credentials stay on the backend</footer>
  </div>;
}
createRoot(document.getElementById('root')).render(<App />);
