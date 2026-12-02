import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { PublicConfig } from "@/types/api";
import type { ApiStatus } from "./useApiStatus";

/** Server-provided limits (max sizes, accepted file types). Loaded once the API is reachable. */
export function usePublicConfig(status: ApiStatus) {
  const [config, setConfig] = useState<PublicConfig | null>(null);
  useEffect(() => {
    if (status === "online" && !config) api.config().then(setConfig).catch(() => {});
  }, [status, config]);
  return config;
}
