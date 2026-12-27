// =============================================================================
//  vapt_reporter / frontend / src / services / api.js
//  ---------------------------------------------------------------------------
//  Axios instance + all API calls for the VAPT Reporter.
// =============================================================================

import axios from "axios";

const BASE_URL = process.env.REACT_APP_API_URL || "/api";

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 60000,   // 60s — PDF generation can take a moment
});

// ---------------------------------------------------------------------------
// Parser API calls
// ---------------------------------------------------------------------------

/**
 * Parse Nmap XML — either file upload or pasted string.
 * @param {File|string} input
 */
export async function parseNmap(input) {
  if (input instanceof File) {
    const form = new FormData();
    form.append("file", input);
    const res = await api.post("/parse/nmap", form, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  }
  // Pasted XML string
  const res = await api.post("/parse/nmap", { content: input });
  return res.data;
}

export async function parseNessus(input) {
  if (input instanceof File) {
    const form = new FormData();
    form.append("file", input);
    const res = await api.post("/parse/nessus", form, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  }
  const res = await api.post("/parse/nessus", { content: input });
  return res.data;
}

export async function parseBurp(input) {
  if (input instanceof File) {
    const form = new FormData();
    form.append("file", input);
    const res = await api.post("/parse/burp", form, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  }
  const res = await api.post("/parse/burp", { content: input });
  return res.data;
}

// ---------------------------------------------------------------------------
// Report generation
// ---------------------------------------------------------------------------

/**
 * Generate PDF report — returns a blob URL for download.
 */
export async function generateReport(engagement, findings) {
  const res = await api.post(
    "/report/generate",
    { engagement, findings },
    { responseType: "blob" }
  );
  const blob    = new Blob([res.data], { type: "application/pdf" });
  const url     = URL.createObjectURL(blob);

  // Extract filename from Content-Disposition header if available
  const cd       = res.headers["content-disposition"] || "";
  const match    = cd.match(/filename="?([^"]+)"?/);
  const filename = match ? match[1] : "vapt_report.pdf";

  return { url, filename };
}

/**
 * Preview report stats without generating PDF.
 */
export async function previewReport(engagement, findings) {
  const res = await api.post("/report/preview", { engagement, findings });
  return res.data;
}

// ---------------------------------------------------------------------------
// Demo environment helpers (fictional RFC 5737 / example.com scan samples)
// ---------------------------------------------------------------------------

export async function getDemoSamples() {
  const res = await api.get("/demo/samples");
  return res.data;
}

export function getDemoDownloadUrl(tool) {
  return `${BASE_URL}/demo/download/${tool}`;
}

export default api;
