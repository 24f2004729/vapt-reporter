// =============================================================================
//  vapt_reporter / frontend / src / pages / GenerateReport.jsx
//  ---------------------------------------------------------------------------
//  Step 4 — Preview report stats and download the PDF.
// =============================================================================

import { useState, useEffect } from "react";
import { useReport }           from "../context/ReportContext";
import { SeverityBadge }       from "../components/StepIndicator";
import { generateReport, previewReport } from "../services/api";
import {
  ArrowLeft, Download, FileText, CheckCircle,
  AlertTriangle, Loader, BarChart2, Shield
} from "lucide-react";

const SEV_ORDER = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3, INFO: 4 };

// ---------------------------------------------------------------------------
// Stat card
// ---------------------------------------------------------------------------
function StatCard({ label, sub, value, icon: Icon, colour }) {
  return (
    <div className="bg-slate-900/90 rounded-2xl p-4 border border-slate-800/90 shadow-lg shadow-black/20 flex items-center gap-4">
      <div className={`p-2.5 rounded-xl shadow-md ${colour}`}>
        <Icon size={18} className="text-white" />
      </div>
      <div className="min-w-0">
        <div className="text-2xl font-bold text-white tabular-nums leading-tight">{value}</div>
        <div className="text-slate-400 text-xs truncate">{label}</div>
        {sub && <div className="text-[10px] text-slate-500 mt-0.5 tabular-nums truncate">{sub}</div>}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// GenerateReport page
// ---------------------------------------------------------------------------
export default function GenerateReport() {
  const { engagement, findings, setStep } = useReport();

  const [preview,    setPreview]    = useState(null);
  const [generating, setGenerating] = useState(false);
  const [downloading,setDownloading]= useState(false);
  const [error,      setError]      = useState("");
  const [downloadUrl,setDownloadUrl]= useState(null);
  const [filename,   setFilename]   = useState("vapt_report.pdf");

  // Load preview stats on mount
  useEffect(() => {
    const loadPreview = async () => {
      setGenerating(true);
      try {
        const data = await previewReport(engagement, findings);
        setPreview(data);
      } catch (err) {
        setError("Could not load preview — check the backend is running");
      } finally {
        setGenerating(false);
      }
    };
    loadPreview();
  }, []);

  const handleGenerate = async () => {
    setDownloading(true);
    setError("");
    setDownloadUrl(null);

    try {
      const { url, filename: fn } = await generateReport(engagement, findings);
      setDownloadUrl(url);
      setFilename(fn);

      // Auto-trigger download
      const a    = document.createElement("a");
      a.href     = url;
      a.download = fn;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } catch (err) {
      setError(err.response?.data?.error || "PDF generation failed — check the backend logs");
    } finally {
      setDownloading(false);
    }
  };

  // Severity counts from findings
  const sevCounts = ["CRITICAL","HIGH","MEDIUM","LOW","INFO"].reduce((acc, s) => {
    acc[s] = findings.filter(f => f.severity === s).length;
    return acc;
  }, {});

  const toolCounts = findings.reduce((acc, f) => {
    const t = f.tool || "Manual";
    acc[t]  = (acc[t] || 0) + 1;
    return acc;
  }, {});

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-xl font-bold text-white mb-1">Generate Report</h2>
        <p className="text-slate-400 text-sm">
          Review the summary below, then generate and download your professional PDF pentest report.
        </p>
      </div>

      {/* Engagement summary */}
      <div className="bg-slate-900/90 rounded-2xl p-5 border border-slate-800/90 shadow-lg shadow-black/20 mb-5">
        <h3 className="text-white font-semibold text-sm uppercase tracking-wider mb-3">
          Engagement Summary
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-y-2 gap-x-4 text-sm">
          {[
            ["Client",      engagement.client_name],
            ["Prepared by", engagement.tester_name],
            ["Test Type",   engagement.test_type],
            ["Test Period", `${engagement.test_start} → ${engagement.test_end}`],
            ["Report Date", engagement.report_date],
            ["Classification", engagement.classification],
          ].map(([k, v]) => (
            <div key={k}>
              <span className="text-slate-500">{k}: </span>
              <span className="text-white font-medium">{v || "—"}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
        <StatCard label="Total Findings" value={findings.length}   icon={FileText}     colour="bg-blue-600" />
        <StatCard label="Critical"       value={sevCounts.CRITICAL} icon={AlertTriangle} colour="bg-red-600"  />
        <StatCard label="High"           value={sevCounts.HIGH}     icon={Shield}        colour="bg-orange-600" />
        <StatCard label="Med / Low / Info" sub={`${sevCounts.MEDIUM||0} Med · ${sevCounts.LOW||0} Low · ${sevCounts.INFO||0} Info`} value={(sevCounts.MEDIUM||0)+(sevCounts.LOW||0)+(sevCounts.INFO||0)} icon={BarChart2} colour="bg-amber-600" />
      </div>

      {/* Severity breakdown */}
      <div className="bg-slate-900/90 rounded-2xl p-5 border border-slate-800/90 shadow-lg shadow-black/20 mb-5">
        <h3 className="text-white font-semibold text-sm uppercase tracking-wider mb-3">
          Finding Breakdown
        </h3>
        <div className="space-y-2">
          {["CRITICAL","HIGH","MEDIUM","LOW","INFO"].map(sev => {
            const count = sevCounts[sev] || 0;
            const pct   = findings.length ? (count / findings.length * 100) : 0;
            return (
              <div key={sev} className="flex items-center gap-3">
                <div className="w-20 shrink-0"><SeverityBadge severity={sev} /></div>
                <div className="flex-1 bg-slate-950 border border-slate-800 rounded-full h-2.5 overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{
                      width: `${pct}%`,
                      background: {
                        CRITICAL:"#EF4444", HIGH:"#F97316",
                        MEDIUM:"#EAB308",   LOW:"#22C55E", INFO:"#3B82F6"
                      }[sev]
                    }}
                  />
                </div>
                <div className="w-16 text-right text-sm shrink-0 tabular-nums"><span className="text-white font-semibold">{count}</span> <span className="text-slate-500 text-xs">({Math.round(pct)}%)</span></div>
              </div>
            );
          })}
        </div>

        {/* Tool breakdown */}
        <div className="mt-4 pt-4 border-t border-slate-800/80">
          <div className="text-slate-400 text-xs mb-2 uppercase tracking-wider">By Tool</div>
          <div className="flex flex-wrap gap-2">
            {Object.entries(toolCounts).map(([tool, count]) => (
              <div key={tool} className="bg-slate-950/80 border border-slate-800 rounded-lg px-3 py-1 text-xs tabular-nums">
                <span className="text-slate-400">{tool}: </span>
                <span className="text-white font-semibold">{count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Report sections included */}
      <div className="bg-slate-900/90 rounded-2xl p-5 border border-slate-800/90 shadow-lg shadow-black/20 mb-5">
        <h3 className="text-white font-semibold text-sm uppercase tracking-wider mb-3">
          Report Sections
        </h3>
        <div className="grid grid-cols-2 gap-2">
          {[
            "Cover Page",
            "Executive Summary",
            "Scope & Methodology",
            "Findings Summary Table",
            `Detailed Findings (${findings.length})`,
            "Remediation Plan",
          ].map(section => (
            <div key={section} className="flex items-center gap-2 text-sm">
              <CheckCircle size={14} className="text-emerald-400 shrink-0" />
              <span className="text-slate-300">{section}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-900/30 border border-red-700 text-red-300 rounded-xl px-5 py-3 text-sm mb-5 flex items-center gap-2">
          <AlertTriangle size={16} />
          {error}
        </div>
      )}

      {/* Download success */}
      {downloadUrl && (
        <div className="bg-emerald-900/20 border border-emerald-500/30 rounded-xl px-5 py-3 text-sm mb-5 flex items-center justify-between">
          <div className="flex items-center gap-2 text-emerald-400">
            <CheckCircle size={16} />
            <span>Report generated: <span className="font-mono">{filename}</span></span>
          </div>
          <a href={downloadUrl} download={filename}
            className="text-blue-400 hover:text-blue-300 text-xs underline">
            Download again
          </a>
        </div>
      )}

      {/* Actions */}
      <div className="flex justify-between mt-2">
        <button onClick={() => setStep(2)}
          className="flex items-center gap-2 bg-slate-700 hover:bg-slate-600 text-white px-5 py-2.5 rounded-lg font-medium transition-colors">
          <ArrowLeft size={16} /> Back
        </button>

        <button
          onClick={handleGenerate}
          disabled={downloading || findings.length === 0}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-8 py-2.5 rounded-xl font-semibold shadow-lg shadow-blue-600/20 transition-all disabled:opacity-50"
        >
          {downloading ? (
            <><Loader size={16} className="animate-spin" /> Generating PDF…</>
          ) : (
            <><Download size={16} /> Generate & Download PDF</>
          )}
        </button>
      </div>
    </div>
  );
}
