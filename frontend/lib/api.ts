export type RiskResult = { assessment_id: string; drugs: string[]; outcome: string; risk_score: number; severity_score: number; confidence_score: number; metrics: { prr: number; ror: number; information_component: number; bayesian_confidence: number; signal_positive: boolean }; explanation: string; clinical_notice: string };
const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
export async function scoreRisk(drugs: string[], outcome: string): Promise<RiskResult> {
  const response = await fetch(`${API}/risk/score`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ drugs, outcome }) });
  if (!response.ok) throw new Error("Risk analysis is temporarily unavailable. Please retry.");
  return response.json();
}
export async function askAssistant(message: string, medications: string[]) {
  const response = await fetch(`${API}/assistant/chat`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message, medications }) });
  if (!response.ok) throw new Error("Assistant is temporarily unavailable.");
  return response.json() as Promise<{answer:string; safety_notice:string; suggested_actions:string[]}>;
}
export async function extractPrescription(file: File) {
  const form = new FormData(); form.append("file", file);
  const response = await fetch(`${API}/ocr/prescription/upload`, { method: "POST", body: form });
  if (!response.ok) throw new Error("We could not read that prescription image.");
  return response.json() as Promise<{raw_text:string; medication_candidates:string[]; review_required:boolean}>;
}
