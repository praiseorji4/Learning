import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookMarked, BookOpen, FileText, GraduationCap, Newspaper, RefreshCw, Video } from "lucide-react";
import { api } from "@/lib/api";
import type { Book } from "@/lib/types";
import { relTime } from "@/lib/utils";
import { Badge, Button, Card, Loading, SectionTitle } from "@/components/ui";

function BookCard({ b }: { b: Book }) {
  const href = `/read/${b.id}${b.last ? `?page=${b.last.page}` : ""}`;
  return (
    <Link to={b.available ? href : "#"} className={b.available ? "" : "pointer-events-none opacity-60"}>
      <Card className="flex h-full gap-4 p-4 transition-colors hover:border-accent/40">
        <div className="grid h-20 w-14 shrink-0 place-items-center rounded-md border border-line bg-gradient-to-b from-accent-soft to-surface text-accent">
          <BookOpen className="h-6 w-6" />
        </div>
        <div className="min-w-0">
          <div className="font-semibold leading-snug">{b.title}</div>
          <div className="text-[12.5px] text-ink2">{[b.author, b.edition].filter(Boolean).join(" · ")}</div>
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            {b.pages && <Badge>{b.pages} pages</Badge>}
            {b.last && <Badge tone="accent">Continue at p. {b.last.page} · {relTime(b.last.updated)}</Badge>}
            {!b.available && <Badge tone="bad">file missing</Badge>}
          </div>
        </div>
      </Card>
    </Link>
  );
}

function Row({ b, icon }: { b: Book; icon: React.ReactNode }) {
  return (
    <Link to={`/read/${b.id}`} className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] hover:bg-ink/[0.04]">
      <span className="text-ink2">{icon}</span>
      <span className="flex-1 truncate">{b.title}</span>
      {b.pages && <span className="text-[11.5px] text-muted tabular">{b.pages} p.</span>}
    </Link>
  );
}

export default function LibraryPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["library"], queryFn: () => api.get<{ books: Book[]; lectures: { count: number } }>("/api/library") });
  const reindex = useMutation({ mutationFn: () => api.post("/api/library/index"), onSuccess: () => qc.invalidateQueries({ queryKey: ["library"] }) });
  if (isLoading || !data) return <Loading />;
  const by = (k: Book["kind"]) => data.books.filter((b) => b.kind === k);
  return (
    <div className="mx-auto max-w-[1100px] px-6 py-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-[24px] font-semibold tracking-tight">Library</h1>
        <Button variant="ghost" size="sm" onClick={() => reindex.mutate()} loading={reindex.isPending}>
          <RefreshCw className="h-3.5 w-3.5" /> Re-index PDFs
        </Button>
      </div>
      <div>
        <SectionTitle>Textbooks</SectionTitle>
        <div className="grid gap-3 md:grid-cols-2">
          {by("textbook").map((b) => (
            <BookCard key={b.id} b={b} />
          ))}
        </div>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="p-2">
          <div className="px-3 pt-2 pb-1"><SectionTitle>CS223A handouts</SectionTitle></div>
          {by("handout").map((b) => <Row key={b.id} b={b} icon={<FileText className="h-4 w-4" />} />)}
        </Card>
        <Card className="p-2">
          <div className="px-3 pt-2 pb-1"><SectionTitle>CS223A homework</SectionTitle></div>
          {by("homework").map((b) => <Row key={b.id} b={b} icon={<GraduationCap className="h-4 w-4" />} />)}
          <div className="px-3 pt-2 text-[12px] text-muted">Solutions open from each week's Materials tab once you've attempted the homework.</div>
        </Card>
        <Card className="p-2">
          <div className="px-3 pt-2 pb-1"><SectionTitle>Lecture transcripts</SectionTitle></div>
          <div className="grid grid-cols-2 gap-0.5">
            {Array.from({ length: data.lectures.count ?? 16 }, (_, i) => (
              <Link key={i} to={`/lecture/${i + 1}`} className="flex items-center gap-2 rounded-lg px-3 py-1.5 text-[13px] hover:bg-ink/[0.04]">
                <Video className="h-4 w-4 text-ink2" /> Lecture {i + 1}
              </Link>
            ))}
          </div>
        </Card>
        <Card className="p-2">
          <div className="px-3 pt-2 pb-1"><SectionTitle>Papers</SectionTitle></div>
          {by("paper").map((b) => <Row key={b.id} b={b} icon={<Newspaper className="h-4 w-4" />} />)}
          <div className="px-3 pt-2 pb-1 text-[12px] text-muted inline-flex items-center gap-1.5">
            <BookMarked className="h-3.5 w-3.5" /> Add more books or papers in <code className="font-mono">references/library.yaml</code>.
          </div>
        </Card>
      </div>
    </div>
  );
}
