import React, { useState } from "react";
import { act, render } from "@testing-library/react";
import { installEffectGuard } from "./effectGuard";

// `useEffect(() => x.scrollIntoView(...))` returns whatever the call returns. Newer browsers return a
// Promise there, React later calls it as the cleanup, and the page crashes. Effects must use a block body.
const SOURCES = import.meta.glob("/src/**/*.{ts,tsx}", { query: "?raw", import: "default", eager: true }) as Record<string, string>;
const ALLOWED = new Set(["/src/lib/ws.ts"]); // returns socket.on(...)'s unsubscribe function on purpose

describe("effects", () => {
  it("never return the value of an expression (use a block body)", () => {
    const bad: string[] = [];
    for (const [file, text] of Object.entries(SOURCES)) {
      if (ALLOWED.has(file) || file.endsWith(".test.tsx")) continue;
      text.split("\n").forEach((line, i) => {
        if (/use(Layout|Insertion)?Effect\(\(\) =>\s*[^{\s]/.test(line)) bad.push(`${file}:${i + 1}: ${line.trim()}`);
      });
    }
    expect(bad).toEqual([]);
  });

  it("the runtime guard drops a non-function cleanup instead of crashing", () => {
    const fetchMock = vi.fn(() => Promise.resolve(new Response("{}")));
    vi.stubGlobal("fetch", fetchMock);
    installEffectGuard();
    let bump = () => {};
    function Scroller() {
      const [n, setN] = useState(0);
      bump = () => setN((x) => x + 1);
      // what `useEffect(() => el.scrollIntoView())` does in Edge 156 / Chrome 155
      React.useEffect(() => Promise.resolve() as unknown as void, [n]);
      return <div>{n}</div>;
    }
    const { container, unmount } = render(<Scroller />);
    act(() => bump()); // re-run: React calls the previous "cleanup"
    expect(container.textContent).toBe("1");
    unmount();
    expect(fetchMock).toHaveBeenCalledTimes(1); // logged once, for the client error log
    const [, init] = fetchMock.mock.calls[0] as unknown as [string, { body: string }];
    expect(JSON.parse(init.body).kind).toBe("effect");
    vi.unstubAllGlobals();
  });
});
