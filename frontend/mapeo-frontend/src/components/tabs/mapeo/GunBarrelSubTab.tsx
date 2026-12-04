import React from 'react';
import { Alert, Button, MenuItem, Select, Slider } from '@mui/material';
import type { WellRecord } from '../../../domain/models/well';
import type { CategoryMode, ColorMode, LabelMode, MarcoType } from '../../../domain/selectorAndFilters';
import type { GunBarrelResponseDto } from '../../../api/mastersApi';
import { Checkbox, KpiRow } from '../../ui/StreamlitWidgets';
import { GunBarrelChart } from '../../charts/GunBarrelChart';
import { GunBarrelGuideMap } from '../../charts/GunBarrelGuideMap';

export interface GunBarrelSubTabProps {
  wells: WellRecord[];
  uniquePads: number;
  uniqueNiveles: number;
  marco: MarcoType;
  categoryMode: CategoryMode;
  colorMode: ColorMode;
  labelMode: LabelMode;
  colorMap: Record<string, string>;
  calcGunBarrel: boolean;
  onChangeCalcGunBarrel: (v: boolean) => void;
  gunBarrelError: string | null;
  onRetryGunBarrel: () => void;
  gunGuideMode: 'Ninguna' | 'Línea vertical X' | 'Línea horizontal Y';
  onChangeGunGuideMode: (v: 'Ninguna' | 'Línea vertical X' | 'Línea horizontal Y') => void;
  gunAxisMode: 'Automático simple' | 'Este-Oeste / X fijo' | 'Norte-Sur / Y fijo';
  onChangeGunAxisMode: (v: 'Automático simple' | 'Este-Oeste / X fijo' | 'Norte-Sur / Y fijo') => void;
  gunToleranceM: number;
  onChangeGunToleranceM: (v: number) => void;
  gunLineValue: number | null;
  onSelectLineValue: (v: number | null) => void;
  liveGunBarrel: GunBarrelResponseDto | null;
}

export const GunBarrelSubTab: React.FC<GunBarrelSubTabProps> = ({
  wells,
  uniquePads,
  uniqueNiveles,
  marco,
  categoryMode,
  colorMode,
  labelMode,
  colorMap,
  calcGunBarrel,
  onChangeCalcGunBarrel,
  gunBarrelError,
  onRetryGunBarrel,
  gunGuideMode,
  onChangeGunGuideMode,
  gunAxisMode,
  onChangeGunAxisMode,
  gunToleranceM,
  onChangeGunToleranceM,
  gunLineValue,
  onSelectLineValue,
  liveGunBarrel,
}) => (
  <div>
    {gunBarrelError && (
      <Alert
        severity="warning"
        sx={{ mb: 1, fontSize: '0.84rem' }}
        action={
          <Button color="inherit" size="small" onClick={onRetryGunBarrel}>
            Reintentar
          </Button>
        }
      >
        No se pudo calcular Gun Barrel: {gunBarrelError}
      </Alert>
    )}
    <Alert severity="info" sx={{ mb: 1, fontSize: '0.84rem' }}>
      Gun Barrel se calcula bajo demanda para mantener rápida la carga general del tablero.
      Activá la opción inferior si necesitás visualizar esta sección.
    </Alert>
    <Checkbox label="Calcular Gun Barrel" checked={calcGunBarrel} onChange={onChangeCalcGunBarrel} />
    {!calcGunBarrel ? (
      <Alert severity="info" variant="outlined" sx={{ fontSize: '0.84rem' }}>
        Gun Barrel desactivado. Activá &apos;Calcular Gun Barrel&apos; para construir la visualización.
      </Alert>
    ) : (
      <div>
        <div className="st-cols-3" style={{ marginBottom: '0.6rem' }}>
          <div className="st-field">
            <label className="st-label">Línea guía de selección</label>
            <Select
              fullWidth
              value={gunGuideMode}
              onChange={(e) => onChangeGunGuideMode(e.target.value as 'Ninguna' | 'Línea vertical X' | 'Línea horizontal Y')}
            >
              <MenuItem value="Ninguna">Ninguna</MenuItem>
              <MenuItem value="Línea vertical X">Línea vertical X</MenuItem>
              <MenuItem value="Línea horizontal Y">Línea horizontal Y</MenuItem>
            </Select>
          </div>
          <div className="st-field">
            <label className="st-label">Eje horizontal Gun Barrel</label>
            <Select
              fullWidth
              value={gunAxisMode}
              onChange={(e) => onChangeGunAxisMode(e.target.value as 'Automático simple' | 'Este-Oeste / X fijo' | 'Norte-Sur / Y fijo')}
            >
              <MenuItem value="Automático simple">Automático simple</MenuItem>
              <MenuItem value="Este-Oeste / X fijo">Este-Oeste / X fijo</MenuItem>
              <MenuItem value="Norte-Sur / Y fijo">Norte-Sur / Y fijo</MenuItem>
            </Select>
          </div>
          <div className="st-field">
            <label className="st-label">Tolerancia de línea guía [m]: {gunToleranceM} m</label>
            <Slider
              min={50}
              max={2500}
              step={50}
              value={gunToleranceM}
              valueLabelDisplay="auto"
              onChange={(_e, val) => onChangeGunToleranceM(Number(val))}
            />
          </div>
        </div>
        <KpiRow
          items={[
            { label: 'Pozos Gun Barrel', value: String(liveGunBarrel ? liveGunBarrel.kpis.pozos_gun_barrel : wells.length) },
            { label: 'Pads', value: String(liveGunBarrel ? liveGunBarrel.kpis.pads : uniquePads) },
            { label: 'Landings', value: String(liveGunBarrel ? liveGunBarrel.kpis.landings : uniqueNiveles) },
            { label: 'Eje Gun Barrel', value: liveGunBarrel ? liveGunBarrel.kpis.eje_efectivo : (gunGuideMode === 'Línea vertical X' ? 'Norte-Sur / Y' : 'Este-Oeste / X') },
            { label: 'Espaciamiento Mediano', value: `${liveGunBarrel ? liveGunBarrel.kpis.espaciamiento_mediano_m : 265} m` },
          ]}
        />
        <GunBarrelGuideMap
          wells={wells}
          guideMode={gunGuideMode}
          lineValue={gunLineValue ?? liveGunBarrel?.guide_info.line_value ?? null}
          toleranceM={gunToleranceM}
          onSelectLineValue={onSelectLineValue}
        />
        <GunBarrelChart
          gunBarrel={liveGunBarrel}
          wells={wells}
          marco={marco}
          categoryMode={categoryMode}
          colorMode={colorMode}
          labelMode={labelMode}
          colorMap={colorMap}
        />
      </div>
    )}
  </div>
);
