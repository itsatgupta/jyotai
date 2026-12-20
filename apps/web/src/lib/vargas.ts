import type { VargasResponse } from "./contracts";

/** NEXT-VARGAS-01: a response of POST /api/v1/vargas (an older API has no such endpoint). */
export function isVargas(value: unknown): value is VargasResponse {
  return typeof value === "object" && value !== null && Array.isArray((value as VargasResponse).charts) && Array.isArray((value as VargasResponse).notes);
}
