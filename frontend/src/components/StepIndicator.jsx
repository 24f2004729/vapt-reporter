// =============================================================================
//  vapt_reporter / frontend / src / components / StepIndicator.jsx
//  ---------------------------------------------------------------------------
//  4-step wizard progress indicator shown at the top of every page.
// =============================================================================

import { CheckCircle } from "lucide-react";

const STEPS = [
  { label: "Engagement",  sub: "Client & tester details" },
  { label: "Import Scans", sub: "Nmap, Nessus, Burp Suite" },
  { label: "Findings",    sub: "Review & add manually"  },
  { label: "Generate",    sub: "Download PDF report"    },
];

export function StepIndicator({ current }) {
  return (
    <div className="flex items-center justify-between w-full mb-8">
      {STEPS.map((step, i) => {
        const done   = i < current;
        const active = i === current;
        return (
          <div key={i} className="flex-1 flex flex-col items-center relative">
            {/* Connector line */}
            {i > 0 && (
              <div className={`absolute left-0 top-4 w-1/2 h-0.5 -translate-x-full
                ${done ? "bg-blue-500" : "bg-slate-700"}`}
              />
            )}
            {i < STEPS.length - 1 && (
              <div className={`absolute right-0 top-4 w-1/2 h-0.5 translate-x-full
                ${i < current - 1 || done ? "bg-blue-500" : "bg-slate-700"}`}
              />
            )}

            {/* Circle */}
            <div className={`w-8 h-8 rounded-full flex items-center justify-center z-10 text-sm font-bold transition-all
              ${done   ? "bg-blue-600 text-white"
              : active ? "bg-blue-600 text-white ring-4 ring-blue-600/30"
                       : "bg-slate-700 text-slate-400"}`}>
              {done ? <CheckCircle size={18} /> : i + 1}
            </div>

            {/* Label */}
            <div className="mt-2 text-center">
              <div className={`text-xs font-semibold ${active ? "text-blue-400" : done ? "text-white" : "text-slate-500"}`}>
                {step.label}
              </div>
              <div className="text-xs text-slate-600 hidden sm:block">{step.sub}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
}


// =============================================================================
//  vapt_reporter / frontend / src / components / SeverityBadge.jsx
// =============================================================================

const SEV_STYLES = {
  CRITICAL: "bg-red-900/40 text-red-400 border-red-700",
  HIGH:     "bg-orange-900/40 text-orange-400 border-orange-700",
  MEDIUM:   "bg-yellow-900/40 text-yellow-400 border-yellow-700",
  LOW:      "bg-green-900/40 text-green-400 border-green-700",
  INFO:     "bg-blue-900/40 text-blue-400 border-blue-700",
};

export function SeverityBadge({ severity }) {
  const cls = SEV_STYLES[severity] || SEV_STYLES.INFO;
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-bold border ${cls}`}>
      {severity}
    </span>
  );
}


// =============================================================================
//  Layout component
// =============================================================================

export function Layout({ children }) {
  return (
    <div className="min-h-screen bg-slate-900 text-white">
      {/* Top nav bar */}
      <header className="bg-slate-800 border-b border-slate-700 px-6 py-4">
        <div className="max-w-5xl mx-auto flex items-center gap-3">
          <div className="bg-blue-600 px-3 py-1 rounded-lg">
            <span className="text-white font-black text-sm tracking-wide">VAPT</span>
          </div>
          <div>
            <span className="text-white font-bold text-lg">Report Generator</span>
            <span className="text-slate-500 text-sm ml-2">Nmap · Nessus · Burp Suite</span>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="max-w-5xl mx-auto px-6 py-8">
        {children}
      </main>
    </div>
  );
}
