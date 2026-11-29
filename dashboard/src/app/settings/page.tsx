'use client';

import { ArrowLeft, Eye, Settings as SettingsIcon, MapPin, Plus, Trash2, X, Play, Download, RefreshCw, Film, CheckCircle2, Clock, AlertTriangle } from 'lucide-react';
import { useState, useEffect } from 'react';
import VideoUpload from '@/components/VideoUpload';
import PolygonCanvas from '@/components/PolygonCanvas';
import ProcessForm from '@/components/ProcessForm';
import { useZones, type Point } from '@/lib/zonesHooks';
import { useProcesses, getProcessDownloadUrl } from '@/lib/processHooks';

export default function Settings() {
  const [activeTab, setActiveTab] = useState<'system' | 'zone-management' | 'zone-config'>('system');
  const [extractedFrameUrl, setExtractedFrameUrl] = useState<string>('');
  const [lastUploadedBlobName, setLastUploadedBlobName] = useState<string>('');
  const [showSuccessMessage, setShowSuccessMessage] = useState<string>('');
  const [showProcessForm, setShowProcessForm] = useState(false);
  const [selectedZone, setSelectedZone] = useState<{ id: number; name: string; type: string } | null>(null);

  const { zones, loading, error, fetchZones, createZone, deleteZone, clearError } = useZones();
  const {
    processes,
    loading: processesLoading,
    fetchProcesses,
    deleteProcess,
  } = useProcesses();

  useEffect(() => {
    fetchZones();
    fetchProcesses();
  }, [fetchZones, fetchProcesses]);

  // Auto-refrescar la lista de procesos cada 5 segundos mientras haya procesos en ejecución
  useEffect(() => {
    const hasRunning = processes.some((p) => !p.is_done || p.status === 'processing');
    if (!hasRunning) return;

    const timer = setInterval(() => {
      fetchProcesses();
    }, 5000);

    return () => clearInterval(timer);
  }, [processes, fetchProcesses]);

  const handleBackToDashboard = () => {
    window.location.href = '/';
  };

  const handleFrameExtracted = (imageUrl: string) => {
    setExtractedFrameUrl(imageUrl);
  };

  const handleSaveZone = async (zoneName: string, zoneType: string, coordinates: Point[][]) => {
    const success = await createZone(zoneName, zoneType, coordinates);

    if (success) {
      setShowSuccessMessage(`Zona "${zoneName}" creada exitosamente`);
      setTimeout(() => setShowSuccessMessage(''), 3000);
    }
  };

  const handleDeleteZone = async (zoneId: number, zoneName: string) => {
    if (confirm(`¿Estás seguro de que quieres eliminar la zona "${zoneName}"?`)) {
      const success = await deleteZone(zoneId);

      if (success) {
        setShowSuccessMessage(`Zona "${zoneName}" eliminada exitosamente`);
        setTimeout(() => setShowSuccessMessage(''), 3000);
      }
    }
  };

  const handleDeleteProcess = async (processId: number, processName: string) => {
    if (confirm(`¿Eliminar el proceso "${processName}"?`)) {
      const success = await deleteProcess(processId);
      if (success) {
        setShowSuccessMessage(`Proceso "${processName}" eliminado`);
        setTimeout(() => setShowSuccessMessage(''), 3000);
      }
    }
  };

  const handleProcessZone = (zoneId: number, zoneName: string, zoneType: string) => {
    setSelectedZone({ id: zoneId, name: zoneName, type: zoneType });
    setShowProcessForm(true);
  };

  const handleCloseProcessForm = () => {
    setShowProcessForm(false);
    setSelectedZone(null);
  };

  const handleProcessSuccess = (message: string) => {
    setShowSuccessMessage(message);
    fetchProcesses();
    setTimeout(() => setShowSuccessMessage(''), 5000);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center space-x-3">
              <button
                onClick={handleBackToDashboard}
                className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
              >
                <ArrowLeft className="h-5 w-5 text-gray-600" />
              </button>
              <div className="p-2 bg-blue-600 rounded-lg">
                <Eye className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Configuración</h1>
                <p className="text-sm text-gray-600">Gestión de zonas, videos en Azure Storage y procesos</p>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="max-w-6xl mx-auto">
          {/* Tabs Navigation */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 mb-6">
            <div className="border-b border-gray-200">
              <nav className="-mb-px flex space-x-8 px-6">
                <button
                  onClick={() => setActiveTab('system')}
                  className={`py-4 px-1 border-b-2 font-medium text-sm ${
                    activeTab === 'system'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <SettingsIcon className="h-4 w-4" />
                    Información del Sistema
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('zone-management')}
                  className={`py-4 px-1 border-b-2 font-medium text-sm ${
                    activeTab === 'zone-management'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <MapPin className="h-4 w-4" />
                    Gestión de Zonas y Procesos
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('zone-config')}
                  className={`py-4 px-1 border-b-2 font-medium text-sm ${
                    activeTab === 'zone-config'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <Plus className="h-4 w-4" />
                    Configuración de Zonas
                  </div>
                </button>
              </nav>
            </div>
          </div>

          {/* Success Message */}
          {showSuccessMessage && (
            <div className="mb-6 bg-green-50 border border-green-200 rounded-lg p-4">
              <div className="flex items-center">
                <div className="w-2 h-2 bg-green-400 rounded-full mr-3"></div>
                <p className="text-sm text-green-800">{showSuccessMessage}</p>
              </div>
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div className="mb-6 bg-red-50 border border-red-200 rounded-lg p-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center">
                  <div className="w-2 h-2 bg-red-400 rounded-full mr-3"></div>
                  <p className="text-sm text-red-800">{error}</p>
                </div>
                <button
                  onClick={clearError}
                  className="text-red-400 hover:text-red-600"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>
          )}

          {/* Tab Content: Sistema */}
          {activeTab === 'system' && (
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-8 mb-8">
              <div className="flex items-center mb-6">
                <div className="p-3 bg-blue-100 rounded-lg mr-4">
                  <SettingsIcon className="h-6 w-6 text-blue-600" />
                </div>
                <div>
                  <h2 className="text-xl font-semibold text-gray-900">Información del Sistema</h2>
                  <p className="text-sm text-gray-600">Estado actual del dashboard, API y Azure Blob Storage</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="bg-gray-50 rounded-lg p-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-4">Servicios</h3>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-gray-600">FastAPI Server:</span>
                      <span className="text-sm font-medium text-green-600">Activo (:8000)</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-gray-600">Almacenamiento de Videos:</span>
                      <span className="text-sm font-medium text-blue-600">Azure Blob Storage (videos-raw / videos-processed)</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-gray-600">Base de Datos:</span>
                      <span className="text-sm font-medium text-gray-900">PostgreSQL 15</span>
                    </div>
                  </div>
                </div>

                <div className="bg-gray-50 rounded-lg p-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-4">Funcionalidades Disponibles</h3>
                  <div className="space-y-3">
                    <div className="flex items-center">
                      <div className="w-2 h-2 bg-green-400 rounded-full mr-3"></div>
                      <span className="text-sm text-gray-600">Subida de Videos a Azure Blob Storage</span>
                    </div>
                    <div className="flex items-center">
                      <div className="w-2 h-2 bg-green-400 rounded-full mr-3"></div>
                      <span className="text-sm text-gray-600">Generación y Descarga de Video Anotado (H.264)</span>
                    </div>
                    <div className="flex items-center">
                      <div className="w-2 h-2 bg-green-400 rounded-full mr-3"></div>
                      <span className="text-sm text-gray-600">Métricas de Permanencia y Hora Pico por Zona</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Tab de Gestión de Zonas y Procesos */}
          {activeTab === 'zone-management' && (
            <div className="space-y-8">
              {/* 1. Lista de Zonas Existentes */}
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-6">
                  <div className="flex items-center">
                    <div className="p-3 bg-blue-100 rounded-lg mr-4">
                      <MapPin className="h-6 w-6 text-blue-600" />
                    </div>
                    <div>
                      <h2 className="text-xl font-semibold text-gray-900">Zonas Configuradas</h2>
                      <p className="text-sm text-gray-600">
                        {loading ? 'Cargando...' : `${zones.length} zona(s) configurada(s)`}
                      </p>
                    </div>
                  </div>

                  <button
                    onClick={() => fetchZones()}
                    disabled={loading}
                    className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400"
                  >
                    <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
                    Actualizar
                  </button>
                </div>

                {loading && (
                  <div className="text-center py-8">
                    <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                    <p className="mt-2 text-sm text-gray-600">Cargando zonas...</p>
                  </div>
                )}

                {!loading && zones.length === 0 && (
                  <div className="text-center py-12">
                    <MapPin className="mx-auto h-12 w-12 text-gray-400" />
                    <h3 className="mt-2 text-sm font-medium text-gray-900">No hay zonas configuradas</h3>
                    <p className="mt-1 text-sm text-gray-500">
                      Ve a la pestaña &quot;Configuración de Zonas&quot; para crear tu primera zona de detección.
                    </p>
                  </div>
                )}

                {!loading && zones.length > 0 && (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {zones.map((zone) => (
                      <div key={zone.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                        <div className="flex items-start justify-between mb-3">
                          <div>
                            <h3 className="font-medium text-gray-900">{zone.zone_name}</h3>
                            <p className="text-sm text-gray-500 capitalize">{zone.zone_type}</p>
                          </div>

                          <div className="flex items-center space-x-1">
                            <button
                              onClick={() => handleProcessZone(zone.id, zone.zone_name, zone.zone_type)}
                              className="p-1 text-gray-400 hover:text-blue-600 transition-colors"
                              title="Procesar zona"
                            >
                              <Play className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => handleDeleteZone(zone.id, zone.zone_name)}
                              className="p-1 text-gray-400 hover:text-red-600 transition-colors"
                              title="Eliminar zona"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </div>
                        </div>

                        <div className="space-y-2">
                          <div className="text-xs text-gray-600">
                            <span className="font-medium">Polígonos:</span> {zone.coordinates.length}
                          </div>

                          {zone.coordinates.map((polygon, index) => (
                            <div key={index} className="text-xs text-gray-500">
                              <span className="font-medium">Polígono {index + 1}:</span> {polygon.length} puntos
                            </div>
                          ))}
                        </div>

                        <div className="mt-3 pt-3 border-t border-gray-100">
                          <div className="flex items-center justify-between">
                            <div className="text-xs text-gray-400">
                              Creada: {zone.created_at ? new Date(zone.created_at).toLocaleDateString() : 'N/A'}
                            </div>
                            <button
                              onClick={() => handleProcessZone(zone.id, zone.zone_name, zone.zone_type)}
                              className="flex items-center gap-1 px-2.5 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors"
                            >
                              <Play className="h-3 w-3" />
                              Procesar Video
                            </button>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* 2. Historial de Procesos y Descarga de Videos Procesados */}
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-6">
                  <div className="flex items-center">
                    <div className="p-3 bg-indigo-100 rounded-lg mr-4">
                      <Film className="h-6 w-6 text-indigo-600" />
                    </div>
                    <div>
                      <h2 className="text-xl font-semibold text-gray-900">Procesos y Videos Procesados</h2>
                      <p className="text-sm text-gray-600">
                        Sigue el estado del análisis con YOLO y descarga el video anotado resultante
                      </p>
                    </div>
                  </div>

                  <button
                    onClick={() => fetchProcesses()}
                    disabled={processesLoading}
                    className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200"
                  >
                    <RefreshCw className={`h-4 w-4 ${processesLoading ? 'animate-spin' : ''}`} />
                    Refrescar
                  </button>
                </div>

                {processes.length === 0 ? (
                  <div className="text-center py-10 text-gray-500 text-sm">
                    Aún no se han ejecutado procesos de análisis. Haz clic en &quot;Procesar Video&quot; sobre una zona configurada.
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200 text-sm">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-4 py-3 text-left font-medium text-gray-600">ID / Proceso</th>
                          <th className="px-4 py-3 text-left font-medium text-gray-600">Zona</th>
                          <th className="px-4 py-3 text-left font-medium text-gray-600">Video Fuente</th>
                          <th className="px-4 py-3 text-left font-medium text-gray-600">Estado</th>
                          <th className="px-4 py-3 text-right font-medium text-gray-600">Acciones</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-100">
                        {processes.map((proc) => {
                          const status = proc.status || (proc.is_done ? 'completed' : 'processing');
                          const canDownload = status === 'completed' && Boolean(proc.processed_video_path);

                          return (
                            <tr key={proc.id} className="hover:bg-gray-50">
                              <td className="px-4 py-3">
                                <div className="font-medium text-gray-900">
                                  #{proc.id} — {proc.process_name}
                                </div>
                                <div className="text-xs text-gray-500">Modelo: {proc.model_id}</div>
                              </td>
                              <td className="px-4 py-3 text-gray-700">
                                {proc.zone_name || `Zona #${proc.zone_id}`}
                              </td>
                              <td className="px-4 py-3">
                                <code className="text-xs bg-gray-100 px-2 py-0.5 rounded text-gray-700">
                                  {proc.video_path}
                                </code>
                              </td>
                              <td className="px-4 py-3">
                                {status === 'processing' && (
                                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-100 text-amber-800">
                                    <Clock className="h-3.5 w-3.5 animate-spin" />
                                    Procesando...
                                  </span>
                                )}
                                {status === 'completed' && (
                                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                                    <CheckCircle2 className="h-3.5 w-3.5" />
                                    Completado
                                  </span>
                                )}
                                {status === 'failed' && (
                                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800">
                                    <AlertTriangle className="h-3.5 w-3.5" />
                                    Error
                                  </span>
                                )}
                              </td>
                              <td className="px-4 py-3 text-right">
                                <div className="flex items-center justify-end gap-2">
                                  {canDownload && (
                                    <a
                                      href={getProcessDownloadUrl(proc.id)}
                                      download
                                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors"
                                    >
                                      <Download className="h-3.5 w-3.5" />
                                      Descargar Video Procesado
                                    </a>
                                  )}
                                  <button
                                    onClick={() => handleDeleteProcess(proc.id, proc.process_name)}
                                    className="p-1.5 text-gray-400 hover:text-red-600 rounded transition-colors"
                                    title="Eliminar proceso"
                                  >
                                    <Trash2 className="h-4 w-4" />
                                  </button>
                                </div>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Tab de Configuración de Zonas */}
          {activeTab === 'zone-config' && (
            <div className="space-y-6">
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="flex items-center mb-6">
                  <div className="p-3 bg-purple-100 rounded-lg mr-4">
                    <Plus className="h-6 w-6 text-purple-600" />
                  </div>
                  <div>
                    <h2 className="text-xl font-semibold text-gray-900">Crear Nueva Zona</h2>
                    <p className="text-sm text-gray-600">
                      Carga un video (se guardará automáticamente en Azure Storage) y dibuja los polígonos de detección
                    </p>
                  </div>
                </div>

                <div className="space-y-6">
                  <div className="space-y-4">
                    <h3 className="text-lg font-medium text-gray-900">1. Cargar Video</h3>
                    <VideoUpload
                      onFrameExtracted={handleFrameExtracted}
                      onVideoUploaded={(blobName) => setLastUploadedBlobName(blobName)}
                      className="max-w-2xl"
                    />
                  </div>

                  <div className="space-y-4">
                    <h3 className="text-lg font-medium text-gray-900">2. Dibujar Múltiples Polígonos</h3>
                    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
                      <PolygonCanvas
                        imageUrl={extractedFrameUrl}
                        onSaveZone={handleSaveZone}
                        className="min-h-[700px]"
                      />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </main>

      {/* Process Form Modal */}
      {showProcessForm && selectedZone && (
        <ProcessForm
          zoneId={selectedZone.id}
          zoneName={selectedZone.name}
          zoneType={selectedZone.type}
          defaultVideoPath={lastUploadedBlobName}
          onClose={handleCloseProcessForm}
          onSuccess={handleProcessSuccess}
        />
      )}
    </div>
  );
}
