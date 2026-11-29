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
  processed_video_path?: string | null;
  status?: 'processing' | 'completed' | 'failed' | string;
  is_done: boolean;
  zone_name?: string;
  zone_type?: string;
}

export interface UploadedVideo {
  blob_name: string;
  video_path: string;
  original_filename?: string;
  size_bytes: number;
  created_at?: string;
  source?: string;
  azure_uploaded?: boolean;
}

export function getProcessDownloadUrl(processId: number): string {
  return `${API_BASE_URL}/api/processes/${processId}/download`;
}

export function useProcesses() {
  const [processes, setProcesses] = useState<ProcessItem[]>([]);
  const [uploadedVideos, setUploadedVideos] = useState<UploadedVideo[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [uploadingVideo, setUploadingVideo] = useState<boolean>(false);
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

  const fetchUploadedVideos = useCallback(async (): Promise<UploadedVideo[]> => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/videos`);
      const data = await response.json();
      if (response.ok && data.success) {
        const list: UploadedVideo[] = data.videos || [];
        setUploadedVideos(list);
        return list;
      }
      return [];
    } catch {
      return [];
    }
  }, []);

  const uploadVideoFile = useCallback(async (file: File): Promise<UploadedVideo | null> => {
    setUploadingVideo(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch(`${API_BASE_URL}/api/videos/upload`, {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.detail || data.message || 'Error al subir el video');
      }

      const uploaded: UploadedVideo = {
        blob_name: data.blob_name,
        video_path: data.video_path,
        original_filename: data.original_filename,
        size_bytes: data.size_bytes,
        azure_uploaded: data.azure_uploaded,
      };

      setUploadedVideos((prev) => [uploaded, ...prev.filter((v) => v.blob_name !== uploaded.blob_name)]);
      return uploaded;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error desconocido al subir video';
      setError(message);
      return null;
    } finally {
      setUploadingVideo(false);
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

  const deleteProcess = useCallback(async (processId: number): Promise<boolean> => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/processes/${processId}`, {
        method: 'DELETE',
      });
      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.detail || data.message || 'Error al eliminar proceso');
      }
      setProcesses((prev) => prev.filter((p) => p.id !== processId));
      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error al eliminar proceso';
      setError(message);
      return false;
    }
  }, []);

  return {
    processes,
    uploadedVideos,
    loading,
    uploadingVideo,
    error,
    fetchProcesses,
    fetchUploadedVideos,
    uploadVideoFile,
    createProcess,
    deleteProcess,
  };
}
