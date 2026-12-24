"use client";

import { LoaderCircle, Paperclip, Phone } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

import { FileResult, MessageResult } from "@/components/result";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { CheckError, checkMessage, inspectFile, readScreenshot } from "@/lib/client";
import { copy, nextSteps } from "@/lib/copy";
import { MAX_TEXT, type CheckResult, type ErrorCode, type InspectResult, type Language } from "@/lib/schema";
import { takeShared } from "@/lib/shared";

type State =
  | { view: "form"; error?: ErrorCode; readBack?: boolean }
  | { view: "loading"; slow: boolean }
  | { view: "message"; message: string; language: Language; result: CheckResult }
  | { view: "file"; name: string; language: Language; result: InspectResult }
  | { view: "acted" };

const SLOW_AFTER_MS = 6000;

export function Checker() {
  const [language, setLanguage] = useState<Language>("en");
  const [text, setText] = useState("");
  const [state, setState] = useState<State>({ view: "form" });
  const heading = useRef<HTMLHeadingElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const t = copy[language];
  const loading = state.view === "loading";

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  // Move focus to the new view so screen readers announce it.
  useEffect(() => {
    if (state.view === "message" || state.view === "file" || state.view === "acted") heading.current?.focus();
  }, [state.view]);

  /** Show progress, run the job, and turn any failure into a plain message. */
  const run = useCallback(async (job: () => Promise<State>) => {
    setState({ view: "loading", slow: false });
    const timer = setTimeout(() => setState({ view: "loading", slow: true }), SLOW_AFTER_MS);
    try {
      const next = await job();
      clearTimeout(timer);
      setState(next);
    } catch (error) {
      clearTimeout(timer);
      setState({ view: "form", error: error instanceof CheckError ? error.code : "UNAVAILABLE" });
    }
  }, []);

  const checkText = useCallback(
    (message: string, lang: Language) =>
      run(async () => ({ view: "message", message, language: lang, result: await checkMessage(message, lang) })),
    [run],
  );

  const checkFile = useCallback(
    (file: File, lang: Language) =>
      run(async () => {
        if (!file.type.startsWith("image/")) {
          return { view: "file", name: file.name, language: lang, result: await inspectFile(file, lang) };
        }
        setText(await readScreenshot(file));
        return { view: "form", readBack: true };
      }),
    [run],
  );

  // Installed on a phone, the app also receives things from the Share menu.
  useEffect(() => {
    navigator.serviceWorker?.register("/sw.js").catch(() => {});
    void takeShared().then((shared) => {
      if (!shared) return;
      if (shared.text) setText(shared.text.slice(0, MAX_TEXT));
      if (shared.file) void checkFile(shared.file, "en");
      else if (shared.text.trim()) void checkText(shared.text.trim().slice(0, MAX_TEXT), "en");
    });
  }, [checkFile, checkText]);

  function submit(event: React.FormEvent) {
    event.preventDefault();
    const message = text.trim();
    if (message) void checkText(message, language);
    else setState({ view: "form", error: "INVALID_INPUT" });
  }

  function reset() {
    setText("");
    setState({ view: "form" });
  }

  // Explanations come back in one language, so the switch only shows before a check.
  const canSwitch = state.view === "form" || state.view === "acted";

  return (
    <div className="mx-auto w-full max-w-2xl px-5 pb-16">
      <header className="flex h-16 items-center justify-between">
        <span className="font-semibold tracking-tight">Verglas</span>
        {canSwitch && (
          <div role="group" aria-label="Language / Bahasa" className="flex gap-1">
            {(["en", "ms"] as const).map((code) => (
              <Button
                key={code}
                size="sm"
                variant={language === code ? "outline" : "ghost"}
                aria-pressed={language === code}
                onClick={() => setLanguage(code)}
              >
                {code === "en" ? "English" : "Bahasa Melayu"}
              </Button>
            ))}
          </div>
        )}
      </header>

      <main className="pt-6 sm:pt-12">
        {(state.view === "form" || loading) && (
          <>
            <h1 className="text-3xl font-semibold tracking-tighter text-balance sm:text-4xl">{t.title}</h1>
            <p className="mt-3 text-lg text-muted-foreground">{t.intro}</p>

            <form onSubmit={submit} className="mt-8">
              <label htmlFor="message" className="mb-2 block text-sm font-medium">
                {t.label}
              </label>
              <Textarea
                id="message"
                value={text}
                onChange={(event) => setText(event.target.value)}
                maxLength={MAX_TEXT}
                placeholder={t.placeholder}
                disabled={loading}
                aria-describedby="privacy"
              />
              <p id="privacy" className="mt-2 text-sm text-muted-foreground">
                {t.privacy}
              </p>
              <div className="mt-5 flex flex-col gap-3 sm:flex-row">
                <Button type="submit" disabled={loading}>
                  {loading && <LoaderCircle aria-hidden className="motion-safe:animate-spin" />}
                  {loading ? t.checking : t.check}
                </Button>
                <Button type="button" variant="outline" disabled={loading} onClick={() => picker.current?.click()}>
                  <Paperclip aria-hidden />
                  {t.add}
                </Button>
                <input
                  ref={picker}
                  type="file"
                  className="hidden"
                  aria-label={t.add}
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    event.target.value = "";
                    if (file) void checkFile(file, language);
                  }}
                />
              </div>
            </form>

            <div aria-live="polite" className="mt-5">
              {state.view === "form" && state.readBack && <p className="font-medium">{t.readBack}</p>}
              {state.view === "loading" && state.slow && <p className="text-muted-foreground">{t.slow}</p>}
              {state.view === "form" && state.error && <p className="font-medium text-high">{t.errors[state.error]}</p>}
              {state.view === "form" && state.error === "UNAVAILABLE" && (
                <ul className="mt-3 list-disc space-y-2 pl-5">
                  {nextSteps("high", ["suspicious_link", "threat"], language).map((step) => (
                    <li key={step.id}>{step.text}</li>
                  ))}
                </ul>
              )}
            </div>

            <Button type="button" variant="link" size="inline" className="mt-3" onClick={() => setState({ view: "acted" })}>
              {t.acted}
            </Button>
          </>
        )}

        {(state.view === "message" || state.view === "file") && (
          <>
            <h1 ref={heading} tabIndex={-1} className="sr-only">
              {copy[state.language].verdict[state.result.risk_level][0]}
            </h1>
            {state.view === "message" ? (
              <MessageResult message={state.message} result={state.result} language={state.language} />
            ) : (
              <FileResult name={state.name} result={state.result} language={state.language} />
            )}
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Button onClick={reset}>{t.again}</Button>
              <Button variant="outline" onClick={() => setState({ view: "acted" })}>
                {t.acted}
              </Button>
            </div>
          </>
        )}

        {state.view === "acted" && (
          <>
            <h1 ref={heading} tabIndex={-1} className="text-3xl font-semibold tracking-tighter outline-none sm:text-4xl">
              {t.actedTitle}
            </h1>
            <ol className="mt-6 list-decimal space-y-4 pl-5 text-lg marker:text-muted-foreground">
              {t.actedSteps.map((step) => (
                <li key={step} className="pl-1">
                  {step}
                </li>
              ))}
            </ol>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Button asChild>
                <a href="tel:997">
                  <Phone aria-hidden />
                  {t.call}
                </a>
              </Button>
              <Button variant="outline" onClick={() => setState({ view: "form" })}>
                {t.back}
              </Button>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
