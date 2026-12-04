import React from 'react';
import {
  Alert,
  Box,
  Divider,
  FormControlLabel,
  MenuItem,
  Radio,
  RadioGroup,
  Select,
  Typography,
} from '@mui/material';
import { Expander, Toggle } from '../ui/StreamlitWidgets';
import {
  VersionsResponseDto,
  parseSelectedVersionOption,
} from '../../api/mastersApi';

export interface VersionSelectorPanelProps {
  advancedVersions: boolean;
  onToggleAdvancedVersions: (v: boolean) => void;
  versionsData?: VersionsResponseDto | null;
  selectedVersions?: Record<string, string>;
  onChangeSelectedVersions?: (next: Record<string, string>) => void;
  draftMode?: boolean;
  onToggleDraftMode?: (v: boolean) => void;
  onNotifyAction?: (msg: string) => void;
}

export const VersionSelectorPanel: React.FC<VersionSelectorPanelProps> = ({
  advancedVersions,
  onToggleAdvancedVersions,
  versionsData,
  selectedVersions = {},
  onChangeSelectedVersions,
  draftMode = false,
  onToggleDraftMode,
  onNotifyAction,
}) => (
        <Expander title="🗃️ Versiones de datos" defaultExpanded={false}>
          <p className="st-caption" style={{ marginBottom: '0.5rem' }}>
            Por defecto se usan las fuentes ACTUALES. Activá la selección avanzada solo para análisis históricos.
          </p>
          <Toggle
            label="Selección avanzada de fuentes"
            checked={advancedVersions}
            onChange={onToggleAdvancedVersions}
          />
          {!advancedVersions ? (
            <Alert severity="success" sx={{ mt: 0.75, py: 0.4, fontSize: '0.84rem' }}>
              Fuentes oficiales ACTUALES
            </Alert>
          ) : (
            <Box sx={{ mt: 0.85, fontSize: '0.84rem' }}>
              <Box
                sx={{
                  mb: 1,
                  p: 0.85,
                  borderRadius: 1.5,
                  border: draftMode ? '1.5px solid #D97706' : '1px solid #E2E8F0',
                  backgroundColor: draftMode ? '#FFFBEB' : '#F8FAFC',
                }}
              >
                <Toggle
                  label="DRAFT (usar datos en borrador)"
                  checked={draftMode}
                  onChange={(v) => onToggleDraftMode?.(v)}
                />
                {draftMode && (
                  <Alert severity="warning" sx={{ mt: 0.6, py: 0.3, fontSize: '0.77rem' }}>
                    Modo DRAFT activo: se deshabilita la selección ACTUAL e HISTÓRICO.
                  </Alert>
                )}
              </Box>
              {(['Inventario', 'Agrupa Pozos', 'RES-REC'] as const).map((srcKey, idx) => {
                const histTree = versionsData?.available_history?.[srcKey] ?? {};
                const years = Object.keys(histTree)
                  .filter((yr) => Array.isArray(histTree[yr]) && histTree[yr].length > 0)
                  .sort((a, b) => Number(b) - Number(a));
                const rawVal = selectedVersions[srcKey] || 'ACTUAL';
                const parsed = parseSelectedVersionOption(rawVal);
                const isHistMode =
                  rawVal === 'HISTORICO_EMPTY' || parsed.mode === 'HISTORICO';

                const selectedYear =
                  parsed.year && years.includes(parsed.year)
                    ? parsed.year
                    : years[0] ?? '';
                const versionsForYear = selectedYear
                  ? [...(histTree[selectedYear] ?? [])].sort((a, b) =>
                    b.localeCompare(a, undefined, { numeric: true })
                  )
                  : [];
                const selectedVersion =
                  parsed.version && versionsForYear.includes(parsed.version)
                    ? parsed.version
                    : versionsForYear[0] ?? '';

                const selectActual = () => {
                  onChangeSelectedVersions?.({
                    ...selectedVersions,
                    [srcKey]: 'ACTUAL',
                  });
                };

                const selectHistorico = () => {
                  if (years.length === 0) {
                    onChangeSelectedVersions?.({
                      ...selectedVersions,
                      [srcKey]: 'HISTORICO_EMPTY',
                    });
                    return;
                  }
                  const yr = years[0];
                  const vers = [...(histTree[yr] ?? [])].sort((a, b) =>
                    b.localeCompare(a, undefined, { numeric: true })
                  );
                  const ver = vers[0] ?? 'Q4';
                  onChangeSelectedVersions?.({
                    ...selectedVersions,
                    [srcKey]: `HISTORICO · ${yr} / ${ver}`,
                  });
                };

                return (
                  <React.Fragment key={srcKey}>
                    {idx > 0 && <Divider sx={{ my: 1.15 }} />}
                    <Box sx={{ mb: 0.35 }}>
                      <Typography variant="body2" sx={{ fontWeight: 700, mb: 0.35, color: '#111827' }}>
                        {srcKey}
                      </Typography>

                      <RadioGroup
                        row
                        aria-label={`Origen ${srcKey}`}
                        name={`source_mode_${srcKey}`}
                        value={isHistMode ? 'HISTORICO' : 'ACTUAL'}
                        onChange={(e) => {
                          if (draftMode) return;
                          if (e.target.value === 'ACTUAL') selectActual();
                          else selectHistorico();
                        }}
                        sx={{ mb: 0.5, gap: 1, opacity: draftMode ? 0.5 : 1 }}
                      >
                        <FormControlLabel
                          value="ACTUAL"
                          disabled={draftMode}
                          control={<Radio size="small" />}
                          label={<Typography variant="body2">ACTUAL</Typography>}
                        />
                        <FormControlLabel
                          value="HISTORICO"
                          disabled={draftMode}
                          control={<Radio size="small" />}
                          label={<Typography variant="body2">HISTORICO</Typography>}
                        />
                      </RadioGroup>

                      {isHistMode && years.length === 0 && (
                        <Alert severity="info" sx={{ mt: 0.5, py: 0.35, fontSize: '0.78rem' }}>
                          {srcKey}: no hay versiones históricas válidas (&lt; año actual). Se continuará usando ACTUAL.
                        </Alert>
                      )}

                      {isHistMode && years.length > 0 && (
                        <>
                          <div className="st-field">
                            <label className="st-label">Año</label>
                            <Select
                              fullWidth
                              disabled={draftMode}
                              inputProps={{ 'aria-label': `${srcKey} Año` }}
                              value={selectedYear}
                              onChange={(e) => {
                                const nextYr = String(e.target.value);
                                const nextVers = [...(histTree[nextYr] ?? [])].sort((a, b) =>
                                  b.localeCompare(a, undefined, { numeric: true })
                                );
                                const nextVer = nextVers[0] ?? 'Q4';
                                onChangeSelectedVersions?.({
                                  ...selectedVersions,
                                  [srcKey]: `HISTORICO · ${nextYr} / ${nextVer}`,
                                });
                              }}
                            >
                              {years.map((yr) => (
                                <MenuItem key={yr} value={yr}>
                                  {yr}
                                </MenuItem>
                              ))}
                            </Select>
                          </div>

                          <div className="st-field" style={{ marginBottom: 0 }}>
                            <label className="st-label">Versión</label>
                            <Select
                              fullWidth
                              disabled={draftMode}
                              inputProps={{ 'aria-label': `${srcKey} Versión` }}
                              value={selectedVersion}
                              onChange={(e) => {
                                onChangeSelectedVersions?.({
                                  ...selectedVersions,
                                  [srcKey]: `HISTORICO · ${selectedYear} / ${String(e.target.value)}`,
                                });
                              }}
                            >
                              {versionsForYear.map((v) => (
                                <MenuItem key={v} value={v}>
                                  {v}
                                </MenuItem>
                              ))}
                            </Select>
                          </div>
                        </>
                      )}
                    </Box>
                  </React.Fragment>
                );
              })}
            </Box>
          )}
        </Expander>
);
