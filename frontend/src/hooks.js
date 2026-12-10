import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

/** Loads a path and refreshes it quietly, so click counts and AI titles update live. */
export function useApi(path) {
  const [state, setState] = useState({ path, data: null, error: null });
  const [tick, setTick] = useState(0);
  const reload = useCallback(() => setTick((t) => t + 1), []);

  useEffect(() => {
    let active = true;
    const load = () =>
      api(path)
        .then((data) => active && setState({ path, data, error: null }))
        .catch((error) => active && setState((s) => ({ path, data: s.path === path ? s.data : null, error })));
    load();
    const timer = setInterval(() => document.visibilityState === "visible" && load(), 4000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [path, tick]);

  const current = state.path === path ? state : { data: null, error: null };
  return { ...current, reload };
}
