import type { ConsultationSection } from "../lib/contracts";

// NEXT-EDUCATION-01: the consultation section headings, shared by the answer view and its tests.
export const DASHA_CONTEXT_HEADING = "Calculated Dasha lord relationships";
export const WHY_HEADING = "Why: shared references with the Dasha periods";
export const NATAL_HEADING = "Reviewed natal context";
export const SECTION_HEADINGS: Record<ConsultationSection["kind"], string> = {
  direct: "Overview",
  glance: "At a glance",
  why: WHY_HEADING,
  period_themes: "Period themes",
  natal: NATAL_HEADING,
  dasha: "Calculated Dasha chronology",
  dasha_context: DASHA_CONTEXT_HEADING,
  timing: "Reviewed Career timing",
  limit: "What can be concluded",
  // NEXT-EDUCATION-01 (A3): a neutral default, so no domain falls back to another domain's
  // heading; each domain names its own below.
  chart_factors: "Calculated chart factors",
  periods: "Calculated Dasha periods",
  timing_status: "Timing status",
  // NEXT-MARRIAGE-02: calculated D9 positions only (no interpretation)
  d9_factors: "Calculated D9 (Navamsa) factors",
  // NEXT-VARGAS-01: a neutral default; each domain names its own divisional chart below.
  varga_factors: "Calculated divisional chart factors",
};
// NEXT-WEALTH-01: the same section kinds carry another domain's facts; only the heading changes.
export const DOMAIN_SECTION_HEADINGS: Partial<Record<string, Partial<Record<ConsultationSection["kind"], string>>>> = {
  // NEXT-MARRIAGE-01 (marriage answers)
  marriage: {
    chart_factors: "Calculated marriage factors",
    periods: "Periods of your 7th lord and Venus",
  },
  wealth: {
    chart_factors: "Calculated wealth factors",
    periods: "Periods of your 2nd lord, 11th lord and Jupiter",
    varga_factors: "Calculated D2 (Hora) factors",
  },
  // NEXT-PROPERTY-01
  property: {
    chart_factors: "Calculated property factors",
    periods: "Periods of your 4th lord, Mars, Jupiter and Venus",
    varga_factors: "Calculated D4 (Chaturthamsha) factors",
  },
  // NEXT-CHILDREN-01
  children: {
    chart_factors: "Calculated children factors",
    periods: "Periods of your 5th lord and Jupiter",
    varga_factors: "Calculated D7 (Saptamsha) factors",
  },
  // NEXT-EDUCATION-01
  education: {
    chart_factors: "Calculated education factors",
    periods: "Periods of your 5th lord and Mercury",
    varga_factors: "Calculated D24 (Chaturvimshamsha) factors",
  },
};
