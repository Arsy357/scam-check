"use client";

import { CircleAlert, Info, LoaderCircle, OctagonAlert, ShieldQuestion } from "lucide-react";
import { useState } from "react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { CheckError, inspectLink } from "@/lib/client";
import { copy, nextSteps } from "@/lib/copy";
import { highlight } from "@/lib/highlight";
import { findLinks } from "@/lib/links";
import type { CheckResult, ErrorCode, Finding, InspectResult, Language, RiskLevel } from "@/lib/schema";

const ICONS = { high: OctagonAlert, medium: CircleAlert, low: Info };

type VerdictProps = {
  level: RiskLevel;
  score: number;
  low?: readonly string[];
  high?: readonly string[];
  language: Language;
};

function Verdict({ level, score, low, high, language }: VerdictProps) {
  const t = copy[language];
  const Icon = ICONS[level];
  const [title, summary] = (level === "low" && low) || (level === "high" && high) || t.verdict[level];
  return (
    <Alert variant={level}>
      <Icon aria-hidden />
      <AlertTitle>{title}</AlertTitle>
      <AlertDescription>{summary}</AlertDescription>
      <p className="col-start-2 mt-3 text-sm text-foreground">
        {t.score}: <span className="font-mono font-medium tabular-nums">{score}/100</span>
      </p>
    </Alert>
  );
}

function Steps({ level, flags, language }: { level: RiskLevel; flags: Finding[]; language: Language }) {
  const steps = nextSteps(level, flags.map((flag) => flag.type), language);
  if (steps.length === 0) return null;
  return (
    <section>
      <h3 className="text-lg font-semibold tracking-tight">{copy[language].todo}</h3>
      <ol className="mt-3 list-decimal space-y-2 pl-5 marker:text-muted-foreground">
        {steps.map(({ id, text }) => (
          <li key={id} className="pl-1">
            {text}
            {id === "mule" && (
              <>
                {" "}
                <a className="underline underline-offset-4" href="https://semakmule.rmp.gov.my" target="_blank" rel="noreferrer">
                  semakmule.rmp.gov.my
                </a>
              </>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

function Reasons({ message, flags, language }: { message?: string; flags: Finding[]; language: Language }) {
  if (flags.length === 0) return null;
  return (
    <section>
      <h3 className="text-lg font-semibold tracking-tight">{copy[language].why}</h3>
      {message && (
        <p className="mt-3 rounded-lg border bg-card px-4 py-3 break-words whitespace-pre-wrap">
          {highlight(message, flags.map((flag) => flag.evidence)).map((part, index) =>
            part.marked ? (
              <mark key={index} className="rounded-sm bg-medium-soft px-0.5 text-foreground underline decoration-medium decoration-2 underline-offset-4">
                {part.text}
              </mark>
            ) : (
              <span key={index}>{part.text}</span>
            ),
          )}
        </p>
      )}
      <ul className="mt-2 divide-y">
        {flags.map((flag) => (
          <li key={flag.type} className="py-3">
            <p className="font-medium break-words">“{flag.evidence}”</p>
            <p className="mt-0.5 text-muted-foreground">{flag.explanation}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Order matters: the verdict, then what to do, then why. */
export function MessageResult({ message, result, language }: { message: string; result: CheckResult; language: Language }) {
  const t = copy[language];
  const links = findLinks(message);
  return (
    <div className="space-y-8">
      <Verdict level={result.risk_level} score={result.risk_score} language={language} />
      {!result.meta.ai_used && <p className="text-sm text-muted-foreground">{t.rulesOnly}</p>}
      <Steps level={result.risk_level} flags={result.red_flags} language={language} />
      {links.length > 0 && (
        <section>
          <h3 className="text-lg font-semibold tracking-tight">{t.links}</h3>
          <p className="mt-1 text-sm text-muted-foreground">{t.linksNote}</p>
          <ul className="mt-3 space-y-3">
            {links.map((link) => (
              <LinkCheck key={link} url={link} language={language} />
            ))}
          </ul>
        </section>
      )}
      <Reasons message={message} flags={result.red_flags} language={language} />
    </div>
  );
}

type LinkState = { step: "idle" | "loading" } | { step: "done"; result: InspectResult } | { step: "error"; code: ErrorCode };

function LinkCheck({ url, language }: { url: string; language: Language }) {
  const t = copy[language];
  const [state, setState] = useState<LinkState>({ step: "idle" });

  async function open() {
    setState({ step: "loading" });
    try {
      setState({ step: "done", result: await inspectLink(url, language) });
    } catch (error) {
      setState({ step: "error", code: error instanceof CheckError ? error.code : "UNAVAILABLE" });
    }
  }

  return (
    <li className="rounded-lg border bg-card p-4">
      {/* Shown as text on purpose: a dangerous link must never be clickable here. */}
      <p className="font-mono text-sm break-all">{url}</p>
      {state.step !== "done" && (
        <Button size="sm" variant="outline" className="mt-3" onClick={open} disabled={state.step === "loading"}>
          {state.step === "loading" ? <LoaderCircle aria-hidden className="motion-safe:animate-spin" /> : <ShieldQuestion aria-hidden />}
          {state.step === "loading" ? t.opening : t.open}
        </Button>
      )}
      <div aria-live="polite">
        {state.step === "error" && <p className="mt-3 font-medium text-high">{t.errors[state.code]}</p>}
        {state.step === "done" && (
          <div className="mt-4 space-y-6">
            <Verdict level={state.result.risk_level} score={state.result.risk_score} low={t.lowLink} language={language} />
            {state.result.looked_inside ? null : <p className="text-sm text-muted-foreground">{t.notOpened}</p>}
            {state.result.screenshot && (
              <figure>
                {/* eslint-disable-next-line @next/next/no-img-element -- a one-off picture, not a site asset */}
                <img
                  src={`data:image/png;base64,${state.result.screenshot}`}
                  alt={state.result.page_title ?? t.linkTitle}
                  className="max-h-[28rem] w-auto max-w-full rounded-md border"
                />
                <figcaption className="mt-2 text-sm text-muted-foreground">{t.picture}</figcaption>
              </figure>
            )}
            <Reasons flags={state.result.red_flags} language={language} />
          </div>
        )}
      </div>
    </li>
  );
}

export function FileResult({ name, result, language }: { name: string; result: InspectResult; language: Language }) {
  const t = copy[language];
  return (
    <div className="space-y-8">
      <p className="break-all">
        <span className="text-muted-foreground">{t.fileTitle}: </span>
        <span className="font-medium">{name}</span>
      </p>
      <Verdict level={result.risk_level} score={result.risk_score} low={t.lowFile} high={t.highFile} language={language} />
      {!result.looked_inside && <p className="text-sm text-muted-foreground">{t.fileNotSent}</p>}
      <Steps level={result.risk_level} flags={result.red_flags} language={language} />
      <Reasons flags={result.red_flags} language={language} />
    </div>
  );
}
