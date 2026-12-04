import React, { useState } from 'react';
import {
  BackendStatusIndicator,
  createBackendConnectivityStack,
  useBackendConnectivity,
} from '@mapeo/shared';
import { Sidebar } from './components/Sidebar';
import { useAsyncFileIngestion } from './hooks/useAsyncFileIngestion';
import { AsyncJobsProgressTray } from './components/ui/AsyncJobsProgressTray';

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api/v1';
const loaderConnectivity = createBackendConnectivityStack({ apiBase: API_BASE });

class AppErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { error: Error | null }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { error: null };
  }
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  render() {
    if (this.state.error) {
      return (
        <div
          style={{
            padding: '2rem',
            fontFamily: 'sans-serif',
            maxWidth: '50rem',
            margin: '2rem auto',
            border: '2px solid #B91C1C',
            borderRadius: '0.5rem',
            background: '#FEF2F2',
            color: '#7F1D1D',
          }}
        >
          <h2 style={{ marginTop: 0 }}>⚠️ Error en tiempo de ejecución (React)</h2>
          <pre
            style={{
              whiteSpace: 'pre-wrap',
              fontSize: '0.85rem',
              background: '#FFFFFF',
              padding: '1rem',
              borderRadius: '0.375rem',
              border: '1px solid #FCA5A5',
            }}
          >
            {this.state.error.message}
          </pre>
          <button
            type="button"
            onClick={() => this.setState({ error: null })}
            style={{ padding: '0.5rem 1rem', cursor: 'pointer', fontWeight: 700 }}
          >
            Reintentar
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

export default function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const { snapshot: connectivity, checkNow: checkBackendHealth } = useBackendConnectivity(
    loaderConnectivity.connectivityMonitor
  );
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const notify = (msg: string) => {
    setStatusMessage(msg);
    setTimeout(() => setStatusMessage(null), 4000);
  };

  const {
    jobs: asyncJobs,
    submitFile: handleUploadMasterFile,
    submitBatch: handleUploadMasterBatch,
    dismissJob: dismissAsyncJob,
  } = useAsyncFileIngestion((completedJob) => {
    notify(`Procesamiento finalizado: ${completedJob.filename} (${completedJob.masterFolder})`);
  });

  return (
    <AppErrorBoundary>
      <div className="st-app">
        <Sidebar
          collapsed={sidebarCollapsed}
          onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
          asyncJobs={asyncJobs}
          onDismissAsyncJob={dismissAsyncJob}
          onSubmitMasterFile={(file, folder, ejercicioAnio, quarterCode, marcoOverride, onProgress, draft) =>
            handleUploadMasterFile(
              file,
              folder,
              marcoOverride ?? 'SEC',
              {
                ejercicioAnio: ejercicioAnio !== undefined && quarterCode ? ejercicioAnio : undefined,
                quarterCode: ejercicioAnio !== undefined && quarterCode ? quarterCode : undefined,
                draft: draft ?? 'FALSE',
                onProgress,
              }
            )
          }
          onSubmitMasterBatch={(
            files,
            folder,
            ejercicioAnio,
            quarterCode,
            marcoOverride,
            onFileProgress,
            onAllCompleted,
            draft
          ) =>
            handleUploadMasterBatch(
              files,
              folder,
              marcoOverride ?? 'SEC',
              {
                ejercicioAnio: ejercicioAnio !== undefined && quarterCode ? ejercicioAnio : undefined,
                quarterCode: ejercicioAnio !== undefined && quarterCode ? quarterCode : undefined,
                draft: draft ?? 'FALSE',
                onFileProgress,
                onAllCompleted,
              }
            )
          }
        />

        <main className="st-main">
          {statusMessage && (
            <div className="st-header-bar">
              <div className="st-status-widget" style={{ fontSize: '0.625rem' }}>
                ✓ {statusMessage}
              </div>
            </div>
          )}

          <AsyncJobsProgressTray jobs={asyncJobs} onDismiss={dismissAsyncJob} />

          <div className="ypf-brand-header">
            <div className="ypf-brand-title-wrap">
              <img
                src="/brand/YPF-sin-fondo.svg"
                alt="YPF"
                style={{ height: '2rem', width: 'auto', display: 'block' }}
              />
              <div style={{ borderLeft: '2px solid #7FD4FA', paddingLeft: '0.85rem' }}>
                <h1 className="st-title">📦 Cargador de Datos</h1>
                <p className="st-caption" style={{ margin: '0.15rem 0 0 0' }}>
                  <BackendStatusIndicator
                    snapshot={connectivity}
                    onlineLabel="🟢 Conectado con el backend"
                    onRetry={() => {
                      void checkBackendHealth();
                    }}
                  />
                </p>
              </div>
            </div>
            <img
              src="/brand/Perforacion.svg"
              alt="Operaciones YPF"
              style={{ height: '2.125rem', width: 'auto', opacity: 0.85 }}
            />
          </div>
        </main>
      </div>
    </AppErrorBoundary>
  );
}
