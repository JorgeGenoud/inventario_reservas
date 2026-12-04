import { useCallback, useEffect, useState } from 'react';
import { PreferencesPort } from '../application/ports/PreferencesPort';
import {
  CategoryMode,
  ColorMode,
  EMPTY_FILTERS,
  FilterState,
  LabelMode,
  MARCO_OPTIONS,
  MarcoType,
} from '../domain/selectorAndFilters';
import { localStoragePreferencesAdapter } from '../infrastructure/storage/LocalStoragePreferencesAdapter';

function getInitialMarco(preferencesPort: PreferencesPort): MarcoType {
  try {
    if (typeof window !== 'undefined' && window.location) {
      const params = new URLSearchParams(window.location.search);
      const urlMarco = params.get('marco')?.trim().toUpperCase();
      if (urlMarco && (MARCO_OPTIONS as readonly string[]).includes(urlMarco)) {
        return urlMarco as MarcoType;
      }
    }
  } catch {
    // Ignore URL errors in restricted environments
  }
  return preferencesPort.loadMarco();
}

export interface UseSelectorAndFiltersResult {
  marco: MarcoType;
  categoryMode: CategoryMode;
  colorMode: ColorMode;
  labelMode: LabelMode;
  draftFilters: FilterState;
  appliedFilters: FilterState;
  soloConCambio: boolean;
  resaltarCambios: boolean;
  setMarco: (next: MarcoType) => void;
  setCategoryMode: (next: CategoryMode) => void;
  setColorMode: (next: ColorMode) => void;
  setLabelMode: (next: LabelMode) => void;
  setDraftFilters: (next: FilterState) => void;
  applyFilters: () => void;
  clearFilters: () => void;
  setSoloConCambio: (next: boolean) => void;
  setResaltarCambios: (next: boolean) => void;
}

export function useSelectorAndFilters(
  preferencesPort: PreferencesPort = localStoragePreferencesAdapter
): UseSelectorAndFiltersResult {
  const [marco, setMarcoState] = useState<MarcoType>(() => getInitialMarco(preferencesPort));
  const [categoryMode, setCategoryMode] = useState<CategoryMode>('NUEVA');
  const [colorMode, setColorMode] = useState<ColorMode>('CAT_RES');
  const [labelMode, setLabelMode] = useState<LabelMode>('NINGUNA');

  const [draftFilters, setDraftFilters] = useState<FilterState>(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState<FilterState>(EMPTY_FILTERS);
  const [soloConCambio, setSoloConCambio] = useState<boolean>(false);
  const [resaltarCambios, setResaltarCambios] = useState<boolean>(false);

  const setMarco = useCallback(
    (next: MarcoType) => {
      setMarcoState(next);
      preferencesPort.saveMarco(next);
      try {
        if (typeof window !== 'undefined' && window.location) {
          const url = new URL(window.location.href);
          if (url.searchParams.get('marco') !== next) {
            url.searchParams.set('marco', next);
            window.history.replaceState({}, '', url.toString());
          }
        }
      } catch {
        // Ignore URL history errors in restricted environments
      }
    },
    [preferencesPort]
  );

  // Sincronizar URL inicial al cargar si no venía en la query string
  useEffect(() => {
    try {
      if (typeof window !== 'undefined' && window.location) {
        const url = new URL(window.location.href);
        if (url.searchParams.get('marco') !== marco) {
          url.searchParams.set('marco', marco);
          window.history.replaceState({}, '', url.toString());
        }
      }
    } catch {
      // Ignore
    }
  }, [marco]);

  const applyFilters = useCallback(() => {
    setAppliedFilters(draftFilters);
  }, [draftFilters]);

  const clearFilters = useCallback(() => {
    setDraftFilters(EMPTY_FILTERS);
    setAppliedFilters(EMPTY_FILTERS);
    setSoloConCambio(false);
    setResaltarCambios(false);
  }, []);

  return {
    marco,
    categoryMode,
    colorMode,
    labelMode,
    draftFilters,
    appliedFilters,
    soloConCambio,
    resaltarCambios,
    setMarco,
    setCategoryMode,
    setColorMode,
    setLabelMode,
    setDraftFilters,
    applyFilters,
    clearFilters,
    setSoloConCambio,
    setResaltarCambios,
  };
}
