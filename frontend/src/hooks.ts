import { useCallback, useEffect, useState } from "react";

/** Load data on mount (and when deps change); `reload` refetches. */
export function useLoad<T>(load: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const run = useCallback(load, deps);

  const reload = useCallback(() => {
    setError(null);
    return run().then(setData).catch((e: Error) => setError(e.message));
  }, [run]);

  useEffect(() => {
    let live = true;
    run().then((d) => live && setData(d)).catch((e: Error) => live && setError(e.message));
    return () => { live = false; };
  }, [run]);

  return { data, error, reload, setData };
}
