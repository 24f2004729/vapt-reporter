// =============================================================================
//  vapt_reporter / frontend / src / pages / ImportScans.jsx
//  ---------------------------------------------------------------------------
//  Step 2 — Upload or paste XML output from Nmap, Nessus, Burp Suite.
//  Each tool has its own panel with file upload + paste textarea.
//  On parse success, findings count is shown with a green badge.
// =============================================================================

import { useState } from "react";
import { useReport } from "../context/ReportContext";
import { parseNmap, parseNessus, parseBurp, getDemoSamples, getDemoDownloadUrl } from "../services/api";
import { ArrowLeft, ArrowRight, Upload, CheckCircle, XCircle, Loader, Download, Sparkles } from "lucide-react";

// ---------------------------------------------------------------------------
// Per-tool panel
// ---------------------------------------------------------------------------
function ToolPanel({ tool, label, description, onParsed, findingCount, onLoadSample }) {
  const [text,     setText]     = useState("");
  const [file,     setFile]     = useState(null);
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState("");
  const [success,  setSuccess]  = useState(false);

  const isParsed = success || findingCount > 0;

  const parseFns = { nmap: parseNmap, nessus: parseNessus, burp: parseBurp };

  const handleParse = async () => {
    const input = file || text.trim();
    if (!input) { setError("Upload a file or paste XML content"); return; }

    setLoading(true);
    setError("");
    setSuccess(false);

    try {
      const result = await parseFns[tool](input);

      if (result.errors?.length > 0 && result.findings?.length === 0) {
        setError(result.errors[0]);
        return;
      }

      onParsed(result.findings || []);
      setSuccess(true);
    } catch (err) {
      setError(err.response?.data?.error || "Parse failed — check the XML format");
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e) => {
    const f = e.target.files[0];
    if (f) { setFile(f); setText(""); setSuccess(false); setError(""); }
  };

  const borderColor = { nmap: "border-blue-500", nessus: "border-purple-500", burp: "border-orange-500" };
  const badgeColor  = { nmap: "bg-blue-900/40 text-blue-400", nessus: "bg-purple-900/40 text-purple-400", burp: "bg-orange-900/40 text-orange-400" };

  return (
    <div className={`bg-slate-800 rounded-xl border ${isParsed ? "border-emerald-500/50" : "border-slate-700"} overflow-hidden`}>
      {/* Header */}
      <div className={`flex items-center justify-between px-5 py-4 border-b border-slate-700`}>
        <div>
          <div className="flex items-center gap-2">
            <span className={`text-xs font-bold px-2 py-0.5 rounded ${badgeColor[tool]}`}>{tool.toUpperCase()}</span>
            <span className="text-white font-semibold">{label}</span>
          </div>
          <p className="text-slate-500 text-xs mt-0.5">{description}</p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={async () => {
              setError("");
              const xml = await onLoadSample();
              if (xml) { setText(xml); setFile(null); setSuccess(false); }
            }}
            className="text-xs text-blue-300 hover:text-blue-200 border border-blue-500/40 rounded-md px-2.5 py-1 bg-blue-950/30"
          >
            Load Sample XML
          </button>
          <a
            href={getDemoDownloadUrl(tool)}
            download
            className="flex items-center gap-1 text-xs text-slate-300 hover:text-white border border-slate-600 rounded-md px-2.5 py-1 bg-slate-700/60"
          >
            <Download size={12} /> Download
          </a>
          {isParsed && (
            <div className="flex items-center gap-1.5 text-emerald-400 text-sm font-semibold">
              <CheckCircle size={16} />
              {findingCount} findings
            </div>
          )}
        </div>
      </div>

      <div className="p-5 space-y-3">
        {/* File upload */}
        <div>
          <label className="flex items-center gap-2 cursor-pointer bg-slate-700 hover:bg-slate-600
                             border border-slate-600 border-dashed rounded-lg px-4 py-3 transition-colors">
            <Upload size={16} className="text-slate-400" />
            <span className="text-slate-400 text-sm">
              {file ? file.name : "Click to upload XML file"}
            </span>
            <input type="file" accept=".xml,.nessus" onChange={handleFileChange} className="hidden" />
          </label>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex-1 h-px bg-slate-700" />
          <span className="text-slate-500 text-xs">or paste XML below</span>
          <div className="flex-1 h-px bg-slate-700" />
        </div>

        {/* Paste area */}
        <textarea
          value={text}
          onChange={(e) => { setText(e.target.value); setFile(null); setSuccess(false); }}
          placeholder={`Paste ${tool === "nmap" ? "nmap -oX output" : tool === "nessus" ? ".nessus file content" : "Burp Suite XML export"} here…`}
          rows={5}
          className="w-full bg-slate-900 text-slate-300 rounded-lg px-4 py-3 text-xs font-mono
                     border border-slate-700 focus:border-blue-500 outline-none resize-none
                     placeholder-slate-600"
        />

        {/* Error */}
        {error && (
          <div className="flex items-center gap-2 text-red-400 text-sm bg-red-900/20 px-3 py-2 rounded-lg">
            <XCircle size={14} /> {error}
          </div>
        )}

        {/* Parse button */}
        <button
          onClick={handleParse}
          disabled={loading || (!file && !text.trim())}
          className={`w-full py-2.5 rounded-lg text-sm font-semibold transition-all
            ${success
              ? "bg-emerald-700 text-white"
              : "bg-blue-600 hover:bg-blue-500 text-white"
            } disabled:opacity-40 flex items-center justify-center gap-2`}
        >
          {loading ? (
            <><Loader size={14} className="animate-spin" /> Parsing…</>
          ) : success ? (
            <><CheckCircle size={14} /> Parsed Successfully — Re-parse</>
          ) : (
            `Parse ${label}`
          )}
        </button>
      </div>
    </div>
  );
}


// ---------------------------------------------------------------------------
// ImportScans page
// ---------------------------------------------------------------------------
export default function ImportScans() {
  const { parsedFindings, setParsedFindings, findings, setStep } = useReport();
  const [demoCache, setDemoCache] = useState(null);
  const [bulkLoading, setBulkLoading] = useState(false);
  const [bulkError, setBulkError] = useState("");

  const totalParsed = findings.length;

  const ensureDemo = async () => {
    if (demoCache) return demoCache;
    const data = await getDemoSamples();
    setDemoCache(data);
    return data;
  };

  const handleLoadSample = (tool) => async () => {
    try {
      const data = await ensureDemo();
      return data.samples[tool];
    } catch (err) {
      setBulkError(err.response?.data?.error || "Failed to fetch sample XML");
      return "";
    }
  };

  const handleLoadAndParseAll = async () => {
    setBulkLoading(true);
    setBulkError("");
    try {
      const data = await ensureDemo();
      const [nmapRes, nessusRes, burpRes] = await Promise.all([
        parseNmap(data.samples.nmap),
        parseNessus(data.samples.nessus),
        parseBurp(data.samples.burp),
      ]);
      setParsedFindings("nmap", nmapRes.findings || []);
      setParsedFindings("nessus", nessusRes.findings || []);
      setParsedFindings("burp", burpRes.findings || []);
    } catch (err) {
      setBulkError(err.response?.data?.error || "Failed to parse demo scans");
    } finally {
      setBulkLoading(false);
    }
  };

  return (
    <div>
      <div className="mb-4 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-white mb-1">Import Scan Results</h2>
          <p className="text-slate-400 text-sm">
            Upload or paste XML output from your scanning tools. At least one tool is required.
          </p>
        </div>
        <button
          type="button"
          onClick={handleLoadAndParseAll}
          disabled={bulkLoading}
          className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500 text-white px-4 py-2.5 rounded-lg text-sm font-semibold transition-colors disabled:opacity-50 shrink-0"
        >
          {bulkLoading ? <Loader size={15} className="animate-spin" /> : <Sparkles size={15} />}
          Load &amp; Parse All 3 Demo Scans
        </button>
      </div>
      {bulkError && (
        <div className="mb-4 flex items-center gap-2 text-red-400 text-sm bg-red-900/20 px-4 py-2.5 rounded-lg border border-red-500/30">
          <XCircle size={14} /> {bulkError}
        </div>
      )}

      <div className="space-y-4">
        <ToolPanel
          tool="nmap"
          label="Nmap"
          description="nmap -sV -sC -O --script vuln -oX scan.xml <target>"
          onParsed={(f) => setParsedFindings("nmap", f)}
          findingCount={parsedFindings.nmap.length}
          onLoadSample={handleLoadSample("nmap")}
        />
        <ToolPanel
          tool="nessus"
          label="Nessus"
          description="Tenable Nessus .nessus XML export (Report → Export → Nessus)"
          onParsed={(f) => setParsedFindings("nessus", f)}
          findingCount={parsedFindings.nessus.length}
          onLoadSample={handleLoadSample("nessus")}
        />
        <ToolPanel
          tool="burp"
          label="Burp Suite Pro"
          description="Burp Scanner → Issues → Save selected issues (XML format)"
          onParsed={(f) => setParsedFindings("burp", f)}
          findingCount={parsedFindings.burp.length}
          onLoadSample={handleLoadSample("burp")}
        />
      </div>

      {/* Total count banner */}
      {totalParsed > 0 && (
        <div className="mt-4 bg-emerald-900/20 border border-emerald-500/30 rounded-xl px-5 py-3 flex items-center gap-3">
          <CheckCircle size={18} className="text-emerald-400" />
          <span className="text-emerald-400 font-semibold">{totalParsed} total findings imported</span>
          <span className="text-slate-400 text-sm">— ready to review</span>
        </div>
      )}

      <div className="flex justify-between mt-6">
        <button onClick={() => setStep(0)}
          className="flex items-center gap-2 bg-slate-700 hover:bg-slate-600 text-white px-5 py-2.5 rounded-lg font-medium transition-colors">
          <ArrowLeft size={16} /> Back
        </button>
        <button
          onClick={() => setStep(2)}
          disabled={totalParsed === 0}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-6 py-2.5 rounded-lg font-semibold transition-colors disabled:opacity-40">
          Next: Review Findings <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
