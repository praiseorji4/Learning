"""Tutor: runs your installed Claude Code CLI (`claude -p`), streams answers to the UI.

Uses your existing Claude Code login (subscription) — not --bare, which would require an API key.
Two modes:
  chat    read-only: Read/Grep/Glob only.
  lesson  tutor-led lessons (CS223A, Learn ManimGL): may also Write/Edit, but only inside that lesson
          track's folder (permission rules); every other write is denied by --permission-mode dontAsk.
          No shell in either mode.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path

from studio.bus import EventBus
from studio.config import REPO_ROOT, RUN_SUFFIX, STUDIO_DIR, load_settings
from studio.db import DB, now_iso
from studio.services import tracks as tracks_svc

SYSTEM_PROMPT_PATH = Path(__file__).resolve().parents[1] / "tutor" / "system.md"
CONTEXT_DIR = STUDIO_DIR / "tutor" / "context"
READ_ONLY_TOOLS = "Read,Grep,Glob"
LESSON_TOOLS = "Read,Grep,Glob,Write,Edit"
LESSON_DIR = "week01/lessons"  # the CS223A track; each track passes its own folder


def lesson_write_rules(lesson_dir: str = LESSON_DIR) -> tuple[str, str]:
    """Permission rules letting a lesson conversation write only inside its own track folder."""
    return (f"Write({lesson_dir}/**)", f"Edit({lesson_dir}/**)")


LESSON_WRITE_RULES = lesson_write_rules()
FORBIDDEN_TOOLS = ("Edit", "Write", "NotebookEdit", "Bash", "PowerShell", "WebFetch", "WebSearch", "Agent")


FAKE = bool(os.environ.get("STUDIO_FAKE_CLAUDE"))  # tests: use studio.tutor.fake_claude instead of the real CLI


def find_claude(configured: str = "") -> str | None:
    if FAKE:
        return "fake-claude"
    if configured and Path(configured).exists():
        return configured
    w = shutil.which("claude")
    if w:
        return w
    home = Path.home()
    pats = [str(home / d / "extensions" / "anthropic.claude-code-*" / "resources" / "native-binary" / "claude*")
            for d in (".vscode", ".vscode-insiders", ".cursor", ".windsurf")]
    hits = [h for pat in pats for h in glob.glob(pat) if Path(h).name.lower() in ("claude", "claude.exe")]

    def version_key(p: str):
        name = Path(p).parents[2].name  # anthropic.claude-code-2.1.304-win32-x64
        nums = [int(x) for x in name.split("-")[2].split(".") if x.isdigit()] if "-" in name else []
        return nums

    return max(hits, key=version_key) if hits else None


_version_cache: dict[str, str] = {}


def claude_version(path: str) -> str | None:
    if FAKE:
        return "fake (tests)"
    if path in _version_cache:
        return _version_cache[path]
    try:
        out = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        v = (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr) else None
    except (OSError, subprocess.TimeoutExpired):
        v = None
    if v:
        _version_cache[path] = v
    return v


def build_command(claude: str, prompt: str, system_prompt: str, session_id: str | None, settings: dict,
                  mode: str = "chat", lesson_dir: str = LESSON_DIR) -> list[str]:
    if FAKE:
        import sys

        return [sys.executable, "-m", "studio.tutor.fake_claude", prompt, mode, lesson_dir]
    tools = LESSON_TOOLS if mode == "lesson" else READ_ONLY_TOOLS
    cmd = [claude, "-p", prompt,
           "--output-format", "stream-json", "--verbose", "--include-partial-messages",
           "--restricted", "--tools", tools, "--strict-mcp-config",
           "--permission-mode", "dontAsk",
           "--append-system-prompt", system_prompt]
    if mode == "lesson":
        cmd += ["--allowedTools", *lesson_write_rules(lesson_dir)]
    if settings.get("tutor_effort"):
        cmd += ["--effort", settings["tutor_effort"]]
    if settings.get("tutor_model"):
        cmd += ["--model", settings["tutor_model"]]
    if session_id:
        cmd += ["--resume", session_id]
    return cmd


def system_prompt(settings: dict) -> str:
    text = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    if settings.get("tutor_hint_level") == "direct":
        text += "\n\n# Learner preference\nThe learner prefers direct answers: you may skip the hint ladder and give full explanations, but still ask before writing complete solutions to TODO exercises.\n"
    return text


RUN_LOGS = f".studio/runs{RUN_SUFFIX}"

# How every lesson track runs inside the app ({dir}, {track}, {n}, {title}, {logs} are filled in)
LESSON_ADDENDUM = """

# How this runs inside Robotics Study Studio
- This conversation is **Lesson {n}: {title}** only. The learner opens one conversation per lesson in the app.
- Start by reading `{dir}/progress.md` (your memory between sessions), `{dir}/lessons.yaml` (the lesson list and readings) and the context file named in the first message. The context file lists what the learner already covered for this lesson in the app (pre-quiz answers, section videos watched, Craig sections read, lecture minutes watched), with their takeaways and **confusions**, plus the start of the main Craig section.

# Step 0 · Diagnostic (every lesson starts here)
The learner studies each topic in this order: pre-quiz → section video → **Craig (the main text)** → only the matching lecture minutes → this lesson. So the lesson must not re-teach from zero what they already have; its job is elaboration and stress-testing.
- Open with `## Step 0 · Diagnostic`: **at most 3 short retrieval questions** in a PREDICT box. If this is not Lesson 1 and progress.md has check questions from the previous lesson, the 2 warm-up questions count among the 3. Aim the rest at this lesson's key ideas, their recorded confusions and wrong pre-quiz answers. Wait for the answers.
- Then say, in one short list, which steps you'll run in full and which you'll compress, and why (e.g. "you got the columns right, so Picture is a 3-line recap"). For each idea of the lesson: **answered correctly** → Step 1 (Picture) and Step 4 (Symbols) become a 3-line recap that links Craig's notation and page, no re-teaching; **wrong, unsure, or not covered** → run that step in full, picture first, exactly as the learner's prompt asks.
- **Always run in full:** Step 2 Predict, Step 3 Run, Step 5 Check, Step 6 Break it, Step 7 Check questions. They are the stress test, and they are why the lesson exists.
- Keep every step's heading, even a compressed one (`## Step 1 · Picture (recap)`): the app's progress bar follows the headings.
- If the learner says "full lesson", run every step in full. If nothing was covered, Step 0 is just the warm-up questions and the lesson runs in full.
- A recorded confusion is the first thing to fix: give it a new picture (and a section video, if one fits) before moving on.
- Cite Craig first (it is the main text; its notation wins), then the lecture minutes; Modern Robotics only as an optional second view.
- You can create and edit files **only inside `{dir}/`** (lesson scripts, helpers.py, progress.md). Writes anywhere else are blocked. You cannot run commands or code.
- The learner runs a lesson file with the app's **Run** button (a matplotlib window, or a ManimGL scene's live window: drag to orbit, scroll to zoom, Ctrl+Q to close) or **Render** (a ManimGL scene written to a video that plays in the lesson). From a terminal: `python {dir}/<file>.py`, or `.\\manimgl {dir}/<file>.py <Scene>` for a ManimGL scene.
- **After a Run or Render, read its output yourself** at `{logs}/{track}/<file stem>.log` (the command, everything it printed, and the exit code) instead of asking the learner to paste errors. If the scene crashed, fix the file, then ask them to run it again.
- A still render (`{dir}/media/<file stem>/<Scene>.png`, the scene's last frame) is an image you can Read to check the layout. You can't watch videos: ask the learner what they saw.
- Use LaTeX for math ($...$ inline, $$...$$ display). Keep one step per message and **wait** whenever a step asks for the learner's answer.
- When the lesson is finished (both check questions answered), append the entry to progress.md (its heading must start `## Lesson {n} —`: the app checks for it) and tell the learner they can press **Mark lesson done**.
"""

TRACK_ADDENDA = {
    "cs223a": """- Cite readings as app links, e.g. [Craig §2.3, p. 35](studio://read/craig?page=35). Known PDF pages: Craig Ch. 2 → 30, §2.2 → 30, §2.3 → 35, §2.4 → 41, §2.5 → 45, §2.6 → 46, §2.7 → 48, §2.8 → 51, §3.5 → 88; Modern Robotics §3.2 → 87, §3.3 → 108, §4.1 → 159. Lecture transcripts open in the app as "CS223A Lecture N".
- **Section videos** (3Blue1Brown-style, captioned, already written) are listed in `videos/craig/videos.yaml`. To show one in the lesson, use a manim block whose file starts with "/" (repo root): `{{"file": "/videos/craig/s2_2_right_hand_rule.py", "scene": "ThumbAndCurl", "caption": "…"}}`. Prefer an existing video to a new scene when it already shows the idea; write a new lesson scene for what's specific to the lesson (the Run and Break it steps).
- **Visuals: Lesson 1 used matplotlib. From Lesson 2 on, the lesson's visuals are ManimGL scenes** (3Blue1Brown's own manim, installed from `third_party/manim`). Before writing a scene, read `src/manip/anim/STYLE.md` (the rules, a working skeleton, and the toolkit: Frame3D, LiveMatrix, AngleSlider, TurnArc, PlanarArm, camera views) and copy patterns from `src/manip/anim/gallery.py`. Check any ManimGL name you haven't used before against the source in `third_party/manim/manimlib/` (Grep it): most manim examples you remember are for Manim Community, a different library (`MathTex`, `Create` and `Arrow3D` don't exist here). The learner is new to ManimGL: explain each new ManimGL name the first time it appears, in one plain sentence.
- The maths stays in numpy in `{dir}/helpers.py` (Rz, Rx, Ry, check_rotation, …), which never imports manimlib; scenes import from it and only draw. Step 5's asserts go in a module-level `check()` that runs at import.
""",
    "manim": """- This track teaches **ManimGL itself, from its own source** in `third_party/manim/` (3Blue1Brown's manim, pinned; also read `src/manip/anim/STYLE.md`). Each lesson in lessons.yaml lists `source:` files: start there.
- Step 4 is **Source** (instead of Symbols): open the real file and show the few lines that produced what the learner just saw, with the path and line number (e.g. `third_party/manim/manimlib/scene/scene.py:150`). Find them with Grep/Read, never quote from memory, and keep each excerpt short (under ~15 lines) with a sentence on what each part does.
- Build things the learner will use in the CS223A lessons (frames, rotations, matrices, 3D views), so every manim idea lands on robotics they already know.
- If `third_party/videos/` exists (3Blue1Brown's own video code, CC BY-NC-SA, for study only), you may point to a real scene there as an example of a technique.
""",
}


LESSON_FORMAT = r"""
# Formatting toolkit (the app renders these — use them, they make the lesson readable)
Write each step as a level-2 heading: `## Step 0 · Diagnostic`, `## Step 1 · Picture`, `## Step 2 · Predict`, `## Step 3 · Run`, `## Step 4 · Symbols`, `## Step 5 · Check`, `## Step 6 · Break it`, `## Step 7 · Check questions`. The app shows a progress bar from these headings, so always include the step number.

**Boxes** — a blockquote that starts with a tag becomes a coloured box (optional title after the tag):
```
> [!PICTURE] The room corner
> Three arrows stuck to the corner …

> [!PREDICT]
> (a) Where does B's red arrow point? …
```
Tags: PICTURE (the plain-words idea), PREDICT (every question the learner must answer before you continue — always use it for predictions), IDEA (the one key takeaway), SYMBOLS (notation, introduced line by line), RUN (what to run and what they should see), CHECK (asserts / scipy verification), BREAK (the "change one number" experiment), QUESTION (end-of-lesson check questions), MIRROR (the mirror case that explains a mistake), WARNING (a common pitfall), READ (a reading link). Keep each box short; plain paragraphs between boxes are fine.

**3D figures — never draw ASCII sketches.** A fenced block with the language `frames` is drawn as an interactive 3D figure (drag to orbit; z is up; axes red x, green y, blue z; the first frame is the faded reference). JSON fields:
- `title`, `caption` (strings), `view`: "iso" | "top" | "front" | "side" ("top" looks down z with x right and y up).
- `frames`: list of `{"name": "A"}`; each may have `"rotate": [["z", 90], ["x", -30]]` (turns about the frame's own current axes, in order), or `"R"` (3×3 rows; columns = the frame's axes in the world), `"origin": [x, y, z]`, and `"mystery": true` (axis labels show "?" until the learner presses Reveal — use this when the figure would give away a prediction).
- `vectors`: list of `{"to": [x, y, z], "from": [x, y, z], "label": "P", "frame": "B"}` (coordinates in `frame` if given, else the world/first frame).
- `slider`: `{"frame": "B", "axis": "z", "min": -180, "max": 180, "value": 90, "label": "Turn B about z"}` — the learner drags it and the figure updates live.
- `showMatrix`: "B" — shows the reference-from-B rotation matrix under the figure, updating with the slider (hidden while B is a mystery).
Example for a prediction step (answer hidden until Reveal):
```frames
{"title": "B is A turned 90° about z — which of B's arrows is which?", "view": "top",
 "frames": [{"name": "A"}, {"name": "B", "rotate": [["z", 90]], "mystery": true}],
 "showMatrix": "B"}
```
Example for an exploration step: `{"title": "Turn B and watch the columns", "frames": [{"name": "A"}, {"name": "B"}], "slider": {"frame": "B", "axis": "z", "value": 30}, "showMatrix": "B"}`.
The JSON must be valid (double quotes, no comments). One or two figures per message at most.

**Animations (ManimGL scenes).** Once you have written a scene, show it in the lesson with a fenced block whose language is `manim`:
```manim
{"file": "lesson_02_elementary_rotations.py", "scene": "TurnAboutZ", "caption": "B turns about A's z axis; watch the matrix's columns"}
```
`file` is relative to the lesson folder. The app shows the rendered video there, or a **Render** button if it hasn't been rendered yet, plus **Open live window**. Put it in the Run step, after the learner has answered the prediction, never before: the video gives the answer away (for predictions use a `frames` figure with `"mystery": true`). A rendered video or still can also be shown like an image: `![caption](media/<file stem>/<Scene>.mp4)`.

Write mathematics with LaTeX, e.g. $^{A}_{B}R$, $\hat{x}_B$, and display equations with `$$` on lines of their own (a line with only `$$`, the LaTeX, then a line with only `$$`; inside a box every one of those lines starts with `> `). Use **bold** for the words the learner must remember. Prefer short paragraphs and numbered lists over long blocks of text.
"""


def lesson_system_prompt(n: int, title: str, track_id: str = tracks_svc.DEFAULT) -> str:
    """The track's TUTOR_PROMPT.md, then how lessons run in the app, then the formatting guide."""
    track = tracks_svc.get_track(track_id)
    prompt_path = track.path / "TUTOR_PROMPT.md"
    base = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else ""
    fill = dict(n=n, title=title, dir=track.dir, track=track.id, logs=RUN_LOGS)
    addendum = LESSON_ADDENDUM.format(**fill) + TRACK_ADDENDA.get(track.id, "").format(**fill)
    return base + addendum + LESSON_FORMAT


def _summarize_tool(name: str, inp: dict) -> str:
    for key in ("file_path", "path", "pattern"):
        if key in inp:
            v = str(inp[key])
            try:
                v = Path(v).resolve().relative_to(REPO_ROOT).as_posix()
            except (ValueError, OSError):
                pass
            return f"{name} {v}"
    return name


class Tutor:
    def __init__(self, db: DB, bus: EventBus):
        self.db, self.bus = db, bus
        self._procs: dict[str, subprocess.Popen] = {}
        self._lock = threading.Lock()

    # conversations ------------------------------------------------------------------------------
    def create_conversation(self, week: int | None, title: str = "New conversation", kind: str = "chat",
                            lesson: int | None = None, track: str | None = None) -> dict:
        cid = uuid.uuid4().hex[:12]
        if kind == "lesson" and track is None:
            track = tracks_svc.DEFAULT
        self.db.run("INSERT INTO tutor_conversations(id, week, title, created, updated, kind, lesson, track) "
                    "VALUES(?,?,?,?,?,?,?,?)", (cid, week, title[:120], now_iso(), now_iso(), kind, lesson, track))
        return self.conversation(cid)

    def conversation(self, cid: str) -> dict:
        c = self.db.one("SELECT * FROM tutor_conversations WHERE id=?", (cid,))
        if not c:
            raise KeyError(cid)
        msgs = self.db.all("SELECT id, role, content, meta, created FROM tutor_messages WHERE conv_id=? ORDER BY id", (cid,))
        for m in msgs:
            m["meta"] = json.loads(m["meta"] or "{}")
        c["messages"] = msgs
        c["running"] = cid in self._procs
        return c

    def conversations(self, week: int | None = None) -> list[dict]:
        # lesson conversations live on the Lessons page, not in the chat drawer's list
        if week is None:
            return self.db.all("SELECT * FROM tutor_conversations WHERE COALESCE(kind,'chat')='chat' "
                               "ORDER BY updated DESC LIMIT 200")
        return self.db.all("SELECT * FROM tutor_conversations WHERE week=? AND COALESCE(kind,'chat')='chat' "
                           "ORDER BY updated DESC", (week,))

    def delete(self, cid: str) -> None:
        self.stop(cid)
        self.db.run("DELETE FROM tutor_messages WHERE conv_id=?", (cid,))
        self.db.run("DELETE FROM tutor_conversations WHERE id=?", (cid,))

    def rename(self, cid: str, title: str) -> None:
        self.db.run("UPDATE tutor_conversations SET title=? WHERE id=?", (title[:120], cid))

    # status ---------------------------------------------------------------------------------------
    def status(self) -> dict:
        s = load_settings()
        path = find_claude(s.get("claude_path", ""))
        return {"claude_path": path, "found": bool(path), "version": claude_version(path) if path else None,
                "effort": s.get("tutor_effort"), "model": s.get("tutor_model") or "Claude Code default",
                "hint_level": s.get("tutor_hint_level")}

    # asking -----------------------------------------------------------------------------------------
    def write_context(self, context_md: str) -> Path:
        CONTEXT_DIR.mkdir(parents=True, exist_ok=True)
        p = CONTEXT_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.md"
        p.write_text(context_md, encoding="utf-8")
        return p

    def ask(self, cid: str, question: str, context_md: str, images: list[str] | None = None,
            lesson_title: str | None = None) -> dict:
        conv = self.conversation(cid)
        if conv["running"]:
            raise RuntimeError("this conversation is still answering — wait or press Stop")
        settings = load_settings()
        claude = find_claude(settings.get("claude_path", ""))
        if not claude:
            raise FileNotFoundError("Claude Code CLI not found. Install Claude Code or set its path in Settings.")
        ctx = self.write_context(context_md)
        ctx_rel = ctx.relative_to(REPO_ROOT).as_posix()
        parts = [question.strip(), "", f"(Context for this question: read `{ctx_rel}` first.)"]
        if images:
            parts.append("Attached image(s) — read and check them: " + ", ".join(f"`{i}`" for i in images))
        prompt = "\n".join(parts)
        self.db.run("INSERT INTO tutor_messages(conv_id, role, content, meta, created) VALUES(?,?,?,?,?)",
                    (cid, "user", question.strip(), json.dumps({"context": ctx_rel, "images": images or []}), now_iso()))
        is_lesson = conv.get("kind") == "lesson"
        if len(conv["messages"]) == 0 and not is_lesson:
            self.rename(cid, question.strip().splitlines()[0][:80] or "Conversation")
        title = lesson_title or re.sub(r"^Lesson \d+\s*—\s*", "", conv["title"] or "")
        track_id = conv.get("track") or tracks_svc.DEFAULT
        sysp = lesson_system_prompt(conv["lesson"], title, track_id) if is_lesson else system_prompt(settings)
        mode = "lesson" if is_lesson else "chat"
        lesson_dir = tracks_svc.get_track(track_id).dir if is_lesson else LESSON_DIR
        session_id = conv.get("claude_session_id")
        cmd = build_command(claude, prompt, sysp, session_id, settings, mode=mode, lesson_dir=lesson_dir)
        fallback = None
        if session_id:
            # Claude Code deletes old sessions (cleanupPeriodDays, 30 days by default). If ours is gone,
            # start a fresh session that reads the transcript this app saved.
            history = conv["messages"]

            def fallback() -> list[str]:
                hist_rel = self.write_transcript(conv["title"] or "Conversation", history)
                p = "\n".join([f"(Your earlier session for this conversation has expired. The conversation so far is "
                               f"saved in `{hist_rel}`: read it first and carry on from where it left off, without "
                               f"repeating steps already done.)", "", prompt])
                return build_command(claude, p, sysp, None, settings, mode=mode, lesson_dir=lesson_dir)
        threading.Thread(target=self._run, args=(cid, cmd, fallback), daemon=True).start()
        return {"ok": True, "context": ctx_rel}

    def write_transcript(self, title: str, messages: list[dict]) -> str:
        """Save a conversation's earlier messages as markdown for the tutor to Read; returns its repo path."""
        out = [f"# Transcript so far: {title}", ""]
        for m in messages:
            if m["role"] == "assistant" and not m["content"]:
                continue  # failed turns carry only an error
            out += [f"## {'Learner' if m['role'] == 'user' else 'Tutor'} ({m['created']})", "", m["content"], ""]
        CONTEXT_DIR.mkdir(parents=True, exist_ok=True)
        p = CONTEXT_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}-transcript.md"
        p.write_text("\n".join(out), encoding="utf-8")
        return p.relative_to(REPO_ROOT).as_posix()

    def stop(self, cid: str) -> bool:
        with self._lock:
            p = self._procs.get(cid)
        if p and p.poll() is None:
            p.terminate()
            return True
        return False

    def _emit(self, cid: str, **data) -> None:
        self.bus.publish("tutor", {"conv_id": cid, **data})

    def _run(self, cid: str, cmd: list[str], fallback=None) -> None:
        started = time.time()
        self._emit(cid, type="start")
        text_parts, tools, meta, session_id = self._stream(cid, cmd)
        if meta.get("resume_missing") and fallback is not None:
            self.db.run("UPDATE tutor_conversations SET claude_session_id=NULL WHERE id=?", (cid,))
            self._emit(cid, type="retry", attempt=1, error="session expired, continuing from the saved transcript",
                       delay_ms=0)
            text_parts, tools, meta, session_id = self._stream(cid, fallback())
            meta["resumed_from_transcript"] = True
        meta["tool_calls"] = tools
        meta["elapsed_s"] = round(time.time() - started, 1)
        self._finish(cid, "".join(text_parts), meta, session_id)

    def _stream(self, cid: str, cmd: list[str]) -> tuple[list[str], list[str], dict, str | None]:
        """Run one `claude -p` process, relaying its stream; returns (text parts, tool calls, meta, session id)."""
        text_parts: list[str] = []
        tools: list[str] = []
        meta: dict = {}
        session_id = None
        env = {**os.environ}
        if not env.get("STUDIO_TUTOR_USE_API_KEY"):
            # An API key in the environment would take precedence over your subscription login.
            env.pop("ANTHROPIC_API_KEY", None)
        try:
            proc = subprocess.Popen(cmd, cwd=REPO_ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env=env,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            return text_parts, tools, {"error": f"could not start Claude Code: {e}"}, None
        with self._lock:
            self._procs[cid] = proc
        stderr_buf: list[str] = []
        threading.Thread(target=lambda: stderr_buf.extend(proc.stderr), daemon=True).start()  # type: ignore[arg-type]
        new_block = False
        try:
            for line in proc.stdout:  # type: ignore[union-attr]
                line = line.strip()
                if not line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                t = e.get("type")
                if t == "system" and e.get("subtype") == "init":
                    session_id = e.get("session_id")
                    meta["model"] = e.get("model")
                    meta["tools"] = e.get("tools")
                elif t == "system" and e.get("subtype") == "api_retry":
                    self._emit(cid, type="retry", attempt=e.get("attempt"), error=e.get("error"),
                               delay_ms=e.get("retry_delay_ms"))
                elif t == "stream_event":
                    ev = e.get("event", {})
                    if ev.get("type") == "content_block_start" and ev.get("content_block", {}).get("type") == "text":
                        if text_parts and not "".join(text_parts).endswith("\n\n"):
                            new_block = True
                    elif ev.get("type") == "content_block_delta" and ev.get("delta", {}).get("type") == "text_delta":
                        chunk = ev["delta"].get("text", "")
                        if new_block:
                            chunk = "\n\n" + chunk
                            new_block = False
                        text_parts.append(chunk)
                        self._emit(cid, type="delta", text=chunk)
                elif t == "assistant":
                    for b in e.get("message", {}).get("content", []):
                        if b.get("type") == "tool_use":
                            s = _summarize_tool(b.get("name", ""), b.get("input") or {})
                            tools.append(s)
                            self._emit(cid, type="tool", summary=s)
                elif t == "rate_limit_event":
                    meta["rate_limit"] = {k: v for k, v in e.items() if k not in ("type", "uuid", "session_id")}
                elif t == "result":
                    session_id = e.get("session_id") or session_id
                    meta.update({"cost_usd": e.get("total_cost_usd"), "duration_ms": e.get("duration_ms"),
                                 "num_turns": e.get("num_turns"), "is_error": e.get("is_error"),
                                 "subtype": e.get("subtype"), "usage": e.get("usage"),
                                 "permission_denials": e.get("permission_denials")})
                    if e.get("is_error"):
                        # `errors` carries the real reason (e.g. "No conversation found with session ID: …")
                        errs = [str(x) for x in (e.get("errors") or []) if x]
                        meta["error"] = "; ".join(errs) or str(e.get("result") or e.get("subtype"))
                        if e.get("startup_failure_reason") == "resume_target_not_found" or any(
                                "No conversation found" in x for x in errs):
                            meta["resume_missing"] = True
                    elif not text_parts and e.get("result"):
                        text_parts.append(str(e["result"]))
            proc.wait(timeout=30)
        except Exception as ex:  # noqa: BLE001
            meta["error"] = f"stream failed: {ex}"
        finally:
            with self._lock:
                self._procs.pop(cid, None)
        if proc.returncode not in (0, None) and "error" not in meta:
            err = "".join(stderr_buf).strip()
            if proc.returncode in (1, 15, -15, 143) and not text_parts and not err:
                meta["error"] = "stopped"
            else:
                meta["error"] = err[-1500:] or f"Claude Code exited with code {proc.returncode}"
        return text_parts, tools, meta, session_id

    def _finish(self, cid: str, text: str, meta: dict, session_id: str | None) -> None:
        if session_id:
            self.db.run("UPDATE tutor_conversations SET claude_session_id=?, updated=? WHERE id=?",
                        (session_id, now_iso(), cid))
        else:
            self.db.run("UPDATE tutor_conversations SET updated=? WHERE id=?", (now_iso(), cid))
        if text or meta.get("error"):
            self.db.run("INSERT INTO tutor_messages(conv_id, role, content, meta, created) VALUES(?,?,?,?,?)",
                        (cid, "assistant", text, json.dumps(meta), now_iso()))
        self._emit(cid, type="done", text=text, meta=meta)
