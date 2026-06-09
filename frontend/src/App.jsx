// =============================================================================
//  vapt_reporter / frontend / src / App.jsx
//  ---------------------------------------------------------------------------
//  Root component — renders the 4-step wizard.
//  No routing needed — it's a single-page wizard flow.
// =============================================================================

import { ReportProvider, useReport } from "./context/ReportContext";
import { Layout, StepIndicator }     from "./components/StepIndicator";
import EngagementDetails from "./pages/EngagementDetails";
import ImportScans       from "./pages/ImportScans";
import Findings          from "./pages/Findings";
import GenerateReport    from "./pages/GenerateReport";

const STEPS = [EngagementDetails, ImportScans, Findings, GenerateReport];

function Wizard() {
  const { currentStep } = useReport();
  const StepComponent   = STEPS[currentStep];

  return (
    <Layout>
      <StepIndicator current={currentStep} />
      <StepComponent />
    </Layout>
  );
}

export default function App() {
  return (
    <ReportProvider>
      <Wizard />
    </ReportProvider>
  );
}
