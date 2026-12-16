// Notes for one week: list + CodeMirror markdown editor + live KaTeX preview. Autosaves to weekNN/notes/*.md.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import CodeMirror, { EditorView, type ReactCodeMirrorRef } from "@uiw/react-codemirror";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { languages } from "@codemirror/language-data";
import { AlertTriangle, Check, Columns2, Eye, FilePlus2, ImagePlus, Loader2, MessageCircleQuestion, NotebookPen, PencilLine } from "lucide-react";
import { api, ApiError, errorText } from "@/lib/api";
import { useStudio } from "@/lib/store";
import { basename, cn, weekDir } from "@/lib/utils";
import { Button, Callout, Dialog, EmptyState, Field, Input, Loading, Select, Tip } from "@/components/ui";
import { Markdown } from "@/components/Markdown";

interface NoteList {
  notes: { path: string; name: string; mtime: number; size: number }[];
  images: { path: string; name: string }[];
  templates: string[];
}

type SaveState = "saved" | "dirty" | "saving" | "conflict" | "error" | "held";

// Unsaved editor text survives reloads and closed tabs (per browser), until it reaches the disk.
interface Draft {
  text: string;
  ts: number;
}
const draftKey = (path: string) => `studio.draft.${path}`;
function readDraft(path: string): Draft | null {
  try {
    const raw = localStorage.getItem(draftKey(path));
    return raw ? (JSON.parse(raw) as Draft) : null;
  } catch {
    return null;
  }
}
function writeDraft(path: string, text: string) {
  try {
    localStorage.setItem(draftKey(path), JSON.stringify({ text, ts: Date.now() }));
  } catch {
    /* storage full or blocked: the autosave still runs */
  }
}
function clearDraft(path: string) {
  try {
    localStorage.removeItem(draftKey(path));
  } catch {
    /* ignore */
  }
}

function NewNoteDialog({ week, open, onOpenChange, onCreated }: { week: number; open: boolean; onOpenChange: (o: boolean) => void; onCreated: (p: string) => void }) {
  const [name, setName] = useState("");
  const [tpl, setTpl] = useState("blank");
  const create = useMutation({
    mutationFn: () => api.post<{ path: string }>("/api/notes/new", { week, name, template: tpl }),
    onSuccess: (r) => {
      onCreated(r.path);
      onOpenChange(false);
      setName("");
    },
  });
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="New note"
      description={`Saved as ${weekDir(week)}/notes/<name>.md`}
      footer={
        <Button variant="primary" onClick={() => create.mutate()} disabled={!name.trim()} loading={create.isPending}>
          Create
        </Button>
      }
    >
      <div className="space-y-3">
        <Field label="Name">
          <Input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. 04_jacobian_check" onKeyDown={(e) => e.key === "Enter" && name.trim() && create.mutate()} />
        </Field>
        <Field label="Template">
          <Select value={tpl} onChange={(e) => setTpl(e.target.value)} className="w-full">
            <option value="blank">Blank</option>
            <option value="derivation">Derivation (goal, given, derivation, numeric check)</option>
            <option value="paper">Paper notes (claim, method, numbers, what I'd test)</option>
            <option value="mistakes">Mistakes log (table)</option>
          </Select>
        </Field>
        {create.error && <Callout tone="bad">{errorText(create.error)}</Callout>}
      </div>
    </Dialog>
  );
}

function outlineOf(text: string) {
  return text
    .split("\n")
    .map((l, i) => ({ m: /^(#{1,3})\s+(.+)$/.exec(l), line: i }))
    .filter((x) => x.m)
    .map((x) => ({ level: x.m![1].length, title: x.m![2], line: x.line }));
}

export default function NotesWorkspace({ week }: { week: number }) {
  const qc = useQueryClient();
  const [sp, setSp] = useSearchParams();
  const askTutor = useStudio((s) => s.askTutor);
  const patchPage = useStudio((s) => s.patchPage);
  const theme = useStudio((s) => s.theme);
  const list = useQuery({ queryKey: ["notes", week], queryFn: () => api.get<NoteList>("/api/notes", { week }) });
  const fileParam = sp.get("file");
  const current = fileParam && fileParam.startsWith(`${weekDir(week)}/`) ? fileParam : list.data?.notes[0]?.path ?? null;

  const [text, setText] = useState("");
  const [mtime, setMtime] = useState<number | null>(null);
  const [state, setState] = useState<SaveState>("saved");
  const [conflict, setConflict] = useState<{ disk_text: string; disk_mtime: number } | null>(null);
  const [view, setView] = useState<"split" | "edit" | "preview">(() => (window.innerWidth > 1100 ? "split" : "edit"));
  const [newOpen, setNewOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const cmRef = useRef<ReactCodeMirrorRef>(null);
  const loadedFor = useRef<string | null>(null);
  // The editor is (re)created whenever text comes from disk, so loading a file is never an undoable
  // step: Ctrl+Z can't "undo the load" and leave an empty note that autosave would then write.
  const [editorKey, setEditorKey] = useState(0);
  const savedText = useRef("");
  const [draft, setDraft] = useState<Draft | null>(null);

  // load the file
  const file = useQuery({
    queryKey: ["note", current],
    queryFn: () => api.get<{ path: string; text: string; mtime: number }>("/api/notes/file", { path: current! }),
    enabled: !!current,
    refetchOnWindowFocus: false,
  });
  useEffect(() => {
    if (file.data && loadedFor.current !== file.data.path) {
      loadedFor.current = file.data.path;
      savedText.current = file.data.text;
      setText(file.data.text);
      setMtime(file.data.mtime);
      setState("saved");
      setEditorKey((k) => k + 1);
      const d = readDraft(file.data.path);
      setDraft(d && d.text !== file.data.text ? d : null);
      if (d && d.text === file.data.text) clearDraft(file.data.path);
    }
  }, [file.data]);
  const loaded = !!current && loadedFor.current === current && !file.isFetching;
  useEffect(() => {
    patchPage({ week, note_path: current ?? undefined });
  }, [week, current, patchPage]);

  const save = useCallback(
    async (force = false, explicit = false) => {
      if (!current) return;
      // never silently wipe a note: an empty editor over a non-empty file is only saved on Ctrl+S
      if (!explicit && !text.trim() && savedText.current.trim()) {
        setState("held");
        return;
      }
      setState("saving");
      try {
        const r = await api.put<{ mtime: number }>("/api/notes/file", { path: current, text, base_mtime: mtime, force });
        setMtime(r.mtime);
        savedText.current = text;
        clearDraft(current);
        setState("saved");
        setConflict(null);
        qc.invalidateQueries({ queryKey: ["notes", week] });
      } catch (e) {
        if (e instanceof ApiError && e.status === 409) {
          setConflict(e.detail as { disk_text: string; disk_mtime: number });
          setState("conflict");
        } else setState("error");
      }
    },
    [current, text, mtime, qc, week],
  );

  // autosave 1 s after the last keystroke
  useEffect(() => {
    if (state !== "dirty") return;
    const t = setTimeout(() => save(), 1000);
    return () => clearTimeout(t);
  }, [text, state, save]);

  // save on Ctrl+S
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        save(false, true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [save]);

  const insertAtCursor = (snippet: string) => {
    const v = cmRef.current?.view;
    if (!v) {
      setText((t) => t + snippet);
      setState("dirty");
      return;
    }
    const pos = v.state.selection.main.head;
    v.dispatch({ changes: { from: pos, insert: snippet }, selection: { anchor: pos + snippet.length } });
  };

  const upload = async (f: File) => {
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("week", String(week));
      fd.append("file", f);
      const r = await api.post<{ markdown_path: string }>("/api/notes/image", fd);
      insertAtCursor(`\n![${f.name.replace(/\.[^.]+$/, "")}](${r.markdown_path})\n`);
      qc.invalidateQueries({ queryKey: ["notes", week] });
    } finally {
      setUploading(false);
    }
  };

  const extensions = useMemo(
    () => [
      markdown({ base: markdownLanguage, codeLanguages: languages }),
      EditorView.lineWrapping,
      EditorView.domEventHandlers({
        paste(ev) {
          const img = [...(ev.clipboardData?.files ?? [])].find((f) => f.type.startsWith("image/"));
          if (img) {
            ev.preventDefault();
            upload(img);
            return true;
          }
          return false;
        },
        drop(ev) {
          const img = [...(ev.dataTransfer?.files ?? [])].find((f) => f.type.startsWith("image/"));
          if (img) {
            ev.preventDefault();
            upload(img);
            return true;
          }
          return false;
        },
      }),
    ],
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [week],
  );

  const outline = useMemo(() => outlineOf(text), [text]);
  const notesInText = useMemo(() => [...text.matchAll(/!\[[^\]]*\]\((img\/[^)]+)\)/g)].map((m) => `${weekDir(week)}/notes/${m[1]}`), [text, week]);

  if (list.isLoading) return <Loading />;
  const select = (p: string) => {
    if (state === "dirty") save();
    loadedFor.current = null;
    setSp((s) => {
      s.set("file", p);
      return s;
    });
  };

  return (
    <div className="flex h-full min-h-0 rounded-xl border border-line bg-surface overflow-hidden">
      {/* list */}
      <div className="hidden w-56 shrink-0 flex-col border-r border-line md:flex">
        <div className="flex items-center justify-between px-3 py-2.5 border-b border-line">
          <span className="text-[12px] font-semibold uppercase tracking-wide text-muted">Week {week} notes</span>
          <Tip content="New note">
            <Button size="icon" variant="ghost" onClick={() => setNewOpen(true)} aria-label="New note">
              <FilePlus2 className="h-4 w-4" />
            </Button>
          </Tip>
        </div>
        <div className="flex-1 overflow-auto p-1.5">
          {list.data?.notes.map((n) => (
            <button
              key={n.path}
              onClick={() => select(n.path)}
              className={cn("flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-left text-[13px]", n.path === current ? "bg-accent-soft text-accent" : "hover:bg-ink/[0.04]")}
            >
              <NotebookPen className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">{n.name.replace(/\.md$/, "")}</span>
            </button>
          ))}
          {!!outline.length && (
            <>
              <div className="px-2.5 pt-4 pb-1 text-[11px] font-semibold uppercase tracking-wide text-muted">Outline</div>
              {outline.map((o, i) => (
                <button
                  key={i}
                  className="block w-full truncate rounded px-2.5 py-1 text-left text-[12.5px] text-ink2 hover:bg-ink/[0.04] hover:text-ink"
                  style={{ paddingLeft: 10 + (o.level - 1) * 10 }}
                  onClick={() => {
                    const v = cmRef.current?.view;
                    if (!v) return;
                    const line = v.state.doc.line(o.line + 1);
                    v.dispatch({ selection: { anchor: line.from }, scrollIntoView: true });
                    v.focus();
                  }}
                >
                  {o.title}
                </button>
              ))}
            </>
          )}
        </div>
      </div>
      {/* editor */}
      <div className="flex min-w-0 flex-1 flex-col">
        {!current ? (
          <EmptyState icon={<NotebookPen />} title="No notes yet" action={<Button variant="primary" onClick={() => setNewOpen(true)}>New note</Button>}>
            Notes are markdown files with LaTeX math, saved in <code>{weekDir(week)}/notes/</code>.
          </EmptyState>
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-2 border-b border-line px-3 py-2">
              <span className="font-mono text-[12.5px] text-ink2 truncate">{basename(current)}</span>
              <SaveIndicator state={state} onRetry={() => save()} />
              <div className="ml-auto flex items-center gap-1">
                <label className="inline-flex">
                  <input type="file" accept="image/*" className="hidden" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
                  <span className="inline-flex h-7 cursor-pointer items-center gap-1.5 rounded-md px-2.5 text-[12.5px] text-ink2 hover:bg-ink/[0.06] hover:text-ink">
                    {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ImagePlus className="h-3.5 w-3.5" />} Photo
                  </span>
                </label>
                <div className="mx-1 h-5 w-px bg-line" />
                {(["edit", "split", "preview"] as const).map((v) => (
                  <Tip key={v} content={v === "edit" ? "Editor only" : v === "split" ? "Editor + preview" : "Preview only"}>
                    <Button size="icon" variant={view === v ? "subtle" : "ghost"} onClick={() => setView(v)} aria-label={v}>
                      {v === "edit" ? <PencilLine className="h-4 w-4" /> : v === "split" ? <Columns2 className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </Button>
                  </Tip>
                ))}
                <div className="mx-1 h-5 w-px bg-line" />
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    save();
                    askTutor({
                      question: "Check this note for mistakes (signs, frame directions, conventions). Point to the exact line; hints first.",
                      context: { week, note_path: current },
                      images: notesInText,
                    });
                  }}
                >
                  <MessageCircleQuestion className="h-3.5 w-3.5" /> Check with tutor
                </Button>
              </div>
            </div>
            {conflict && (
              <Callout tone="warn" className="m-3" title="This note changed on disk (e.g. edited in VS Code)">
                <div className="flex flex-wrap gap-2 mt-1.5">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => {
                      savedText.current = conflict.disk_text;
                      setText(conflict.disk_text);
                      setMtime(conflict.disk_mtime);
                      setConflict(null);
                      setState("saved");
                      setEditorKey((k) => k + 1);
                      if (current) clearDraft(current);
                    }}
                  >
                    Load the disk version (discard mine)
                  </Button>
                  <Button size="sm" variant="secondary" onClick={() => save(true)}>
                    Keep mine (overwrite disk)
                  </Button>
                </div>
              </Callout>
            )}
            {draft && (
              <Callout tone="info" className="m-3" title={`Unsaved text from ${new Date(draft.ts).toLocaleString()} was kept`}>
                <div>This tab was reloaded or closed before it could save. Restore that text, or keep what's on disk.</div>
                <div className="mt-1.5 flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => {
                      setText(draft.text);
                      setDraft(null);
                      setEditorKey((k) => k + 1);
                      setState("dirty");
                    }}
                  >
                    Restore unsaved text
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => {
                      if (current) clearDraft(current);
                      setDraft(null);
                    }}
                  >
                    Discard it
                  </Button>
                </div>
              </Callout>
            )}
            <div className={cn("grid min-h-0 flex-1", view === "split" ? "grid-cols-2" : "grid-cols-1")}>
              {view !== "preview" && (
                <div className="min-h-0 overflow-hidden border-r border-line">
                  {loaded ? (
                    <CodeMirror
                      key={`${current}:${editorKey}`}
                      ref={cmRef}
                      value={text}
                      height="100%"
                      theme={theme}
                      extensions={extensions}
                      basicSetup={{ foldGutter: false, highlightActiveLineGutter: false }}
                      onChange={(v) => {
                        setText(v);
                        setState("dirty");
                        if (current) writeDraft(current, v);
                      }}
                      className="h-full"
                    />
                  ) : (
                    <Loading label="Opening note…" />
                  )}
                </div>
              )}
              {view !== "edit" && (
                <div className="min-h-0 overflow-auto px-6 py-5">
                  <Markdown text={text} baseDir={`${weekDir(week)}/notes`} />
                </div>
              )}
            </div>
          </>
        )}
      </div>
      <NewNoteDialog week={week} open={newOpen} onOpenChange={setNewOpen} onCreated={(p) => { qc.invalidateQueries({ queryKey: ["notes", week] }); select(p); }} />
    </div>
  );
}

function SaveIndicator({ state, onRetry }: { state: SaveState; onRetry: () => void }) {
  if (state === "saved") return <span className="inline-flex items-center gap-1 text-[12px] text-muted"><Check className="h-3.5 w-3.5" /> Saved</span>;
  if (state === "saving" || state === "dirty") return <span className="inline-flex items-center gap-1 text-[12px] text-muted"><Loader2 className="h-3.5 w-3.5 animate-spin" /> Saving…</span>;
  if (state === "conflict") return <span className="inline-flex items-center gap-1 text-[12px] text-serious"><AlertTriangle className="h-3.5 w-3.5" /> Conflict</span>;
  if (state === "held")
    return (
      <span className="inline-flex items-center gap-1 text-[12px] text-serious" title="An empty note is never saved automatically, so a slip can't wipe it.">
        <AlertTriangle className="h-3.5 w-3.5" /> Note is empty — not auto-saved (Ctrl+S saves it empty)
      </span>
    );
  return (
    <button onClick={onRetry} className="inline-flex items-center gap-1 text-[12px] text-bad hover:underline">
      <AlertTriangle className="h-3.5 w-3.5" /> Not saved — retry
    </button>
  );
}
