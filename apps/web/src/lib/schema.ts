import { z } from "zod";

/** The same contract as apps/ai/app/schemas.py. Change both together. */

export const MAX_TEXT = 4000;

const language = z.enum(["en", "ms"]);
const severity = z.enum(["low", "medium", "high"]);

export const flagType = z.enum([
  "credential_request",
  "suspicious_link",
  "urgency",
  "impersonation",
  "payment_request",
  "too_good_to_be_true",
  "threat",
  "off_platform",
]);

export const checkRequest = z.object({
  text: z.string().trim().min(1).max(MAX_TEXT),
  language,
});

export const redFlag = z.object({
  type: flagType,
  severity,
  evidence: z.string(),
  explanation: z.string(),
  source: z.enum(["rule", "model"]),
});

export const checkResult = z.object({
  risk_score: z.number().int().min(0).max(100),
  risk_level: severity,
  red_flags: z.array(redFlag),
  meta: z.object({ ai_used: z.boolean() }),
});

export type Language = z.infer<typeof language>;
export type RiskLevel = z.infer<typeof severity>;
export type FlagType = z.infer<typeof flagType>;
export type RedFlag = z.infer<typeof redFlag>;
export type CheckResult = z.infer<typeof checkResult>;
export type ErrorCode = "INVALID_INPUT" | "UNAVAILABLE";
