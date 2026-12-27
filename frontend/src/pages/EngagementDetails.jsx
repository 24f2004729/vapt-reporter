// =============================================================================
//  vapt_reporter / frontend / src / pages / EngagementDetails.jsx
//  ---------------------------------------------------------------------------
//  Step 1 — Fill in all engagement metadata before importing scans.
// =============================================================================

import { useState } from "react";
import { useReport } from "../context/ReportContext";
import { getDemoSamples, parseNmap, parseNessus, parseBurp } from "../services/api";
import { ArrowRight, FileText, Play, RotateCcw, Loader, Sparkles } from "lucide-react";

const CLASSIFICATION_OPTIONS = [
  "CONFIDENTIAL",
  "STRICTLY CONFIDENTIAL",
  "INTERNAL USE ONLY",
  "RESTRICTED",
];

const TEST_TYPES = [
  "Black-box Penetration Test",
  "Grey-box Penetration Test",
  "White-box Penetration Test",
  "Vulnerability Assessment",
  "Red Team Exercise",
  "Web Application Penetration Test",
  "Network Penetration Test",
  "ICS/OT Security Assessment",
];

const TOOL_OPTIONS = ["Nmap", "Nessus", "Burp Suite Pro", "Metasploit", "Wireshark", "SQLMap", "Nikto"];

function Field({ label, required, children, hint }) {
  return (
    <div>
      <label className="block text-sm font-medium text-slate-300 mb-1.5">
        {label} {required && <span className="text-red-400">*</span>}
      </label>
      {children}
      {hint && <p className="text-slate-500 text-xs mt-1">{hint}</p>}
    </div>
  );
}

function Input({ value, onChange, placeholder, type = "text" }) {
  return (
    <input
      type={type}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm
                 border border-slate-600 focus:border-blue-500 focus:ring-1
                 focus:ring-blue-500 outline-none transition-colors placeholder-slate-500"
    />
  );
}

function Textarea({ value, onChange, placeholder, rows = 3 }) {
  return (
    <textarea
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      rows={rows}
      className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm
                 border border-slate-600 focus:border-blue-500 outline-none
                 transition-colors placeholder-slate-500 resize-none"
    />
  );
}

function Select({ value, onChange, options }) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm
                 border border-slate-600 focus:border-blue-500 outline-none transition-colors"
    >
      {options.map((o) => (
        <option key={o} value={o}>{o}</option>
      ))}
    </select>
  );
}

export default function EngagementDetails() {
  const { engagement, setEngagement, setParsedFindings, setStep, resetAll } = useReport();
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoMode, setDemoMode] = useState("");
  const [demoError, setDemoError] = useState("");

  const set = (key) => (val) => setEngagement({ [key]: val });

  const handleFillDemo = async () => {
    setDemoLoading(true);
    setDemoMode("fill");
    setDemoError("");
    try {
      const demo = await getDemoSamples();
      setEngagement(demo.engagement);
    } catch (err) {
      setDemoError(err.response?.data?.error || "Could not load demo data from backend");
    } finally {
      setDemoLoading(false);
      setDemoMode("");
    }
  };

  const handleRunFullDemo = async () => {
    setDemoLoading(true);
    setDemoMode("full");
    setDemoError("");
    try {
      const demo = await getDemoSamples();
      setEngagement(demo.engagement);
      const [nmapRes, nessusRes, burpRes] = await Promise.all([
        parseNmap(demo.samples.nmap),
        parseNessus(demo.samples.nessus),
        parseBurp(demo.samples.burp),
      ]);
      setParsedFindings("nmap", nmapRes.findings || []);
      setParsedFindings("nessus", nessusRes.findings || []);
      setParsedFindings("burp", burpRes.findings || []);
      setStep(2);
    } catch (err) {
      setDemoError(err.response?.data?.error || "Full demo simulation failed — please retry");
    } finally {
      setDemoLoading(false);
      setDemoMode("");
    }
  };

  const toggleTool = (tool) => {
    const current = engagement.tools_used || [];
    const updated  = current.includes(tool)
      ? current.filter(t => t !== tool)
      : [...current, tool];
    setEngagement({ tools_used: updated });
  };

  const canProceed = engagement.client_name && engagement.tester_name &&
                     engagement.report_title && engagement.test_start && engagement.test_end;

  return (
    <div>
      {/* Page header */}
      <div className="mb-6">
        <div className="flex items-center gap-2 mb-1">
          <FileText size={20} className="text-blue-400" />
          <h2 className="text-xl font-bold text-white">Engagement Details</h2>
        </div>
        <p className="text-slate-400 text-sm">
          Fill in the details about this penetration test engagement. These appear on the cover page and throughout the report.
        </p>
      </div>

      {/* Built-in Demo Environment Banner */}
      <div className="mb-6 bg-slate-800/90 border border-blue-500/40 rounded-xl p-4 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 text-blue-300 font-semibold text-sm">
            <Sparkles size={15} />
            Live Demo Environment (Synthetic RFC 5737 Scans)
          </div>
          <p className="text-slate-400 text-xs mt-0.5">
            Prefill Meridian FinTech sample metadata or parse Nmap, Nessus &amp; Burp Suite scans through the real backend APIs in one click.
          </p>
          {demoError && <p className="text-red-400 text-xs mt-1">{demoError}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={handleFillDemo}
            disabled={demoLoading}
            className="flex items-center gap-1.5 bg-slate-700 hover:bg-slate-600 text-white px-3.5 py-2 rounded-lg text-xs font-medium border border-slate-600 disabled:opacity-50"
          >
            {demoLoading && demoMode === "fill" ? <Loader size={13} className="animate-spin" /> : <FileText size={13} />}
            Fill Details Only
          </button>
          <button
            type="button"
            onClick={handleRunFullDemo}
            disabled={demoLoading}
            className="flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500 text-white px-3.5 py-2 rounded-lg text-xs font-semibold disabled:opacity-50"
          >
            {demoLoading && demoMode === "full" ? <Loader size={13} className="animate-spin" /> : <Play size={13} />}
            Run Full Demo (16 Findings)
          </button>
          <button
            type="button"
            onClick={() => { resetAll(); setDemoError(""); }}
            disabled={demoLoading}
            className="flex items-center gap-1.5 bg-slate-900 hover:bg-slate-700 text-slate-300 px-3 py-2 rounded-lg text-xs border border-slate-700 disabled:opacity-50"
            title="Reset all fields and imported findings"
          >
            <RotateCcw size={13} /> Reset
          </button>
        </div>
      </div>

      <div className="space-y-6">

        {/* Report & Client */}
        <div className="bg-slate-800 rounded-xl p-6 border border-slate-700">
          <h3 className="text-white font-semibold mb-4 text-sm uppercase tracking-wider">
            Report Information
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="md:col-span-2">
              <Field label="Report Title" required>
                <Input
                  value={engagement.report_title}
                  onChange={set("report_title")}
                  placeholder="e.g. VAPT Report — Acme Corp Network Infrastructure"
                />
              </Field>
            </div>
            <Field label="Client / Organisation Name" required>
              <Input value={engagement.client_name} onChange={set("client_name")} placeholder="Acme Corporation" />
            </Field>
            <Field label="Classification">
              <Select value={engagement.classification} onChange={set("classification")} options={CLASSIFICATION_OPTIONS} />
            </Field>
            <Field label="Test Type">
              <Select value={engagement.test_type} onChange={set("test_type")} options={TEST_TYPES} />
            </Field>
            <Field label="Report Date">
              <Input type="date" value={engagement.report_date} onChange={set("report_date")} />
            </Field>
          </div>
        </div>

        {/* Tester */}
        <div className="bg-slate-800 rounded-xl p-6 border border-slate-700">
          <h3 className="text-white font-semibold mb-4 text-sm uppercase tracking-wider">
            Tester / Assessor
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Field label="Tester Name" required>
              <Input value={engagement.tester_name} onChange={set("tester_name")} placeholder="John Doe" />
            </Field>
            <Field label="Organisation">
              <Input value={engagement.tester_org} onChange={set("tester_org")} placeholder="CyberSec Consultants" />
            </Field>
          </div>
        </div>

        {/* Test Period */}
        <div className="bg-slate-800 rounded-xl p-6 border border-slate-700">
          <h3 className="text-white font-semibold mb-4 text-sm uppercase tracking-wider">
            Test Period & Scope
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Field label="Test Start Date" required>
              <Input type="date" value={engagement.test_start} onChange={set("test_start")} />
            </Field>
            <Field label="Test End Date" required>
              <Input type="date" value={engagement.test_end} onChange={set("test_end")} />
            </Field>
            <div className="md:col-span-2">
              <Field label="Scope" hint="List IP ranges, hostnames, or URLs in scope">
                <Textarea
                  value={engagement.scope}
                  onChange={set("scope")}
                  placeholder="10.0.0.0/24&#10;192.168.1.50-100&#10;https://app.acme.com"
                />
              </Field>
            </div>
          </div>
        </div>

        {/* Tools used */}
        <div className="bg-slate-800 rounded-xl p-6 border border-slate-700">
          <h3 className="text-white font-semibold mb-4 text-sm uppercase tracking-wider">
            Tools Used
          </h3>
          <div className="flex flex-wrap gap-2">
            {TOOL_OPTIONS.map((tool) => {
              const selected = (engagement.tools_used || []).includes(tool);
              return (
                <button
                  key={tool}
                  onClick={() => toggleTool(tool)}
                  className={`px-3 py-1.5 rounded-lg text-sm font-medium border transition-all ${
                    selected
                      ? "bg-blue-600 border-blue-500 text-white"
                      : "bg-slate-700 border-slate-600 text-slate-400 hover:border-slate-500"
                  }`}
                >
                  {tool}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Next button */}
      <div className="flex justify-end mt-6">
        <button
          onClick={() => setStep(1)}
          disabled={!canProceed}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white
                     px-6 py-2.5 rounded-lg font-semibold transition-colors disabled:opacity-40
                     disabled:cursor-not-allowed"
        >
          Next: Import Scans <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
