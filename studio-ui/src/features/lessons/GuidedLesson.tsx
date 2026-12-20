// A guided lesson (micro-ROS): the whole lesson on one page. Guess first, follow the numbered steps in a
// terminal, answer the checks, write what stuck, Mark done. Every step says what you should see and what to do
// when you don't, so nothing else needs to be open.
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  ClipboardCopy,
  Code2,
  GraduationCap,
  Hammer,
  Lightbulb,
  ListChecks,
  NotebookPen,
  Terminal,
} from "lucide-react";
import { api, errorText } from "@/lib/api";
import {
  Badge,
  Button,
  Callout,
  Card,
  Loading,
  Textarea,
} from "@/components/ui";
import { lessonHref, type Lesson, type TrackInfo } from "./LessonsPage";

export interface LessonLog {
  prequiz: string[];
  checks: string[];
  reads: string[];
  takeaway: string;
  confusion: string;
  updated: string | null;
}

type Step = NonNullable<Lesson["do"]>[number];

const fill = (xs: string[] | undefined, n: number) =>
  Array.from({ length: n }, (_, i) => xs?.[i] ?? "");

function CopyButton({ text, label }: { text: string; label: string }) {
  const [copied, setCopied] = useState(false);
  // Says Copied only when it worked. A refused copy leaves the command selectable by hand.
  const copy = () =>
    navigator.clipboard
      ?.writeText(text)
      .then(() => {
        setCopied(true);
        setTimeout(() => setCopied(false), 1500);
      })
      .catch(() => {});

  return (
    <Button
      variant="ghost"
      size="sm"
      onClick={copy}
      aria-label={label}
      className="shrink-0"
    >
      {copied ? (
        <Check className="h-3.5 w-3.5" />
      ) : (
        <ClipboardCopy className="h-3.5 w-3.5" />
      )}{" "}
      {copied ? "Copied" : "Copy"}
    </Button>
  );
}

function StepItem({
  s,
  i,
  prefix = "",
}: {
  s: Step;
  i: number;
  prefix?: string;
}) {
  return (
    <li className="flex gap-3">
      <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-accent text-[12px] font-semibold text-accent-ink">
        {i + 1}
      </span>
      <div className="min-w-0 flex-1 space-y-2">
        <div className="text-[14px] leading-relaxed">{s.text}</div>
        {s.cmd && (
          <div className="flex items-start gap-1 rounded-lg border border-line bg-ink/[0.04]">
            <pre className="min-w-0 flex-1 overflow-x-auto p-2.5 font-mono text-[12.5px] whitespace-pre">
              <code>{s.cmd.replace(/\n$/, "")}</code>
            </pre>
            <CopyButton
              text={s.cmd.replace(/\n$/, "")}
              label={`Copy ${prefix}step ${i + 1}'s command`}
            />
          </div>
        )}
        {s.see && (
          <div className="rounded-lg border border-good/30 bg-good/[0.05] p-2.5">
            <div className="mb-1 text-[11.5px] font-semibold uppercase tracking-wide text-good">
              You should see
            </div>
            <pre className="overflow-x-auto font-mono text-[12px] whitespace-pre-wrap text-ink2">
              {s.see.replace(/\n$/, "")}
            </pre>
          </div>
        )}
        {!!s.if?.length && (
          <details className="rounded-lg border border-line bg-surface p-2.5 text-[13px]">
            <summary className="cursor-pointer font-semibold text-ink2">
              If it doesn't
            </summary>
            <dl className="mt-2 space-y-2">
              {s.if.map((f, j) => (
                <div key={j}>
                  <dt className="font-mono text-[12px] text-bad">
                    {f.you_see}
                  </dt>
                  <dd className="text-ink2">{f.do}</dd>
                </div>
              ))}
            </dl>
          </details>
        )}
      </div>
    </li>
  );
}

function Section({
  icon: Icon,
  title,
  hint,
  children,
}: {
  icon: typeof Lightbulb;
  title: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <Card className="space-y-3 p-5" role="region" aria-label={title}>
      <div>
        <div className="flex items-center gap-2 text-[15px] font-semibold">
          <Icon className="h-4 w-4 text-accent" /> {title}
        </div>
        {hint && <div className="mt-0.5 text-[12.5px] text-ink2">{hint}</div>}
      </div>
      {children}
    </Card>
  );
}

export default function GuidedLesson({
  track,
  les,
  count,
}: {
  track: TrackInfo;
  les: Lesson;
  count: number;
}) {
  const nav = useNavigate();
  const qc = useQueryClient();
  const base = `/api/tracks/${track.id}/lessons/${les.n}`;
  const prequiz = les.prequiz ?? [];
  const checks = les.check ?? [];
  const log = useQuery({
    queryKey: ["lesson-log", track.id, les.n],
    queryFn: () => api.get<LessonLog>(`${base}/log`),
  });
  const [guesses, setGuesses] = useState<string[]>(() =>
    fill([], prequiz.length),
  );
  const [answers, setAnswers] = useState<string[]>(() =>
    fill([], checks.length),
  );
  const readQs = (les.read ?? []).flatMap((b) => b.q ?? []);
  const readAs = (les.read ?? []).flatMap((b) => b.a ?? []);
  const [reads, setReads] = useState<string[]>(() => fill([], readQs.length));
  const [takeaway, setTakeaway] = useState("");
  const [confusion, setConfusion] = useState("");
  const [loadedFor, setLoadedFor] = useState<string | null>(null);

  // Fill the boxes once from what was saved (on this laptop or on the phone), then leave them to you.
  useEffect(() => {
    const key = `${track.id}:${les.n}`;
    if (!log.data || loadedFor === key) return;
    setGuesses(fill(log.data.prequiz, prequiz.length));
    setAnswers(fill(log.data.checks, checks.length));
    setReads(fill(log.data.reads, readQs.length));
    setTakeaway(log.data.takeaway);
    setConfusion(log.data.confusion);
    setLoadedFor(key);
  }, [
    log.data,
    loadedFor,
    track.id,
    les.n,
    prequiz.length,
    checks.length,
    readQs.length,
  ]);

  const saveGuesses = () =>
    prequiz.length
      ? api.post(`${base}/prequiz`, { answers: guesses })
      : Promise.resolve();
  const saveLog = () =>
    api.post(`${base}/log`, {
      checks: answers,
      ...(readQs.length ? { reads } : {}),
      takeaway,
      confusion,
    });
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["lesson-log", track.id, les.n] });
    qc.invalidateQueries({ queryKey: ["lessons"] });
  };
  const save = useMutation({
    mutationFn: async (what: "guesses" | "log") =>
      what === "guesses" ? saveGuesses() : saveLog(),
    onSuccess: refresh,
  });
  const done = useMutation({
    mutationFn: async (finished: boolean) => {
      if (finished) {
        await saveGuesses();
        await saveLog();
      }
      return api.put(`${base}/status`, {
        status: finished ? "done" : "in progress",
      });
    },
    onSuccess: refresh,
  });
  const saved = log.data?.checks ?? [];
  const savedReads = log.data?.reads ?? [];
  let sectionNo = 0;
  const no = () => ++sectionNo; // sections are numbered in the order they render
  let readNo = 0; // code questions are numbered across blocks, the order their answers are stored in
  // The boxes appear once what you saved has loaded, so nothing you type is overwritten by it.
  const ready = loadedFor === `${track.id}:${les.n}` || !!log.error;
  const err = save.error ?? done.error;

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex flex-wrap items-center gap-2 border-b border-line bg-surface px-5 py-2.5">
        <Link to={`/lessons?track=${track.id}`}>
          <Button variant="ghost" size="icon" aria-label="All lessons">
            <ArrowLeft className="h-4 w-4" />
          </Button>
        </Link>
        <GraduationCap className="h-4 w-4 text-accent" />
        <div className="min-w-0">
          <div className="text-[12px] text-ink2">
            {track.short} lesson {les.n} of {count}
          </div>
          <div className="truncate font-semibold">{les.title}</div>
        </div>
        <div className="ml-auto flex items-center gap-1.5">
          {les.status === "done" && (
            <Badge tone="good">
              <CheckCircle2 className="h-3 w-3" /> done
            </Badge>
          )}
          {les.n > 1 && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => nav(lessonHref(track.id, les.n - 1))}
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Lesson {les.n - 1}
            </Button>
          )}
          {les.n < count && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => nav(lessonHref(track.id, les.n + 1))}
            >
              Lesson {les.n + 1} <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          )}
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-auto bg-plane">
        <div className="mx-auto max-w-[860px] space-y-4 px-5 py-6">
          <div className="space-y-1.5">
            <p className="text-[14.5px] leading-relaxed">{les.learn}</p>
            {les.reference && (
              <p className="text-[12px] text-muted">
                The longer explanation, if you want it:{" "}
                <span className="font-mono">{les.reference}</span>
              </p>
            )}
          </div>

          {!ready ? (
            <Loading label="Loading what you saved…" />
          ) : (
            <>
              {!!prequiz.length && (
                <Section
                  icon={Lightbulb}
                  title={`${no()} · Guess first`}
                  hint="Before the board runs anything. A wrong guess is fine, since the steps and checks show what really happens."
                >
                  {prequiz.map((q, i) => (
                    <label key={i} className="block space-y-1">
                      <span className="text-[13.5px] font-medium">
                        {i + 1}. {q}
                      </span>
                      <Textarea
                        rows={2}
                        aria-label={`Guess ${i + 1}`}
                        value={guesses[i] ?? ""}
                        onChange={(e) =>
                          setGuesses(
                            guesses.map((g, j) =>
                              j === i ? e.target.value : g,
                            ),
                          )
                        }
                      />
                    </label>
                  ))}
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => save.mutate("guesses")}
                    loading={save.isPending && save.variables === "guesses"}
                  >
                    Save guesses
                  </Button>
                </Section>
              )}

              <Section
                icon={Terminal}
                title={`${no()} · Do it`}
                hint="Copy each command into the terminal the step names. Open “If it doesn't” only when what you see differs."
              >
                <ol aria-label="Steps" className="space-y-5">
                  {(les.do ?? []).map((s, i) => (
                    <StepItem key={i} s={s} i={i} />
                  ))}
                </ol>
              </Section>

              {!!les.read?.length && (
                <Section
                  icon={Code2}
                  title={`${no()} · Read the code`}
                  hint="Every line of the lesson, a block at a time. Answer in your own words, save, then compare."
                >
                  {les.read.map((b, bi) => (
                    <div
                      key={bi}
                      className="space-y-2 border-t border-line pt-3 first:border-t-0 first:pt-0"
                    >
                      <div className="font-mono text-[12px] text-ink2">
                        {b.file}
                        {b.first_line
                          ? ` · lines ${b.first_line}–${b.last_line}`
                          : ""}
                      </div>
                      {b.code != null ? (
                        <pre className="overflow-x-auto rounded-lg border border-line bg-ink/[0.04] p-2.5 font-mono text-[12.5px] leading-relaxed">
                          <code>
                            {b.code.split("\n").map((line, li) => (
                              <div key={li} className="flex">
                                <span className="mr-3 w-7 shrink-0 select-none text-right text-muted">
                                  {(b.first_line ?? 1) + li}
                                </span>
                                <span className="whitespace-pre">
                                  {line || " "}
                                </span>
                              </div>
                            ))}
                          </code>
                        </pre>
                      ) : (
                        <Callout tone="warn">
                          This block could not be shown: {b.problem}
                        </Callout>
                      )}
                      {(b.q ?? []).map((q) => {
                        const k = readNo++;
                        return (
                          <div key={k} className="space-y-1">
                            <label className="block space-y-1">
                              <span className="text-[13.5px] font-medium">
                                {k + 1}. {q}
                              </span>
                              <Textarea
                                rows={2}
                                aria-label={`Code answer ${k + 1}`}
                                value={reads[k] ?? ""}
                                onChange={(e) =>
                                  setReads(
                                    reads.map((a, j) =>
                                      j === k ? e.target.value : a,
                                    ),
                                  )
                                }
                              />
                            </label>
                            {!!savedReads[k]?.trim() && readAs[k] && (
                              <div className="rounded-lg border border-accent/30 bg-accent-soft/30 p-2.5 text-[13px]">
                                <div className="mb-0.5 text-[11.5px] font-semibold uppercase tracking-wide text-accent">
                                  Compare with
                                </div>
                                {readAs[k]}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  ))}
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => save.mutate("log")}
                    loading={save.isPending && save.variables === "log"}
                  >
                    Save answers
                  </Button>
                </Section>
              )}

              {!!checks.length && (
                <Section
                  icon={ListChecks}
                  title={`${no()} · Check`}
                  hint="Answer in your own words and save. Then compare with the answer under each one."
                >
                  {checks.map((q, i) => (
                    <div key={i} className="space-y-1">
                      <label className="block space-y-1">
                        <span className="text-[13.5px] font-medium">
                          {i + 1}. {q}
                        </span>
                        <Textarea
                          rows={3}
                          aria-label={`Answer ${i + 1}`}
                          value={answers[i] ?? ""}
                          onChange={(e) =>
                            setAnswers(
                              answers.map((a, j) =>
                                j === i ? e.target.value : a,
                              ),
                            )
                          }
                        />
                      </label>
                      {!!saved[i]?.trim() && les.check_answers?.[i] && (
                        <div className="rounded-lg border border-accent/30 bg-accent-soft/30 p-2.5 text-[13px]">
                          <div className="mb-0.5 text-[11.5px] font-semibold uppercase tracking-wide text-accent">
                            Compare with
                          </div>
                          {les.check_answers[i]}
                        </div>
                      )}
                    </div>
                  ))}
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => save.mutate("log")}
                    loading={save.isPending && save.variables === "log"}
                  >
                    Save answers
                  </Button>
                </Section>
              )}

              {les.make && (
                <Section
                  icon={Hammer}
                  title={`${no()} · Write it yourself`}
                  hint="Rebuild the lesson's file, run it like the original, then compare. Its own session is fine."
                >
                  <p className="text-[14px] leading-relaxed">{les.make.text}</p>
                  {les.make.skeleton && (
                    <p className="text-[12.5px] text-ink2">
                      Skeleton:{" "}
                      <span className="font-mono">{les.make.skeleton}</span>
                    </p>
                  )}
                  {!!les.make.steps?.length && (
                    <ol aria-label="Make steps" className="space-y-5">
                      {les.make.steps.map((s, i) => (
                        <StepItem key={i} s={s} i={i} prefix="make " />
                      ))}
                    </ol>
                  )}
                </Section>
              )}

              <Section icon={NotebookPen} title={`${no()} · What stuck`}>
                <Textarea
                  rows={2}
                  aria-label="What stuck"
                  placeholder="One line you want to remember"
                  value={takeaway}
                  onChange={(e) => setTakeaway(e.target.value)}
                />
                <Textarea
                  rows={2}
                  aria-label="Still unclear"
                  placeholder="Anything still unclear, to revisit (optional)"
                  value={confusion}
                  onChange={(e) => setConfusion(e.target.value)}
                />
              </Section>
            </>
          )}
          {log.error && (
            <Callout tone="bad">
              What you saved could not be loaded ({errorText(log.error)}). What
              you type now is still saved.
            </Callout>
          )}
          {err && <Callout tone="bad">{errorText(err)}</Callout>}
          <Card className="flex flex-wrap items-center gap-2 p-4">
            {les.status !== "done" ? (
              <Button
                variant="primary"
                onClick={() => done.mutate(true)}
                loading={done.isPending}
              >
                <CheckCircle2 className="h-4 w-4" /> Mark lesson done
              </Button>
            ) : (
              <Button
                variant="secondary"
                onClick={() => done.mutate(false)}
                loading={done.isPending}
              >
                Mark as not finished
              </Button>
            )}
            {les.status === "done" && les.n < count && (
              <Button
                variant="outline"
                onClick={() => nav(lessonHref(track.id, les.n + 1))}
              >
                Next: Lesson {les.n + 1} <ArrowRight className="h-4 w-4" />
              </Button>
            )}
            <span className="text-[12px] text-muted">
              Mark done saves everything above and adds this lesson to{" "}
              {track.dir}/progress.md.
            </span>
          </Card>
        </div>
      </div>
    </div>
  );
}
