'use client';

import { useState, useCallback } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface ProcessRequest {
  zone_id: number;
  process_name: string;
  model_id: string;
  start_time: string;
  end_time: string;
  video_path: string;
}

export interface ProcessItem extends ProcessRequest {
  id: number;
  is_done: boolean;
  zone_name?: string;
  zone_type?: string;
}

export function useProcesses() {
  const [processes, setProcesses] = useState<ProcessItem[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchProcesses = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/api/processes`);
      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.detail || data.message || 'Error al obtener procesos');
      }

      setProcesses(data.processes || []);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error desconocido al obtener procesos';
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const createProcess = useCallback(async (processData: ProcessRequest): Promise<boolean> => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/api/processes`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(processData),
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.detail || data.message || 'Error al crear el proceso');
      }

      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error desconocido al crear proceso';
      setError(message);
      return false;
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    processes,
    loading,
    error,
    fetchProcesses,
    createProcess,
  };
}
