import {
  ReturnRequest,
  Product,
  MediaQualityResult,
  GradingResult,
  CIEDecision,
  ProductPassport,
  BuyerMatch,
  TransparencyReport,
} from "../types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

export async function fetchProducts(): Promise<Product[]> {
  const res = await fetch(`${API_BASE_URL}/products`);
  if (!res.ok) throw new Error("Failed to fetch products");
  return res.json();
}

export async function fetchUsers(): Promise<{ id: string; name: string; email: string }[]> {
  const res = await fetch(`${API_BASE_URL}/users`);
  if (!res.ok) throw new Error("Failed to fetch users");
  return res.json();
}

export async function fetchReturns(): Promise<ReturnRequest[]> {
  const res = await fetch(`${API_BASE_URL}/returns`);
  if (!res.ok) throw new Error("Failed to fetch return requests");
  return res.json();
}

export async function fetchReturnDetail(id: string): Promise<any> {
  const res = await fetch(`${API_BASE_URL}/returns/${id}`);
  if (!res.ok) throw new Error(`Failed to fetch return ${id}`);
  return res.json();
}

export async function fetchStats(): Promise<{
  total_returns: number;
  products_recovered: number;
  co2_saved: number;
}> {
  const res = await fetch(`${API_BASE_URL}/stats`);
  if (!res.ok) throw new Error("Failed to fetch stats");
  return res.json();
}

export async function submitReturn(formData: FormData): Promise<{ id: string }> {
  const res = await fetch(`${API_BASE_URL}/returns`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to submit return request");
  }
  return res.json();
}

export async function validateMedia(id: string): Promise<MediaQualityResult> {
  const res = await fetch(`${API_BASE_URL}/returns/${id}/validate-media`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to validate media quality");
  return res.json();
}

export async function gradeProduct(id: string): Promise<GradingResult> {
  const res = await fetch(`${API_BASE_URL}/returns/${id}/grade`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to grade product condition");
  return res.json();
}

export async function evaluateCircularPath(id: string): Promise<CIEDecision> {
  const res = await fetch(`${API_BASE_URL}/returns/${id}/evaluate`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to evaluate circular path");
  return res.json();
}

export async function generatePassport(id: string): Promise<ProductPassport> {
  const res = await fetch(`${API_BASE_URL}/returns/${id}/passport`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to generate product passport");
  return res.json();
}

export async function fetchPassport(passportId: string): Promise<ProductPassport> {
  const res = await fetch(`${API_BASE_URL}/passports/${passportId}`);
  if (!res.ok) throw new Error("Failed to fetch product passport");
  return res.json();
}

export async function fetchMatches(id: string): Promise<BuyerMatch[]> {
  const res = await fetch(`${API_BASE_URL}/returns/${id}/matches`);
  if (!res.ok) throw new Error("Failed to fetch buyer matches");
  return res.json();
}

export async function fetchTransparencyReport(id: string): Promise<TransparencyReport> {
  const res = await fetch(`${API_BASE_URL}/returns/${id}/transparency-report`);
  if (!res.ok) throw new Error("Failed to fetch transparency report");
  return res.json();
}

export async function runFullPipeline(id: string): Promise<any> {
  const res = await fetch(`${API_BASE_URL}/returns/${id}/run-pipeline`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to execute full pipeline");
  return res.json();
}
