'use client';

import { useState, useCallback } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface Point {
  x: number;
  y: number;
}

export interface Zone {
  id: number;
  zone_name: string;
  zone_type: string;
  coordinates: number[][][];
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
}

export function useZones() {
  const [zones, setZones] = useState<Zone[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  const fetchZones = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/api/zones`);
      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.detail || data.message || 'Error al obtener las zonas');
      }

      setZones(data.zones || []);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error desconocido al cargar zonas';
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const createZone = useCallback(
    async (zoneName: string, zoneType: string, coordinates: Point[][]): Promise<boolean> => {
      setLoading(true);
      setError(null);

      try {
        const formattedCoordinates: number[][][] = coordinates.map((polygon) =>
          polygon.map((point) => [Math.round(point.x), Math.round(point.y)])
        );

        const response = await fetch(`${API_BASE_URL}/api/zones`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            zone_name: zoneName,
            zone_type: zoneType,
            coordinates: formattedCoordinates,
          }),
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
          throw new Error(data.detail || data.message || 'Error al crear la zona');
        }

        await fetchZones();
        return true;
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Error desconocido al crear zona';
        setError(message);
        return false;
      } finally {
        setLoading(false);
      }
    },
    [fetchZones]
  );

  const deleteZone = useCallback(
    async (zoneId: number): Promise<boolean> => {
      setLoading(true);
      setError(null);

      try {
        const response = await fetch(`${API_BASE_URL}/api/zones/${zoneId}`, {
          method: 'DELETE',
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
          throw new Error(data.detail || data.message || 'Error al eliminar la zona');
        }

        setZones((prev) => prev.filter((z) => z.id !== zoneId));
        return true;
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Error desconocido al eliminar zona';
        setError(message);
        return false;
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return {
    zones,
    loading,
    error,
    fetchZones,
    createZone,
    deleteZone,
    clearError,
  };
}
