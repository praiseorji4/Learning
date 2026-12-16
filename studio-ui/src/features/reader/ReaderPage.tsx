// PDF reader: pdf.js canvas + selectable text layer, lazy page rendering, outline/sections/bookmarks,
// search, highlights, selection menu (Ask tutor · Add to notes · Highlight · Copy), remembered position.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as pdfjs from "pdfjs-dist";
import type { PDFDocumentProxy } from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import {
  ArrowLeft, Bookmark, BookmarkPlus, CheckCircle2, ChevronLeft, ChevronRight, Clapperboard, Copy, Highlighter, ListTree, MessageCircleQuestion, Minus, NotebookPen, PanelLeft, Plus, Search, Trash2, X,
} from "lucide-react";
import { MarkButton, VideosDialog, useStudyLog, useVideos, type SectionVideo } from "@/features/study/study";
import { api, apiUrl, errorText } from "@/lib/api";
import { useStudio } from "@/lib/store";
import type { Book, OutlineItem } from "@/lib/types";
import { weekDir } from "@/lib/utils";
import { Button, Callout, Input, Loading, Tabs, TabsContent, TabsList, TabsTrigger, Tip } from "@/components/ui";

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl;

interface Marks {
  bookmarks: { id: number; page: number; label: string }[];
  highlights: { id: number; page: number; rects: number[][]; text: string; color: string }[];
}

interface PageSize {
  w: number;
  h: number;
}

function PdfPage({
  doc, n, scale, size, highlights, onVisible, registerEl,
}: {
  doc: PDFDocumentProxy;
  n: number;
  scale: number;
  size: PageSize;
  highlights: Marks["highlights"];
  onVisible: (n: number, ratio: number) => void;
  registerEl: (n: number, el: HTMLDivElement | null) => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const textRef = useRef<HTMLDivElement>(null);
  const [near, setNear] = useState(false);
  const renderedAt = useRef<number | null>(null);

  useEffect(() => {
    const el = ref.current!;
    registerEl(n, el);
    const io = new IntersectionObserver(
      (es) => {
        for (const e of es) {
          if (e.isIntersecting) setNear(true);
          onVisible(n, e.intersectionRatio);
        }
      },
      { rootMargin: "800px 0px", threshold: [0, 0.25, 0.5, 0.75, 1] },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      registerEl(n, null);
    };
  }, [n, onVisible, registerEl]);

  useEffect(() => {
    if (!near || renderedAt.current === scale) return;
    let cancelled = false;
    let task: { cancel: () => void } | null = null;
    (async () => {
      const page = await doc.getPage(n);
      const canvas = canvasRef.current;
      if (cancelled || !canvas) return;
      const viewport = page.getViewport({ scale });
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(viewport.width * dpr);
      canvas.height = Math.floor(viewport.height * dpr);
      canvas.style.width = `${viewport.width}px`;
      canvas.style.height = `${viewport.height}px`;
      const ctx = canvas.getContext("2d")!;
      const rt = page.render({ canvasContext: ctx, viewport, transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : undefined });
      task = rt;
      await rt.promise.catch(() => {});
      const tl = textRef.current;
      if (cancelled || !tl) return;
      tl.innerHTML = "";
      tl.style.setProperty("--scale-factor", String(scale));
      const layer = new pdfjs.TextLayer({ textContentSource: page.streamTextContent(), container: tl, viewport });
      await layer.render().catch(() => {});
      renderedAt.current = scale;
    })().catch(() => {
      // the document was closed while this page was still rendering (you left the book): nothing to do
    });
    return () => {
      cancelled = true;
      task?.cancel();
    };
  }, [near, scale, doc, n]);

  const pageHl = highlights.filter((h) => h.page === n);
  return (
    <div
      ref={ref}
      data-page={n}
      className="relative mx-auto mb-4 bg-white shadow-card ring-1 ring-black/5"
      style={{ width: size.w * scale, height: size.h * scale }}
    >
      <canvas ref={canvasRef} className="absolute inset-0" />
      {pageHl.map((h) =>
        h.rects.map((r, i) => (
          <div
            key={`${h.id}-${i}`}
            className="absolute z-[1] rounded-[2px] mix-blend-multiply"
            style={{ left: `${r[0] * 100}%`, top: `${r[1] * 100}%`, width: `${r[2] * 100}%`, height: `${r[3] * 100}%`, background: "rgba(250,178,25,0.38)" }}
            title={h.text}
          />
        )),
      )}
      <div ref={textRef} className="textLayer" />
      <div className="absolute -left-12 top-1 text-[11px] text-muted tabular select-none">{n}</div>
    </div>
  );
}

function OutlineTree({ items, go, depth = 0 }: { items: OutlineItem[]; go: (p: number) => void; depth?: number }) {
  return (
    <ul>
      {items.map((it, i) => (
        <li key={i}>
          <button
            disabled={!it.page}
            onClick={() => it.page && go(it.page)}
            className="flex w-full items-baseline gap-2 rounded px-2 py-1 text-left text-[12.5px] hover:bg-ink/[0.05]"
            style={{ paddingLeft: 8 + depth * 12 }}
          >
            <span className="flex-1">{it.title}</span>
            {it.page && <span className="text-[11px] text-muted tabular">{it.page}</span>}
          </button>
          {!!it.children?.length && <OutlineTree items={it.children} go={go} depth={depth + 1} />}
        </li>
      ))}
    </ul>
  );
}

export default function ReaderPage() {
  const { book: bookId = "" } = useParams();
  const [sp] = useSearchParams();
  const qc = useQueryClient();
  const askTutor = useStudio((s) => s.askTutor);
  const patchPage = useStudio((s) => s.patchPage);
  const pageCtxWeek = useStudio((s) => s.page.week);

  const lib = useQuery({ queryKey: ["library"], queryFn: () => api.get<{ books: Book[] }>("/api/library") });
  const book = lib.data?.books.find((b) => b.id === bookId);
  const outline = useQuery({
    queryKey: ["outline", bookId],
    queryFn: () => api.get<{ pages: number; labels: string[]; outline: OutlineItem[] }>(`/api/library/${bookId}/outline`),
    enabled: !!book?.available,
  });
  const marks = useQuery({ queryKey: ["marks", bookId], queryFn: () => api.get<Marks>(`/api/library/${bookId}/marks`) });
  const weeks = useQuery({ queryKey: ["weeks"], queryFn: () => api.get<{ current: number }>("/api/weeks") });

  const [doc, setDoc] = useState<PDFDocumentProxy | null>(null);
  const [size, setSize] = useState<PageSize>({ w: 612, h: 792 });
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [scale, setScale] = useState(() => Number(localStorage.getItem(`studio.zoom.${bookId}`) ?? 0) || 0);
  const [page, setPage] = useState(1);
  const [sidebar, setSidebar] = useState(true);
  const [pageInput, setPageInput] = useState("1");
  const [menu, setMenu] = useState<{ x: number; y: number; text: string; page: number; rects: number[][] } | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<{ page: number; snippet: string }[] | null>(null);
  const [searching, setSearching] = useState(false);

  const scroller = useRef<HTMLDivElement>(null);
  const pageEls = useRef(new Map<number, HTMLDivElement>());
  const visible = useRef(new Map<number, number>());
  const initialPage = useRef<number>(Number(sp.get("page")) || 0);

  // open the document
  useEffect(() => {
    if (!book?.available) return;
    let alive = true;
    setDoc(null);
    const task = pdfjs.getDocument({ url: apiUrl(`/api/library/${bookId}/file`), isEvalSupported: false });
    task.promise
      .then(async (d) => {
        if (!alive) return;
        const p1 = await d.getPage(1);
        const vp = p1.getViewport({ scale: 1 });
        setSize({ w: vp.width, h: vp.height });
        setDoc(d);
        if (!initialPage.current) initialPage.current = book.last?.page ?? 1;
      })
      .catch((e) => alive && setLoadErr(String(e?.message ?? e)));
    return () => {
      alive = false;
      task.destroy();
    };
  }, [bookId, book?.available, book?.last?.page]);

  // fit width by default
  useEffect(() => {
    if (!doc || scale) return;
    const w = scroller.current?.clientWidth ?? 900;
    setScale(Math.max(0.6, Math.min(2.2, (w - 96) / size.w)));
  }, [doc, scale, size.w]);

  const goTo = useCallback((n: number, smooth = false) => {
    const el = pageEls.current.get(n);
    if (el && scroller.current) scroller.current.scrollTo({ top: el.offsetTop - 12, behavior: smooth ? "smooth" : "auto" });
  }, []);

  // initial jump + ?page= changes
  useEffect(() => {
    if (!doc || !scale) return;
    const target = Number(sp.get("page")) || initialPage.current || 1;
    requestAnimationFrame(() => goTo(Math.min(Math.max(1, target), doc.numPages)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [doc, scale > 0, sp.get("page")]);

  const onVisible = useCallback((n: number, r: number) => {
    if (r > 0) visible.current.set(n, r);
    else visible.current.delete(n);
    let best = 0,
      bestR = -1;
    visible.current.forEach((v, k) => {
      if (v > bestR || (v === bestR && k < best)) {
        best = k;
        bestR = v;
      }
    });
    if (best) setPage(best);
  }, []);
  const registerEl = useCallback((n: number, el: HTMLDivElement | null) => {
    if (el) pageEls.current.set(n, el);
    else pageEls.current.delete(n);
  }, []);

  // remember position + tell the tutor which page is open
  useEffect(() => {
    setPageInput(String(page));
    patchPage({ selection: { book: bookId, page } });
    const t = setTimeout(() => api.put(`/api/library/${bookId}/position`, { page, zoom: scale }).catch(() => {}), 800);
    return () => clearTimeout(t);
  }, [page, bookId, scale, patchPage]);

  useEffect(() => {
    if (scale) localStorage.setItem(`studio.zoom.${bookId}`, String(scale));
  }, [scale, bookId]);

  // keep the current page in view when zooming
  const zoom = (f: number) => {
    const p = page;
    setScale((s) => Math.max(0.4, Math.min(4, +(s * f).toFixed(3))));
    setTimeout(() => goTo(p), 60);
  };

  // selection menu
  const onMouseUp = () => {
    const sel = window.getSelection();
    const text = sel?.toString().trim() ?? "";
    if (!sel || !text || sel.rangeCount === 0) return setMenu(null);
    const range = sel.getRangeAt(0);
    const pageEl = (range.startContainer.parentElement as HTMLElement | null)?.closest("[data-page]") as HTMLElement | null;
    if (!pageEl) return setMenu(null);
    const pr = pageEl.getBoundingClientRect();
    const rects = [...range.getClientRects()]
      .filter((r) => r.width > 1 && r.height > 1)
      .map((r) => [(r.left - pr.left) / pr.width, (r.top - pr.top) / pr.height, r.width / pr.width, r.height / pr.height]);
    const last = range.getBoundingClientRect();
    setMenu({ x: last.left + last.width / 2, y: last.top, text, page: Number(pageEl.dataset.page), rects });
    patchPage({ selection: { book: bookId, page: Number(pageEl.dataset.page), text } });
  };

  const flash = (m: string) => {
    setToast(m);
    setTimeout(() => setToast(null), 2200);
  };
  const addHighlight = useMutation({
    mutationFn: (m: NonNullable<typeof menu>) => api.post(`/api/library/${bookId}/highlights`, { page: m.page, rects: m.rects, text: m.text }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["marks", bookId] }),
  });
  const addBookmark = useMutation({
    mutationFn: () => api.post(`/api/library/${bookId}/bookmarks`, { page, label: outline.data?.labels?.[page - 1] ? `p. ${outline.data.labels[page - 1]}` : "" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["marks", bookId] }),
  });
  const del = useMutation({
    mutationFn: (p: string) => api.del(p),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["marks", bookId] }),
  });
  const noteWeek = pageCtxWeek ?? weeks.data?.current ?? 1;
  const addToNotes = async (m: NonNullable<typeof menu>) => {
    const label = outline.data?.labels?.[m.page - 1];
    const cite = `[${book?.short ?? bookId} p. ${label ?? m.page}](studio://read/${bookId}?page=${m.page})`;
    const quote = "> " + m.text.replace(/\s*\n\s*/g, " ").trim();
    await api.post("/api/notes/append", { path: `${weekDir(noteWeek)}/notes/reading.md`, text: `${quote}\n>\n> — ${cite}\n` });
    flash(`Added to ${weekDir(noteWeek)}/notes/reading.md`);
  };

  // search across all pages (text content)
  const search = async () => {
    if (!doc || !query.trim()) return;
    setSearching(true);
    const q = query.toLowerCase();
    const out: { page: number; snippet: string }[] = [];
    for (let i = 1; i <= doc.numPages && out.length < 200; i++) {
      const tc = await (await doc.getPage(i)).getTextContent();
      const t = tc.items.map((it) => ("str" in it ? it.str : "")).join(" ");
      const idx = t.toLowerCase().indexOf(q);
      if (idx >= 0) out.push({ page: i, snippet: t.slice(Math.max(0, idx - 50), idx + q.length + 60) });
    }
    setHits(out);
    setSearching(false);
  };

  const sections = useMemo(() => Object.entries(book?.sections ?? {}).sort((a, b) => a[1] - b[1]), [book]);
  const chapters = useMemo(() => Object.entries(book?.chapters ?? {}).sort((a, b) => a[1].page - b[1].page), [book]);
  // Section videos and what's been read, for the Sections tab
  const vids = useVideos(bookId);
  const readLog = useStudyLog(bookId);
  const [openVideos, setOpenVideos] = useState<{ title: string; videos: SectionVideo[] } | null>(null);
  const videosOf = (sec: string) => (vids.data?.videos ?? []).filter((v) => v.book === bookId && v.section === sec);
  const readOf = (sec: string) => readLog.data?.entries.find((e) => e.ref === sec);

  if (lib.isLoading) return <Loading />;
  if (!book) return <div className="p-8"><Callout tone="bad">Unknown book “{bookId}”.</Callout></div>;
  if (!book.available) return <div className="p-8"><Callout tone="bad" title="PDF not found">Expected at <code>{book.path ?? "see references/library.yaml"}</code>.</Callout></div>;

  const label = outline.data?.labels?.[page - 1];
  return (
    <div className="flex h-full min-h-0">
      {sidebar && (
        <aside className="hidden w-72 shrink-0 flex-col border-r border-line bg-surface lg:flex">
          <Tabs defaultValue={sections.length ? "sections" : "outline"} className="flex min-h-0 flex-1 flex-col">
            <TabsList className="px-2">
              <TabsTrigger value="outline"><ListTree className="h-3.5 w-3.5" /> Contents</TabsTrigger>
              {!!sections.length && <TabsTrigger value="sections">Sections</TabsTrigger>}
              <TabsTrigger value="marks"><Bookmark className="h-3.5 w-3.5" /> Marks</TabsTrigger>
              <TabsTrigger value="search"><Search className="h-3.5 w-3.5" /></TabsTrigger>
            </TabsList>
            <TabsContent value="outline" className="min-h-0 flex-1 overflow-auto p-1.5">
              {outline.data?.outline?.length ? <OutlineTree items={outline.data.outline} go={(p) => goTo(p, true)} /> : <div className="p-3 text-[12.5px] text-muted">This PDF has no table of contents.</div>}
            </TabsContent>
            <TabsContent value="sections" className="min-h-0 flex-1 overflow-auto p-1.5">
              {chapters.map(([k, ch]) => (
                <div key={k}>
                  <button className="w-full rounded px-2 py-1 text-left text-[12.5px] font-semibold hover:bg-ink/[0.05]" onClick={() => goTo(ch.page, true)}>
                    {/^\d+$/.test(k) ? `${k}. ` : `App. ${k}: `}{ch.title}
                  </button>
                  {sections.filter(([s]) => s.split(".")[0] === k).map(([s, p]) => {
                    const vs = videosOf(s);
                    const r = readOf(s);
                    const title = book.section_titles?.[s] ?? "";
                    return (
                      <div key={s} className="group flex items-center gap-1 rounded pl-3 pr-1 hover:bg-ink/[0.05]">
                        <button className="flex min-w-0 flex-1 items-center gap-1.5 py-0.5 text-left text-[12.5px] text-ink" onClick={() => goTo(p, true)}>
                          {r?.status === "done" ? <CheckCircle2 className="h-3 w-3 shrink-0 text-good" aria-label="read" /> : <span className="w-3 shrink-0" />}
                          <span className="truncate">§{s} {title && <span className="text-ink2">{title}</span>}</span>
                        </button>
                        {!!vs.length && (
                          <Tip content={`${vs.length} section video${vs.length > 1 ? "s" : ""}: watch before reading`}>
                            <button className="grid h-5 w-5 place-items-center text-accent" onClick={() => setOpenVideos({ title: `§${s} ${title}`, videos: vs })} aria-label={`Videos for section ${s}`}>
                              <Clapperboard className="h-3.5 w-3.5" />
                            </button>
                          </Tip>
                        )}
                        <span className="w-6 text-right text-[11px] text-muted tabular">{p}</span>
                        <MarkButton size="icon" className="h-5 w-5 opacity-0 group-hover:opacity-100 focus:opacity-100" kind={bookId!} ref_={s} label={`§${s} ${title}`} status={r?.status ?? "todo"} takeaway={r?.takeaway} confusion={r?.confusion} />
                      </div>
                    );
                  })}
                </div>
              ))}
            </TabsContent>
            <TabsContent value="marks" className="min-h-0 flex-1 overflow-auto p-2 space-y-3">
              <Button size="sm" variant="outline" className="w-full justify-center" onClick={() => addBookmark.mutate()}>
                <BookmarkPlus className="h-3.5 w-3.5" /> Bookmark page {page}
              </Button>
              {marks.data?.bookmarks.map((b) => (
                <div key={b.id} className="group flex items-center gap-2 rounded px-2 py-1 text-[12.5px] hover:bg-ink/[0.05]">
                  <Bookmark className="h-3.5 w-3.5 text-accent" />
                  <button className="flex-1 text-left" onClick={() => goTo(b.page, true)}>Page {b.page} {b.label && <span className="text-muted">({b.label})</span>}</button>
                  <button className="opacity-0 group-hover:opacity-100" onClick={() => del.mutate(`/api/library/bookmarks/${b.id}`)} aria-label="Delete bookmark"><Trash2 className="h-3.5 w-3.5 text-muted" /></button>
                </div>
              ))}
              {!!marks.data?.highlights.length && <div className="pt-2 text-[11px] font-semibold uppercase tracking-wide text-muted">Highlights</div>}
              {marks.data?.highlights.map((h) => (
                <div key={h.id} className="group rounded-lg border border-line p-2 text-[12px]">
                  <button className="block text-left text-ink2 line-clamp-3 hover:text-ink" onClick={() => goTo(h.page, true)}>
                    <span className="mr-1 rounded bg-warn/30 px-1 text-[10.5px] text-ink">p. {h.page}</span>
                    {h.text}
                  </button>
                  <button className="mt-1 hidden text-[11px] text-muted hover:text-bad group-hover:block" onClick={() => del.mutate(`/api/library/highlights/${h.id}`)}>remove</button>
                </div>
              ))}
            </TabsContent>
            <TabsContent value="search" className="min-h-0 flex-1 overflow-auto p-2">
              <form onSubmit={(e) => (e.preventDefault(), search())} className="flex gap-1.5">
                <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search this PDF" className="h-8" />
                <Button size="sm" variant="secondary" type="submit" loading={searching}>Go</Button>
              </form>
              {hits && <div className="mt-2 text-[11.5px] text-muted">{hits.length} page{hits.length === 1 ? "" : "s"}</div>}
              {hits?.map((h) => (
                <button key={h.page} className="mt-1 block w-full rounded px-2 py-1.5 text-left text-[12px] hover:bg-ink/[0.05]" onClick={() => goTo(h.page, true)}>
                  <span className="font-semibold tabular">p. {h.page}</span> <span className="text-ink2">…{h.snippet}…</span>
                </button>
              ))}
            </TabsContent>
          </Tabs>
        </aside>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex flex-wrap items-center gap-1.5 border-b border-line bg-surface px-3 py-1.5">
          <Link to="/library"><Button variant="ghost" size="icon" aria-label="Back to library"><ArrowLeft className="h-4 w-4" /></Button></Link>
          <Tip content="Toggle sidebar"><Button variant="ghost" size="icon" onClick={() => setSidebar(!sidebar)} aria-label="Toggle sidebar"><PanelLeft className="h-4 w-4" /></Button></Tip>
          <div className="min-w-0 px-1">
            <div className="truncate text-[13px] font-semibold">{book.title}</div>
          </div>
          <div className="ml-auto flex items-center gap-1">
            <Button variant="ghost" size="icon" onClick={() => goTo(Math.max(1, page - 1))} aria-label="Previous page"><ChevronLeft className="h-4 w-4" /></Button>
            <form onSubmit={(e) => (e.preventDefault(), goTo(Math.min(doc?.numPages ?? 1, Math.max(1, Number(pageInput) || 1))))}>
              <Input value={pageInput} onChange={(e) => setPageInput(e.target.value)} className="h-7 w-14 text-center tabular" aria-label="PDF page" />
            </form>
            <span className="text-[12px] text-ink2 tabular whitespace-nowrap">/ {doc?.numPages ?? "…"}{label && label !== String(page) && <span className="text-muted"> · printed p. {label}</span>}</span>
            <Button variant="ghost" size="icon" onClick={() => goTo(Math.min(doc?.numPages ?? 1, page + 1))} aria-label="Next page"><ChevronRight className="h-4 w-4" /></Button>
            <div className="mx-1 h-5 w-px bg-line" />
            <Button variant="ghost" size="icon" onClick={() => zoom(1 / 1.15)} aria-label="Zoom out"><Minus className="h-4 w-4" /></Button>
            <span className="w-12 text-center text-[12px] tabular text-ink2">{Math.round(scale * 100)}%</span>
            <Button variant="ghost" size="icon" onClick={() => zoom(1.15)} aria-label="Zoom in"><Plus className="h-4 w-4" /></Button>
            <Button variant="ghost" size="sm" onClick={() => { setScale(0); }}>Fit</Button>
            <div className="mx-1 h-5 w-px bg-line" />
            <Button
              size="sm"
              variant="outline"
              onClick={() => askTutor({ question: `Explain the key ideas on this page (${book.short}, PDF p. ${page}) and how they apply to the SO-101.`, context: { selection: { book: bookId, page } } })}
            >
              <MessageCircleQuestion className="h-3.5 w-3.5" /> Explain page
            </Button>
          </div>
        </div>
        <div ref={scroller} className="relative min-h-0 flex-1 overflow-auto bg-plane px-12 py-6" onMouseUp={onMouseUp} onScroll={() => menu && setMenu(null)}>
          {loadErr && <Callout tone="bad" title="Could not open the PDF">{loadErr}</Callout>}
          {!doc && !loadErr && <Loading label="Opening PDF…" />}
          {doc && scale > 0 &&
            Array.from({ length: doc.numPages }, (_, i) => (
              <PdfPage key={i + 1} doc={doc} n={i + 1} scale={scale} size={size} highlights={marks.data?.highlights ?? []} onVisible={onVisible} registerEl={registerEl} />
            ))}
        </div>
      </div>
      {menu && (
        <div
          className="fixed z-[55] flex -translate-x-1/2 -translate-y-full items-center gap-0.5 rounded-lg border border-line bg-raised p-1 shadow-pop animate-fade-in"
          style={{ left: menu.x, top: menu.y - 8 }}
          onMouseDown={(e) => e.preventDefault()}
        >
          <Button size="sm" variant="ghost" onClick={() => { askTutor({ question: "Explain this passage step by step, and connect it to the SO-101 where it helps.", context: { selection: { book: bookId, page: menu.page, text: menu.text } } }); setMenu(null); }}>
            <MessageCircleQuestion className="h-3.5 w-3.5" /> Ask tutor
          </Button>
          <Button size="sm" variant="ghost" onClick={() => { addToNotes(menu).catch((e) => flash(errorText(e))); setMenu(null); }}>
            <NotebookPen className="h-3.5 w-3.5" /> Add to notes
          </Button>
          <Button size="sm" variant="ghost" onClick={() => { addHighlight.mutate(menu); window.getSelection()?.removeAllRanges(); setMenu(null); }}>
            <Highlighter className="h-3.5 w-3.5" /> Highlight
          </Button>
          <Button size="sm" variant="ghost" onClick={() => { navigator.clipboard?.writeText(menu.text); setMenu(null); flash("Copied"); }}>
            <Copy className="h-3.5 w-3.5" />
          </Button>
          <Button size="sm" variant="ghost" onClick={() => setMenu(null)} aria-label="Close"><X className="h-3.5 w-3.5" /></Button>
        </div>
      )}
      {toast && <div className="fixed bottom-5 left-1/2 z-[80] -translate-x-1/2 rounded-lg bg-ink px-3 py-2 text-[13px] text-plane shadow-pop animate-fade-in">{toast}</div>}
      <VideosDialog videos={openVideos?.videos ?? []} title={openVideos?.title ?? ""} open={!!openVideos} onOpenChange={(o) => !o && setOpenVideos(null)} />
    </div>
  );
}
