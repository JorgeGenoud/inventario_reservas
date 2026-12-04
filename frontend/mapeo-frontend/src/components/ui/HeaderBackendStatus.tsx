import React from 'react';
import {
  BackendStatusIndicator,
  type BackendConnectivityMonitor,
  useBackendConnectivity,
} from '@mapeo/shared';

export interface HeaderBackendStatusProps {
  readonly monitor: BackendConnectivityMonitor;
  readonly isLoadingData: boolean;
  readonly loadingLabel: string;
  readonly onlineLabel: string;
  readonly onRetry: () => void;
}

/**
 * Componente hoja que encapsula `useBackendConnectivity` para aislar
 * el ciclo de vida del health check (30s) fuera del árbol raíz `App` (ADR-038 / SRP).
 */
export const HeaderBackendStatus: React.FC<HeaderBackendStatusProps> = React.memo(
  ({ monitor, isLoadingData, loadingLabel, onlineLabel, onRetry }) => {
    const { snapshot, checkNow } = useBackendConnectivity(monitor);

    return (
      <BackendStatusIndicator
        snapshot={snapshot}
        isLoadingData={isLoadingData}
        loadingLabel={loadingLabel}
        onlineLabel={onlineLabel}
        onRetry={() => {
          void checkNow();
          onRetry();
        }}
      />
    );
  }
);

HeaderBackendStatus.displayName = 'HeaderBackendStatus';
