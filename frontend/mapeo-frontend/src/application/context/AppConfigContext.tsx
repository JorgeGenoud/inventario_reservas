import React, { createContext, useContext, useEffect, useMemo, useRef, useState, ReactNode, useCallback } from 'react';
import { AppConfig } from '../../domain/models/AppConfig';

export interface RolloverQuarterResult {
  status: string;
  q_previous: string;
  q_actual: string;
  demoted_actual_count: number;
  promoted_draft_count: number;
  config: AppConfig;
}

interface AppConfigContextValue {
  config: AppConfig;
  q_actual: string;
  loading: boolean;
  updateConfig: (changes: Partial<AppConfig>) => Promise<void>;
  rolloverQuarter: (targetQuarter: string) => Promise<RolloverQuarterResult>;
  reloadConfig: () => Promise<void>;
}

const DEFAULT_CONFIG: AppConfig = {
  q_actual: 'Q3',
};

const AppConfigContext = createContext<AppConfigContextValue | undefined>(undefined);

export const AppConfigProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [config, setConfig] = useState<AppConfig>(DEFAULT_CONFIG);
  const [loading, setLoading] = useState<boolean>(true);
  const lastFetchedAtRef = useRef<number>(0);

  const fetchConfig = useCallback(async () => {
    lastFetchedAtRef.current = Date.now();
    try {
      const res = await fetch('/api/v1/config');
      if (res.ok) {
        const data = await res.json();
        if (data && typeof data === 'object') {
          setConfig((prev) => ({ ...prev, ...data }));
        }
      }
    } catch (err) {
      console.warn('[AppConfig] No se pudo obtener la configuración del backend. Usando defaults.', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchConfig();

    // Propagación a clientes (Punto 6): revalida al recuperar foco con throttle de 30s (ADR-038)
    const onFocus = () => {
      if (Date.now() - lastFetchedAtRef.current >= 30_000) {
        void fetchConfig();
      }
    };
    window.addEventListener('focus', onFocus);
    return () => {
      window.removeEventListener('focus', onFocus);
    };
  }, [fetchConfig]);

  const updateConfig = useCallback(async (changes: Partial<AppConfig>) => {
    try {
      const res = await fetch('/api/v1/config', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(changes),
      });
      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || 'Error actualizando configuración');
      }
      const data = await res.json();
      if (data && data.config) {
        setConfig(data.config);
      }
    } catch (error) {
      console.error('[AppConfig] Error en updateConfig:', error);
      throw error;
    }
  }, []);

  const rolloverQuarter = useCallback(async (targetQuarter: string): Promise<RolloverQuarterResult> => {
    try {
      const res = await fetch('/api/v1/config/rollover-quarter', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ q_actual: targetQuarter }),
      });
      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || 'Error ejecutando rollover trimestral');
      }
      const data: RolloverQuarterResult = await res.json();
      if (data && data.config) {
        setConfig(data.config);
      }
      return data;
    } catch (error) {
      console.error('[AppConfig] Error en rolloverQuarter:', error);
      throw error;
    }
  }, []);

  const contextValue = useMemo<AppConfigContextValue>(
    () => ({
      config,
      q_actual: config.q_actual || 'Q3',
      loading,
      updateConfig,
      rolloverQuarter,
      reloadConfig: fetchConfig,
    }),
    [config, loading, updateConfig, rolloverQuarter, fetchConfig]
  );

  return (
    <AppConfigContext.Provider value={contextValue}>
      {children}
    </AppConfigContext.Provider>
  );
};

export const useAppConfig = (): AppConfigContextValue => {
  const context = useContext(AppConfigContext);
  if (!context) {
    throw new Error('useAppConfig debe utilizarse dentro de un <AppConfigProvider>');
  }
  return context;
};
