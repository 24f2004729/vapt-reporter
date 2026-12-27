// =============================================================================
//  vapt_reporter / frontend / src / context / ReportContext.jsx
//  ---------------------------------------------------------------------------
//  Global state for the multi-step report builder.
//  Stores engagement details, imported findings, and manual findings
//  across all 4 steps without needing a database.
// =============================================================================

import { createContext, useContext, useReducer } from "react";

const ReportContext = createContext(null);

// ---------------------------------------------------------------------------
// Initial state
// ---------------------------------------------------------------------------
const initialState = {
  // Step 1 — engagement details
  engagement: {
    report_title:   "",
    client_name:    "",
    tester_name:    "",
    tester_org:     "",
    test_start:     "",
    test_end:       "",
    report_date:    new Date().toISOString().slice(0, 10),
    classification: "CONFIDENTIAL",
    scope:          "",
    test_type:      "Black-box Penetration Test",
    tools_used:     ["Nmap", "Nessus", "Burp Suite Pro"],
  },

  // Step 2 — parsed findings from each tool
  parsedFindings: {
    nmap:   [],
    nessus: [],
    burp:   [],
  },

  // Step 3 — all findings combined + manual additions
  findings: [],

  // Current wizard step (0-3)
  currentStep: 0,

  // Loading / error states
  isGenerating: false,
  error: null,
};

// ---------------------------------------------------------------------------
// Reducer
// ---------------------------------------------------------------------------
function reducer(state, action) {
  switch (action.type) {

    case "SET_ENGAGEMENT":
      return {
        ...state,
        engagement: { ...state.engagement, ...action.payload }
      };

    case "SET_PARSED_FINDINGS": {
      // Merge new parsed findings for one tool into the combined list
      const { tool, findings } = action.payload;
      const newParsed = { ...state.parsedFindings, [tool]: findings };

      // Rebuild combined findings from all sources
      const allFindings = [
        ...newParsed.nmap,
        ...newParsed.nessus,
        ...newParsed.burp,
        ...state.findings.filter(f => f.tool === "Manual"),
      ];

      return { ...state, parsedFindings: newParsed, findings: allFindings };
    }

    case "ADD_MANUAL_FINDING":
      return {
        ...state,
        findings: [...state.findings, { ...action.payload, tool: "Manual" }]
      };

    case "UPDATE_FINDING": {
      const updated = state.findings.map((f, i) =>
        i === action.payload.index ? { ...f, ...action.payload.data } : f
      );
      return { ...state, findings: updated };
    }

    case "DELETE_FINDING":
      return {
        ...state,
        findings: state.findings.filter((_, i) => i !== action.payload)
      };

    case "SET_STEP":
      return { ...state, currentStep: action.payload };

    case "SET_GENERATING":
      return { ...state, isGenerating: action.payload };

    case "SET_ERROR":
      return { ...state, error: action.payload };

    case "RESET_ALL":
      return {
        ...initialState,
        engagement: {
          ...initialState.engagement,
          report_date: new Date().toISOString().slice(0, 10),
        },
      };

    default:
      return state;
  }
}

// ---------------------------------------------------------------------------
// Provider
// ---------------------------------------------------------------------------
export function ReportProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  const setEngagement    = (data)   => dispatch({ type: "SET_ENGAGEMENT",      payload: data });
  const setParsedFindings= (tool, f)=> dispatch({ type: "SET_PARSED_FINDINGS", payload: { tool, findings: f } });
  const addManualFinding = (f)      => dispatch({ type: "ADD_MANUAL_FINDING",  payload: f });
  const updateFinding    = (i, d)   => dispatch({ type: "UPDATE_FINDING",      payload: { index: i, data: d } });
  const deleteFinding    = (i)      => dispatch({ type: "DELETE_FINDING",       payload: i });
  const setStep          = (s)      => dispatch({ type: "SET_STEP",             payload: s });
  const setGenerating    = (b)      => dispatch({ type: "SET_GENERATING",       payload: b });
  const setError         = (e)      => dispatch({ type: "SET_ERROR",            payload: e });
  const resetAll         = ()       => dispatch({ type: "RESET_ALL" });

  return (
    <ReportContext.Provider value={{
      ...state,
      setEngagement, setParsedFindings,
      addManualFinding, updateFinding, deleteFinding,
      setStep, setGenerating, setError, resetAll,
    }}>
      {children}
    </ReportContext.Provider>
  );
}

export function useReport() {
  const ctx = useContext(ReportContext);
  if (!ctx) throw new Error("useReport must be used within ReportProvider");
  return ctx;
}
