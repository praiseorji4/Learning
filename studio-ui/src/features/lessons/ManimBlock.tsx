// A ManimGL scene inside a lesson: its rendered video, or Render / Open live window buttons.
// Also exports the hooks the lesson workbench uses for the same render controls.
import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clapperboard, ImageIcon, MonitorPlay, RefreshCw, Square } from "lucide-react";
import { ApiError, api, errorText, fileUrl } from "@/lib/api";
import { Button, Callout, Progress } from "@/components/ui";
import { parseManimBlock, repoPath } from "./manimSpec";

export interface Output {
  path: string;
  mtime: number;
  size: number;
}
export interface SceneInfo {
  name: string;
  video: Output | null;
  still: Output | null;
}
export interface SceneList {
  file: string;
  manim: boolean;
  scenes: SceneInfo[];
}
export interface RenderInfo {
  status: "idle" | "running" | "ok" | "error";
  scene?: string;
  output: string;
  progress?: number | null;
  elapsed_s?: number;
  log?: string;
  outputs?: { video: Output | null; still: Output | null };
  other_scene?: string;
}

/** The scenes a lesson file defines (404 until the tutor has written it: polled until it appears). */
export function useScenes(file: string | null) {
  return useQuery({
    queryKey: ["lesson-scenes", file],
    queryFn: () => api.get<SceneList>("/api/lessons/scenes", { file: file! }),
    enabled: !!file,
    retry: false,
    refetchInterval: (q) => (q.state.error instanceof ApiError && q.state.error.status === 404 ? 4000 : false),
  });
}

/** Render one scene (video or still) and follow its progress. */
export function useSceneRender(file: string | null, scene: string | null) {
  const qc = useQueryClient();
  const status = useQuery({
    queryKey: ["lesson-render", file, scene],
    queryFn: () => api.get<RenderInfo>("/api/lessons/render", { file: file!, scene: scene! }),
    enabled: !!file && !!scene,
    retry: false,
    refetchInterval: (q) => (q.state.data?.status === "running" ? 800 : false),
  });
  const running = status.data?.status === "running" && !status.data.other_scene;
  // when a render finishes, the scene list (videos, stills) has changed
  const [wasRunning, setWasRunning] = useState(false);
  useEffect(() => {
    if (running) setWasRunning(true);
    else if (wasRunning) {
      setWasRunning(false);
      qc.invalidateQueries({ queryKey: ["lesson-scenes", file] });
    }
  }, [running, wasRunning, qc, file]);
  const start = useMutation({
    mutationFn: (o: { quality?: "low" | "medium"; still?: boolean }) =>
      api.post<RenderInfo>("/api/lessons/render", { file, scene, quality: o.quality ?? "low", still: !!o.still }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lesson-render", file] }),
  });
  const stop = () => api.post("/api/lessons/render/stop", { file }).then(() => status.refetch());
  return { status, running, start, stop };
}

/** Open the scene's live window on the desktop. */
export function useLiveWindow(file: string | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (scene: string | null) => api.post<{ status: string; note?: string }>("/api/lessons/run", { file, scene }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lesson-run", file] }),
  });
}

export function SceneVideo({ out, title }: { out: Output; title?: string }) {
  return (
    <video
      key={`${out.path}@${out.mtime}`}
      src={`${fileUrl(out.path)}&v=${out.mtime}`}
      controls
      loop
      playsInline
      preload="metadata"
      title={title}
      className="w-full rounded-lg bg-black"
    />
  );
}

export function RenderProgress({ info }: { info: RenderInfo }) {
  return (
    <div className="space-y-1">
      <Progress value={info.progress ?? 0} max={100} />
      <div className="text-[11.5px] text-ink2">
        Rendering {info.scene}… {info.progress != null ? `${info.progress}%` : "starting (LaTeX first)"} · {Math.round(info.elapsed_s ?? 0)} s
      </div>
    </div>
  );
}

export function RenderError({ info }: { info: RenderInfo }) {
  const tail = info.output.trim().split("\n").slice(-6).join("\n");
  return (
    <Callout tone="bad" title="The render stopped with an error">
      <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap font-mono text-[11px]">{tail}</pre>
      <div className="mt-1">The tutor can read the whole output{info.log ? <> in <code>{info.log}</code></> : null}: tell it the render failed.</div>
    </Callout>
  );
}

export function ManimBlock({ source, baseDir, streaming }: { source: string; baseDir?: string; streaming?: boolean }) {
  let spec: ReturnType<typeof parseManimBlock> | null = null;
  let problem: string | null = null;
  try {
    spec = parseManimBlock(source);
  } catch (e) {
    problem = (e as Error).message;
  }
  if (streaming && problem) {
    return <div data-manim className="my-3 grid h-24 place-items-center rounded-xl border border-dashed border-line text-[12.5px] text-muted">Drawing the animation…</div>;
  }
  if (!spec) return <Callout tone="warn" title="Animation">{problem}</Callout>;
  if (!baseDir && !spec.file.includes("/")) {
    return (
      <div data-manim className="my-3 rounded-xl border border-line p-3 text-[12.5px] text-ink2">
        Animation <span className="font-mono">{spec.scene}</span> from <span className="font-mono">{spec.file}</span>: open it in its lesson to play it.
      </div>
    );
  }
  return <ManimScene file={repoPath(spec.file, baseDir)} scene={spec.scene} caption={spec.caption} quality={spec.quality} />;
}

function ManimScene({ file, scene, caption, quality = "low" }: { file: string; scene: string; caption?: string; quality?: "low" | "medium" }) {
  const scenes = useScenes(file);
  const { status, running, start, stop } = useSceneRender(file, scene);
  const live = useLiveWindow(file);
  const info = scenes.data?.scenes.find((s) => s.name === scene);
  const video = info?.video ?? status.data?.outputs?.video ?? null;
  const missing = scenes.error instanceof ApiError && scenes.error.status === 404;
  const unknown = scenes.data && scenes.data.manim && !info;
  const failed = status.data?.status === "error" && !status.data.other_scene && status.data.scene === scene;
  return (
    <div data-manim className="not-prose my-3 overflow-hidden rounded-xl border border-line bg-surface">
      <div className="flex items-center gap-2 border-b border-line px-3 py-2 text-[12.5px]">
        <Clapperboard className="h-4 w-4 text-accent" />
        <span className="font-semibold">{scene}</span>
        <span className="truncate font-mono text-[11.5px] text-muted">{file.split("/").pop()}</span>
        <div className="ml-auto flex items-center gap-1">
          {video && !running && (
            <Button size="sm" variant="ghost" onClick={() => start.mutate({ quality })} title="Render again (after the file changed)">
              <RefreshCw className="h-3.5 w-3.5" /> Re-render
            </Button>
          )}
          {!missing && (
            <Button size="sm" variant="ghost" onClick={() => live.mutate(scene)} loading={live.isPending} title="Open the scene in its own window: drag to orbit, Ctrl+Q to close">
              <MonitorPlay className="h-3.5 w-3.5" /> Live window
            </Button>
          )}
        </div>
      </div>
      <div className="space-y-2 p-3">
        {missing ? (
          <div className="py-4 text-center text-[12.5px] text-ink2">
            <span className="font-mono">{file.split("/").pop()}</span> appears here once the tutor writes it.
          </div>
        ) : unknown ? (
          <Callout tone="warn">No scene called <code>{scene}</code> in this file (it has: {scenes.data!.scenes.map((s) => s.name).join(", ") || "none"}).</Callout>
        ) : running ? (
          <RenderProgress info={status.data!} />
        ) : video ? (
          <SceneVideo out={video} title={scene} />
        ) : (
          <div className="flex flex-col items-center gap-2 py-4 text-center">
            <div className="text-[12.5px] text-ink2">Not rendered yet. Rendering a short scene takes about half a minute.</div>
            <div className="flex gap-2">
              <Button variant="primary" size="sm" onClick={() => start.mutate({ quality })} loading={start.isPending}>
                <Clapperboard className="h-3.5 w-3.5" /> Render video
              </Button>
              <Button variant="outline" size="sm" onClick={() => start.mutate({ still: true })} title="Just the last frame, as a picture">
                <ImageIcon className="h-3.5 w-3.5" /> Still
              </Button>
            </div>
          </div>
        )}
        {running && (
          <Button size="sm" variant="ghost" onClick={stop}><Square className="h-3 w-3" /> Stop rendering</Button>
        )}
        {failed && <RenderError info={status.data!} />}
        {start.error && <Callout tone="bad">{errorText(start.error)}</Callout>}
        {live.data?.note && <div className="text-[12px] text-ink2">{live.data.note}</div>}
        {live.error && <Callout tone="bad">{errorText(live.error)}</Callout>}
        {!video && !running && info?.still && <img src={`${fileUrl(info.still.path)}&v=${info.still.mtime}`} alt={`${scene}, last frame`} className="w-full rounded-lg" />}
        {caption && <div className="text-[12.5px] text-ink2">{caption}</div>}
      </div>
    </div>
  );
}
