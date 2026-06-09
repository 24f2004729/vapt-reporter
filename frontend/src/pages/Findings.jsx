// =============================================================================
//  vapt_reporter / frontend / src / pages / Findings.jsx
//  ---------------------------------------------------------------------------
//  Step 3 — Review all imported findings, edit severity, add manual findings.
// =============================================================================

import { useState } from "react";
import { useReport } from "../context/ReportContext";
import { SeverityBadge } from "../components/StepIndicator";
import { ArrowLeft, ArrowRight, Plus, Trash2, ChevronDown, ChevronUp, Edit3, Check, X } from "lucide-react";

const SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"];
const SEV_ORDER  = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3, INFO: 4 };

// ---------------------------------------------------------------------------
// Inline edit finding row
// ---------------------------------------------------------------------------
function FindingRow({ finding, index, onUpdate, onDelete }) {
  const [expanded, setExpanded] = useState(false);
  const [editing,  setEditing]  = useState(false);
  const [draft,    setDraft]    = useState({ ...finding });

  const saveEdit = () => { onUpdate(index, draft); setEditing(false); };
  const cancelEdit = () => { setDraft({ ...finding }); setEditing(false); };

  return (
    <div className="bg-slate-800 rounded-xl border border-slate-700 overflow-hidden">
      {/* Row header */}
      <div className="flex items-center gap-3 px-4 py-3">
        <SeverityBadge severity={finding.severity} />

        <div className="flex-1 min-w-0">
          <div className="text-white text-sm font-medium truncate">{finding.title}</div>
          <div className="text-slate-500 text-xs">
            {finding.host && <span className="font-mono">{finding.host}</span>}
            {finding.port && <span> :{finding.port}</span>}
            {finding.tool && <span className="ml-2 text-slate-600">via {finding.tool}</span>}
          </div>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <button onClick={() => { setEditing(!editing); setExpanded(true); }}
            className="text-slate-400 hover:text-blue-400 transition-colors p-1.5 rounded">
            <Edit3 size={14} />
          </button>
          <button onClick={() => onDelete(index)}
            className="text-slate-400 hover:text-red-400 transition-colors p-1.5 rounded">
            <Trash2 size={14} />
          </button>
          <button onClick={() => setExpanded(!expanded)}
            className="text-slate-400 hover:text-white transition-colors p-1.5 rounded">
            {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>
      </div>

      {/* Expanded / edit section */}
      {expanded && (
        <div className="px-4 pb-4 border-t border-slate-700 pt-3 space-y-3">
          {editing ? (
            <>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-400 text-xs block mb-1">Severity</label>
                  <select value={draft.severity} onChange={e => setDraft({...draft, severity: e.target.value})}
                    className="w-full bg-slate-700 text-white rounded-lg px-3 py-2 text-sm border border-slate-600 outline-none">
                    {SEVERITIES.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>
                <div>
                  <label className="text-slate-400 text-xs block mb-1">Host</label>
                  <input value={draft.host || ""} onChange={e => setDraft({...draft, host: e.target.value})}
                    className="w-full bg-slate-700 text-white rounded-lg px-3 py-2 text-sm border border-slate-600 outline-none" />
                </div>
              </div>
              <div>
                <label className="text-slate-400 text-xs block mb-1">Title</label>
                <input value={draft.title} onChange={e => setDraft({...draft, title: e.target.value})}
                  className="w-full bg-slate-700 text-white rounded-lg px-3 py-2 text-sm border border-slate-600 outline-none" />
              </div>
              <div>
                <label className="text-slate-400 text-xs block mb-1">Description</label>
                <textarea value={draft.description || ""} onChange={e => setDraft({...draft, description: e.target.value})}
                  rows={3} className="w-full bg-slate-700 text-white rounded-lg px-3 py-2 text-sm border border-slate-600 outline-none resize-none" />
              </div>
              <div className="flex gap-2">
                <button onClick={saveEdit} className="flex items-center gap-1 bg-emerald-700 text-white px-3 py-1.5 rounded-lg text-xs font-semibold hover:bg-emerald-600 transition-colors">
                  <Check size={12} /> Save
                </button>
                <button onClick={cancelEdit} className="flex items-center gap-1 bg-slate-700 text-slate-300 px-3 py-1.5 rounded-lg text-xs hover:bg-slate-600 transition-colors">
                  <X size={12} /> Cancel
                </button>
              </div>
            </>
          ) : (
            <>
              {finding.description && (
                <p className="text-slate-400 text-xs leading-relaxed">{finding.description.slice(0, 300)}{finding.description.length > 300 ? "…" : ""}</p>
              )}
              {finding.evidence && (
                <pre className="text-xs text-slate-400 bg-slate-900 rounded-lg p-3 overflow-x-auto whitespace-pre-wrap">
                  {finding.evidence.slice(0, 400)}
                </pre>
              )}
              {finding.cve && <div className="text-xs"><span className="text-slate-500">CVE: </span><span className="text-blue-400 font-mono">{finding.cve}</span></div>}
              {finding.cvss && <div className="text-xs"><span className="text-slate-500">CVSS: </span><span className="text-orange-400 font-semibold">{finding.cvss}</span></div>}
            </>
          )}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Add manual finding modal
// ---------------------------------------------------------------------------
function AddFindingModal({ onClose, onAdd }) {
  const [form, setForm] = useState({
    severity: "HIGH", title: "", host: "", port: "", service: "",
    description: "", evidence: "", solution: "", cve: ""
  });
  const [error, setError] = useState("");

  const handleAdd = () => {
    if (!form.title) { setError("Title is required"); return; }
    if (!form.severity) { setError("Severity is required"); return; }
    onAdd({ ...form, tool: "Manual", port: form.port ? parseInt(form.port) : null });
    onClose();
  };

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4 overflow-y-auto">
      <div className="bg-slate-800 rounded-2xl w-full max-w-2xl p-6 border border-slate-700 my-4">
        <h3 className="text-white font-bold text-lg mb-5">Add Manual Finding</h3>

        {error && <div className="bg-red-900/40 border border-red-700 text-red-300 rounded-lg px-4 py-2 text-sm mb-4">{error}</div>}

        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-slate-400 text-sm block mb-1">Severity *</label>
              <select value={form.severity} onChange={e => setForm({...form, severity: e.target.value})}
                className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none">
                {SEVERITIES.map(s => <option key={s}>{s}</option>)}
              </select>
            </div>
            <div>
              <label className="text-slate-400 text-sm block mb-1">Host / URL</label>
              <input value={form.host} onChange={e => setForm({...form, host: e.target.value})}
                placeholder="10.0.0.1 or https://app.example.com"
                className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none" />
            </div>
          </div>

          <div>
            <label className="text-slate-400 text-sm block mb-1">Finding Title *</label>
            <input value={form.title} onChange={e => setForm({...form, title: e.target.value})}
              placeholder="e.g. SQL Injection in /login endpoint"
              className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none" />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="text-slate-400 text-sm block mb-1">Port</label>
              <input type="number" value={form.port} onChange={e => setForm({...form, port: e.target.value})}
                placeholder="443" className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none" />
            </div>
            <div>
              <label className="text-slate-400 text-sm block mb-1">Service</label>
              <input value={form.service} onChange={e => setForm({...form, service: e.target.value})}
                placeholder="https" className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none" />
            </div>
            <div>
              <label className="text-slate-400 text-sm block mb-1">CVE</label>
              <input value={form.cve} onChange={e => setForm({...form, cve: e.target.value})}
                placeholder="CVE-2021-44228" className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none font-mono" />
            </div>
          </div>

          <div>
            <label className="text-slate-400 text-sm block mb-1">Description</label>
            <textarea value={form.description} onChange={e => setForm({...form, description: e.target.value})}
              rows={3} placeholder="Describe the vulnerability…"
              className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none resize-none" />
          </div>

          <div>
            <label className="text-slate-400 text-sm block mb-1">Evidence / PoC</label>
            <textarea value={form.evidence} onChange={e => setForm({...form, evidence: e.target.value})}
              rows={3} placeholder="Paste request/response, screenshot description, or proof of concept…"
              className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none resize-none font-mono" />
          </div>

          <div>
            <label className="text-slate-400 text-sm block mb-1">Remediation</label>
            <textarea value={form.solution} onChange={e => setForm({...form, solution: e.target.value})}
              rows={2} placeholder="How to fix this vulnerability…"
              className="w-full bg-slate-700 text-white rounded-lg px-3 py-2.5 text-sm border border-slate-600 outline-none resize-none" />
          </div>
        </div>

        <div className="flex gap-3 mt-6">
          <button onClick={onClose} className="flex-1 bg-slate-700 text-slate-300 rounded-lg py-2.5 text-sm hover:bg-slate-600 transition-colors">Cancel</button>
          <button onClick={handleAdd} className="flex-1 bg-blue-600 text-white rounded-lg py-2.5 text-sm font-semibold hover:bg-blue-500 transition-colors">Add Finding</button>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Findings page
// ---------------------------------------------------------------------------
export default function Findings() {
  const { findings, updateFinding, deleteFinding, addManualFinding, setStep } = useReport();
  const [showModal,  setShowModal]  = useState(false);
  const [filterSev,  setFilterSev]  = useState("ALL");
  const [filterTool, setFilterTool] = useState("ALL");

  const tools = ["ALL", ...new Set(findings.map(f => f.tool || "Manual"))];

  const filtered = findings
    .filter(f => filterSev  === "ALL" || f.severity === filterSev)
    .filter(f => filterTool === "ALL" || (f.tool || "Manual") === filterTool)
    .sort((a, b) => (SEV_ORDER[a.severity] ?? 5) - (SEV_ORDER[b.severity] ?? 5));

  const sevCounts = SEVERITIES.reduce((acc, s) => {
    acc[s] = findings.filter(f => f.severity === s).length;
    return acc;
  }, {});

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-bold text-white">Review Findings</h2>
          <p className="text-slate-400 text-sm mt-0.5">{findings.length} total findings — edit severity, remove false positives, add manual findings</p>
        </div>
        <button onClick={() => setShowModal(true)}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-lg text-sm font-semibold transition-colors">
          <Plus size={15} /> Add Manual
        </button>
      </div>

      {/* Severity summary chips */}
      <div className="flex flex-wrap gap-2 mb-4">
        {SEVERITIES.map(s => sevCounts[s] > 0 && (
          <button key={s} onClick={() => setFilterSev(filterSev === s ? "ALL" : s)}
            className={`flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border transition-all
              ${filterSev === s ? "opacity-100 scale-105" : "opacity-70 hover:opacity-90"}`}
            style={{ borderColor: "transparent" }}>
            <SeverityBadge severity={s} />
            <span className="text-white">{sevCounts[s]}</span>
          </button>
        ))}
        <select value={filterTool} onChange={e => setFilterTool(e.target.value)}
          className="bg-slate-700 text-slate-300 rounded-lg px-3 py-1 text-xs border border-slate-600 outline-none ml-auto">
          {tools.map(t => <option key={t} value={t}>{t === "ALL" ? "All Tools" : t}</option>)}
        </select>
      </div>

      {/* Findings list */}
      <div className="space-y-2">
        {filtered.length === 0 ? (
          <div className="text-center py-12 text-slate-500">No findings match the current filter</div>
        ) : (
          filtered.map((f, i) => {
            const realIndex = findings.indexOf(f);
            return (
              <FindingRow
                key={`${f.title}-${i}`}
                finding={f}
                index={realIndex}
                onUpdate={updateFinding}
                onDelete={deleteFinding}
              />
            );
          })
        )}
      </div>

      {showModal && <AddFindingModal onClose={() => setShowModal(false)} onAdd={addManualFinding} />}

      <div className="flex justify-between mt-6">
        <button onClick={() => setStep(1)}
          className="flex items-center gap-2 bg-slate-700 hover:bg-slate-600 text-white px-5 py-2.5 rounded-lg font-medium transition-colors">
          <ArrowLeft size={16} /> Back
        </button>
        <button onClick={() => setStep(3)} disabled={findings.length === 0}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-6 py-2.5 rounded-lg font-semibold transition-colors disabled:opacity-40">
          Next: Generate Report <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
