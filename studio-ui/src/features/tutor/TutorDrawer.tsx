// Right-side tutor panel: per-week conversations with Claude (via your Claude Code login), read-only tools.
import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen, Bot, Code2, History, ImagePlus, MessageCircleQuestion, NotebookPen, Plus, Send, Sparkles, Square, Trash2, Video, X,
} from "lucide-react";
import { api, errorText } from "@/lib/api";
import { type PageContext, useStudio } from "@/lib/store";
import type { Conversation } from "@/lib/types";
import { cn, relTime } from "@/lib/utils";
import { Badge, Button, Callout, Textarea, Tip } from "@/components/ui";
import { LiveView, MessageView, useLive } from "./Chat";

interface Status {
  found: boolean;
  claude_path: string | null;
  version: string | null;
  effort: string;
  model: string;
}

const QUICK = [
  { label: "Explain this", q: "Explain what I'm looking at, step by step." },
  { label: "Why is my test failing?", q: "Why are my failing tests failing? Hints first, point to the exact line.", tests: true },
  { label: "Quiz me", q: "Quiz me with 3 short questions on this, one at a time. Wait for my answer before the next." },
  { label: "Next step?", q: "What's the single next thing I should do for this week's artifact?" },
];

function ContextChips({ ctx, setCtx }: { ctx: PageContext; setCtx: (c: PageContext) => void }) {
  const chips: { key: keyof PageContext; icon: React.ReactNode; label: string }[] = [];
  if (ctx.week) chips.push({ key: "week", icon: <Sparkles className="h-3 w-3" />, label: `Week ${ctx.week}${ctx.exercise ? ` · ${ctx.exercise}` : ""}` });
  if (ctx.selection?.book) chips.push({ key: "selection", icon: <BookOpen className="h-3 w-3" />, label: `${ctx.selection.book} p. ${ctx.selection.page}${ctx.selection.text ? " + selection" : ""}` });
  else if (ctx.selection?.text) chips.push({ key: "selection", icon: <BookOpen className="h-3 w-3" />, label: "selected text" });
  if (ctx.lecture) chips.push({ key: "lecture", icon: <Video className="h-3 w-3" />, label: `Lecture ${ctx.lecture}` });
  if (ctx.include_tests) chips.push({ key: "include_tests", icon: <Code2 className="h-3 w-3" />, label: "test results" });
  if (ctx.note_path) chips.push({ key: "note_path", icon: <NotebookPen className="h-3 w-3" />, label: ctx.note_path.split("/").pop()! });
  if (ctx.include_robot) chips.push({ key: "include_robot", icon: <Bot className="h-3 w-3" />, label: "arm state" });
  if (ctx.fk) chips.push({ key: "fk", icon: <Bot className="h-3 w-3" />, label: "FK comparison" });
  if (!chips.length) return null;
  return (
    <div className="flex flex-wrap gap-1">
      {chips.map((c) => (
        <span key={c.key} className="inline-flex items-center gap-1 rounded-full border border-line bg-raised pl-2 pr-1 py-0.5 text-[11.5px] text-ink2">
          {c.icon}
          {c.label}
          <button onClick={() => setCtx({ ...ctx, [c.key]: undefined, ...(c.key === "week" ? { exercise: undefined } : {}) })} aria-label={`Remove ${c.label}`} className="rounded-full p-0.5 hover:bg-ink/10">
            <X className="h-3 w-3" />
          </button>
        </span>
      ))}
    </div>
  );
}

export function TutorDrawer() {
  const qc = useQueryClient();
  const { page, setTutorOpen, tutorRequest, clearTutorRequest } = useStudio();
  const weeks = useQuery({ queryKey: ["weeks"], queryFn: () => api.get<{ current: number }>("/api/weeks") });
  const week = page.week ?? weeks.data?.current;
  const status = useQuery({ queryKey: ["tutor-status"], queryFn: () => api.get<Status>("/api/tutor/status"), staleTime: 60_000 });
  const convs = useQuery({ queryKey: ["convs"], queryFn: () => api.get<{ conversations: Conversation[] }>("/api/tutor/conversations") });
  const [cid, setCid] = useState<string | null>(null);
  const [showList, setShowList] = useState(false);
  const conv = useQuery({ queryKey: ["conv", cid], queryFn: () => api.get<Conversation>(`/api/tutor/conversations/${cid}`), enabled: !!cid });
  const [input, setInput] = useState("");
  const [ctx, setCtx] = useState<PageContext>(page);
  const [images, setImages] = useState<string[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const taRef = useRef<HTMLTextAreaElement>(null);

  // follow the page context unless the user edited the chips for this question
  useEffect(() => {
    setCtx(page);
  }, [page]);

  // pick the most recent conversation of this week
  useEffect(() => {
    if (cid || !convs.data) return;
    const c = convs.data.conversations.find((x) => x.week === week);
    if (c) setCid(c.id);
  }, [convs.data, week, cid]);

  const [live, setLive] = useLive(cid);
  const running = !!live || !!conv.data?.running;


  // block body: newer browsers return a Promise from scrollIntoView, and an effect must return nothing or a cleanup function
  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [conv.data?.messages?.length, live?.text, live?.tools.length]);

  const send = useMutation({
    mutationFn: async ({ q, c, imgs }: { q: string; c: PageContext; imgs: string[] }) => {
      let id = cid;
      if (!id) {
        const nc = await api.post<Conversation>("/api/tutor/conversations", { week: c.week ?? week ?? null });
        id = nc.id;
        setCid(id);
      }
      setLive({ text: "", tools: [] });
      await api.post(`/api/tutor/conversations/${id}/ask`, { question: q, context: c, images: imgs });
      return id;
    },
    onSuccess: (id) => {
      setInput("");
      setImages([]);
      setErr(null);
      qc.invalidateQueries({ queryKey: ["conv", id] });
      qc.invalidateQueries({ queryKey: ["convs"] });
    },
    onError: (e) => {
      setLive(null);
      setErr(errorText(e));
    },
  });

  const submit = (q = input, c = ctx, imgs = images) => {
    if (!q.trim() || running) return;
    send.mutate({ q: q.trim(), c: { ...c, week: c.week ?? week }, imgs });
  };

  // requests from elsewhere in the app ("Ask tutor" buttons)
  useEffect(() => {
    if (!tutorRequest) return;
    const c = { ...page, ...(tutorRequest.context ?? {}) };
    setCtx(c);
    if (tutorRequest.images) setImages(tutorRequest.images);
    if (tutorRequest.question) {
      if (running) setInput(tutorRequest.question);
      else submit(tutorRequest.question, c, tutorRequest.images ?? []);
    } else taRef.current?.focus();
    clearTutorRequest();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tutorRequest]);

  const uploadImage = async (f: File) => {
    const fd = new FormData();
    fd.append("week", String(week ?? 1));
    fd.append("file", f);
    const r = await api.post<{ path: string }>("/api/notes/image", fd);
    setImages((x) => [...x, r.path]);
  };

  const delConv = useMutation({
    mutationFn: (id: string) => api.del(`/api/tutor/conversations/${id}`),
    onSuccess: (_r, id) => {
      if (id === cid) setCid(null);
      qc.invalidateQueries({ queryKey: ["convs"] });
    },
  });

  const list = useMemo(() => convs.data?.conversations ?? [], [convs.data]);
  const msgs = conv.data?.messages ?? [];

  return (
    <aside className="flex w-[420px] max-w-[92vw] shrink-0 flex-col border-l border-line bg-surface animate-slide-in" aria-label="Tutor">
      <div className="flex items-center gap-2 border-b border-line px-3 h-12">
        <MessageCircleQuestion className="h-4 w-4 text-accent" />
        <div className="min-w-0 flex-1">
          <div className="truncate text-[13.5px] font-semibold">{conv.data?.title ?? "Tutor"}</div>
          <div className="truncate text-[11px] text-muted">
            {status.data?.found ? `Claude Code ${status.data.version?.split(" ")[0] ?? ""} · read-only · effort ${status.data.effort}` : "checking Claude Code…"}
          </div>
        </div>
        <Tip content="Conversations"><Button size="icon" variant={showList ? "subtle" : "ghost"} onClick={() => setShowList(!showList)} aria-label="Conversations"><History className="h-4 w-4" /></Button></Tip>
        <Tip content="New conversation"><Button size="icon" variant="ghost" onClick={() => { setCid(null); setShowList(false); setLive(null); taRef.current?.focus(); }} aria-label="New conversation"><Plus className="h-4 w-4" /></Button></Tip>
        <Tip content="Close (Ctrl+/)"><Button size="icon" variant="ghost" onClick={() => setTutorOpen(false)} aria-label="Close tutor"><X className="h-4 w-4" /></Button></Tip>
      </div>

      {showList ? (
        <div className="min-h-0 flex-1 overflow-auto p-2">
          {!list.length && <div className="p-4 text-[13px] text-muted">No conversations yet.</div>}
          {list.map((c) => (
            <div key={c.id} className={cn("group flex items-center gap-2 rounded-lg px-2.5 py-2", c.id === cid ? "bg-accent-soft" : "hover:bg-ink/[0.04]")}>
              <button className="min-w-0 flex-1 text-left" onClick={() => { setCid(c.id); setShowList(false); }}>
                <div className="truncate text-[13px] font-medium">{c.title}</div>
                <div className="text-[11px] text-muted">{c.week ? `Week ${c.week} · ` : ""}{relTime(c.updated)}</div>
              </button>
              <button className="opacity-0 group-hover:opacity-100" onClick={() => delConv.mutate(c.id)} aria-label="Delete conversation"><Trash2 className="h-3.5 w-3.5 text-muted hover:text-bad" /></button>
            </div>
          ))}
        </div>
      ) : (
        <div className="min-h-0 flex-1 overflow-auto px-4 py-3 space-y-4">
          {status.data && !status.data.found && (
            <Callout tone="warn" title="Claude Code not found">
              The tutor runs your installed Claude Code with your subscription login. Install Claude Code (or the VS Code extension), sign in once by running <code>claude</code> in a terminal, or set its path in Settings.
            </Callout>
          )}
          {!msgs.length && !live && (
            <div className="space-y-3 pt-2">
              <div className="text-[13.5px] text-ink2">
                Ask anything about this week, a page you're reading, your code or a failing test. The tutor reads your notes, code and results (read-only) and gives <b>hints first</b>.
              </div>
              <div className="grid grid-cols-2 gap-1.5">
                {QUICK.map((qk) => (
                  <button key={qk.label} className="rounded-lg border border-line px-2.5 py-2 text-left text-[12.5px] hover:border-accent/40 hover:bg-accent-soft/40" onClick={() => submit(qk.q, { ...ctx, include_tests: qk.tests || ctx.include_tests })}>
                    {qk.label}
                  </button>
                ))}
              </div>
            </div>
          )}
          {msgs.map((m) => (
            <MessageView key={m.id} m={m} week={conv.data?.week ?? week} />
          ))}
          {live && <LiveView live={live} />}
          {err && <Callout tone="bad">{err}</Callout>}
          <div ref={endRef} />
        </div>
      )}

      <div className="border-t border-line p-3 space-y-2">
        <ContextChips ctx={ctx} setCtx={setCtx} />
        {!!images.length && (
          <div className="flex flex-wrap gap-1">
            {images.map((p) => (
              <Badge key={p} tone="accent">📎 {p.split("/").pop()}<button onClick={() => setImages((x) => x.filter((y) => y !== p))} aria-label="remove"><X className="h-3 w-3" /></button></Badge>
            ))}
          </div>
        )}
        <div className="relative">
          <Textarea
            ref={taRef}
            rows={3}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submit();
              }
            }}
            onPaste={(e) => {
              const f = [...e.clipboardData.files].find((x) => x.type.startsWith("image/"));
              if (f) {
                e.preventDefault();
                uploadImage(f);
              }
            }}
            placeholder={running ? "Answering…" : "Ask a question (Enter to send, Shift+Enter for a new line)"}
            className="pr-24"
          />
          <div className="absolute bottom-2 right-2 flex items-center gap-1">
            <label className="cursor-pointer rounded-md p-1.5 text-ink2 hover:bg-ink/[0.06]" title="Attach a photo of your work">
              <input type="file" accept="image/*" className="hidden" onChange={(e) => e.target.files?.[0] && uploadImage(e.target.files[0])} />
              <ImagePlus className="h-4 w-4" />
            </label>
            {running ? (
              <Button size="icon" variant="outline" onClick={() => cid && api.post(`/api/tutor/conversations/${cid}/stop`)} aria-label="Stop"><Square className="h-3.5 w-3.5" /></Button>
            ) : (
              <Button size="icon" variant="primary" onClick={() => submit()} disabled={!input.trim()} aria-label="Send"><Send className="h-3.5 w-3.5" /></Button>
            )}
          </div>
        </div>
        <div className="text-[11px] text-muted">Uses your Claude subscription via Claude Code · can read the repo, can't edit files or move the arm.</div>
      </div>
    </aside>
  );
}
