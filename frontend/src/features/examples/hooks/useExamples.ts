import { useEffect, useState } from "react";
import type { ApiStatus } from "@/hooks/useApiStatus";
import { api } from "@/lib/api";
import type { ExampleCase } from "@/types/api";

export function useExamples(status: ApiStatus) {
  const [examples, setExamples] = useState<ExampleCase[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [settled, setSettled] = useState(false);

  useEffect(() => {
    if (status !== "online") return;
    api
      .examples()
      .then((items) => (setExamples(items), setError(null)))
      .catch((e: Error) => setError(e.message))
      .finally(() => setSettled(true));
  }, [status]);

  return {
    examples,
    loading: status !== "offline" && !settled,
    error: status === "offline" ? "The API is offline, so examples cannot be loaded." : error,
  };
}
