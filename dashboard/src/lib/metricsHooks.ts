'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  DashboardResponse,
  DashboardMetrics,
  MaxTimePerPersonData,
  MaxTimePerPersonResponse,
} from '@/types/metrics';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const MOCK_DASHBOARD_DATA: DashboardResponse = {
  daily: [
    {
      id: '1',
      date: new Date().toISOString().split('T')[0],
      totalVisitors: 0,
      peakHour: '00:00',
      averageDwellTime: 0,
    },
  ],
};

export function transformToDashboardMetrics(data: DashboardResponse): DashboardMetrics {
  const latestDaily = data.daily && data.daily.length > 0 ? data.daily[0] : MOCK_DASHBOARD_DATA.daily[0];
  return {
    totalVisitors: latestDaily.totalVisitors ?? 0,
    peakHour: latestDaily.peakHour ?? 'N/A',
    averageDwellTime: latestDaily.averageDwellTime ?? 0,
    date: latestDaily.date ?? new Date().toISOString().split('T')[0],
  };
}

export function useDashboardData(
  viewMode: string = 'daily',
  date?: string,
  zoneId?: number
) {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const params = new URLSearchParams({ viewMode });
      if (date) params.append('date', date);
      if (zoneId !== undefined) params.append('zone_id', String(zoneId));

      const response = await fetch(`${API_BASE_URL}/api/dashboard?${params.toString()}`);
      if (!response.ok) {
        throw new Error(`HTTP error ${response.status}`);
      }

      const result: DashboardResponse = await response.json();
      setData(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error al conectar con la API';
      setError(message);
      setData(MOCK_DASHBOARD_DATA);
    } finally {
      setLoading(false);
    }
  }, [viewMode, date, zoneId]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return {
    data,
    loading,
    error,
    refreshData: fetchData,
  };
}

export function useMaxTimePerPerson(
  startDate?: string,
  endDate?: string,
  zoneId?: number
) {
  const [data, setData] = useState<MaxTimePerPersonData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchMaxTime = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const params = new URLSearchParams();
      if (startDate) params.append('start_date', startDate);
      if (endDate) params.append('end_date', endDate);
      if (zoneId !== undefined) params.append('zone_id', String(zoneId));

      const queryString = params.toString();
      const url = `${API_BASE_URL}/api/metrics/max-time-per-person${queryString ? `?${queryString}` : ''}`;

      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`HTTP error ${response.status}`);
      }

      const result: MaxTimePerPersonResponse = await response.json();
      setData(result.success ? result.data : null);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error al obtener tiempo máximo';
      setError(message);
      setData(null);
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, zoneId]);

  useEffect(() => {
    fetchMaxTime();
  }, [fetchMaxTime]);

  return {
    data,
    loading,
    error,
    refreshData: fetchMaxTime,
  };
}
