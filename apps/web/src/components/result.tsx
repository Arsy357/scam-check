import { CircleAlert, Info, OctagonAlert } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { copy, nextSteps } from "@/lib/copy";
import { highlight } from "@/lib/highlight";
import type { CheckResult, Language } from "@/lib/schema";

const ICONS = { high: OctagonAlert, medium: CircleAlert, low: Info };

/** Order matters: the verdict, then what to do, then why. */
export function Result({ message, result, language }: { message: string; result: CheckResult; language: Language }) {
  const t = copy[language];
  const level = result.risk_level;
  const Icon = ICONS[level];
  const [title, summary] = t.verdict[level];
  const flags = result.red_flags;
  const steps = nextSteps(level, flags.map((flag) => flag.type), language);

  return (
    <div className="space-y-8">
      <Alert variant={level}>
        <Icon aria-hidden />
        <AlertTitle>{title}</AlertTitle>
        <AlertDescription>{summary}</AlertDescription>
        <p className="col-start-2 mt-3 text-sm text-foreground">
          {t.score}: <span className="font-mono font-medium tabular-nums">{result.risk_score}/100</span>
        </p>
      </Alert>

      {!result.meta.ai_used && <p className="text-sm text-muted-foreground">{t.rulesOnly}</p>}

      {steps.length > 0 && (
        <section>
          <h3 className="text-lg font-semibold tracking-tight">{t.todo}</h3>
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
      )}

      {flags.length > 0 && (
        <section>
          <h3 className="text-lg font-semibold tracking-tight">{t.why}</h3>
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
          <ul className="mt-4 divide-y">
            {flags.map((flag) => (
              <li key={flag.type} className="py-3">
                <p className="font-medium break-words">“{flag.evidence}”</p>
                <p className="mt-0.5 text-muted-foreground">{flag.explanation}</p>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
