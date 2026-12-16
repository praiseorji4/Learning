// Safety net: an effect must return nothing or a cleanup function. If one returns anything else (for
// example the Promise that newer browsers return from scrollIntoView), React keeps it as the "cleanup"
// and later crashes calling it ("c2 is not a function"). Drop such values and log where they came from.
// Works in the production build, where every caller reads React.useEffect at call time.
import React from "react";
import { reportError } from "./errors";

type Create = () => unknown;
type Hook = ((create: Create, deps?: readonly unknown[]) => void) & { guarded?: boolean };

const reported = new Set<string>();

function guarded(hook: string, create: Create) {
  return () => {
    const out = create();
    if (out === undefined || typeof out === "function") return out as void | (() => void);
    const source = String(create).slice(0, 300);
    if (!reported.has(source)) {
      reported.add(source);
      const what = Object.prototype.toString.call(out);
      reportError("effect", new Error(`${hook} returned ${what} instead of a cleanup function (ignored)`), source);
    }
  };
}

export function installEffectGuard() {
  const R = React as unknown as Record<string, Hook>;
  for (const hook of ["useEffect", "useLayoutEffect", "useInsertionEffect"]) {
    const orig = R[hook];
    if (typeof orig !== "function" || orig.guarded) continue;
    const wrapped: Hook = (create, deps) => orig(guarded(hook, create), deps);
    wrapped.guarded = true;
    R[hook] = wrapped;
  }
}
