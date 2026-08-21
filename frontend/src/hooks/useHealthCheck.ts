import { useEffect, useState } from "react";

export function useHealthCheck() {
  const [isHealthy, setIsHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    fetch(`${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"}/api/health`)
      .then((response) => setIsHealthy(response.ok))
      .catch(() => setIsHealthy(false));
  }, []);

  return isHealthy;
}
