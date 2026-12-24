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
  "app_file",
]);

/** Everything a message, page or file can be flagged for. */
export const findingType = z.enum([
  ...flagType.options,
  "fake_login_page",
  "asks_secret",
  "asks_login",
  "app_download",
  "dangerous_file",
  "disguised_file",
  "reads_messages",
  "hidden_risk",
  "locked_file",
  "archive_bomb",
  "unchecked_file",
  "known_malware",
]);

/** Vercel refuses requests over 4.5 MB. Bigger files are judged by name and fingerprint only. */
export const MAX_UPLOAD = 4_000_000;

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

export const linkRequest = z.object({ url: z.string().trim().min(4).max(2000), language });

export const fileMeta = z.object({
  filename: z.string().min(1).max(255),
  size: z.number().int().min(0),
  sha256: z.string().regex(/^[0-9a-f]{64}$/),
  language,
});

export const inspectResult = z.object({
  risk_score: z.number().int().min(0).max(100),
  risk_level: severity,
  red_flags: z.array(redFlag.extend({ type: findingType })),
  looked_inside: z.boolean(),
  screenshot: z.string().regex(/^[A-Za-z0-9+/=]+$/).nullable(),
  page_title: z.string().nullable(),
  ai_used: z.boolean(),
});

export const imageText = z.object({ text: z.string().min(1).max(MAX_TEXT) });

export type Language = z.infer<typeof language>;
export type RiskLevel = z.infer<typeof severity>;
export type FlagType = z.infer<typeof flagType>;
export type FindingType = z.infer<typeof findingType>;
export type Finding = z.infer<typeof inspectResult>["red_flags"][number];
export type InspectResult = z.infer<typeof inspectResult>;
export type CheckResult = z.infer<typeof checkResult>;
export type ErrorCode = "INVALID_INPUT" | "UNAVAILABLE" | "RATE_LIMITED" | "UNREADABLE_IMAGE" | "BAD_LINK" | "IMAGE_OFF";
