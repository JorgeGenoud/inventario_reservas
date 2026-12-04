import { PreferencesPort } from '../../application/ports/PreferencesPort';
import {
  MARCO_DEFAULT,
  MARCO_OPTIONS,
  MarcoType,
} from '../../domain/selectorAndFilters';

const MARCO_STORAGE_KEY = 'new_mapeo.selector.marco';

export class LocalStoragePreferencesAdapter implements PreferencesPort {
  loadMarco(): MarcoType {
    try {
      // Persistencia por sesión (paridad con st.session_state de Streamlit:
      // una pestaña/sesión nueva sin ?marco= vuelve a PRMS).
      const raw = window.sessionStorage.getItem(MARCO_STORAGE_KEY);
      if (raw && (MARCO_OPTIONS as readonly string[]).includes(raw)) {
        return raw as MarcoType;
      }
    } catch {
      // Ignore storage errors in restricted environments
    }
    return MARCO_DEFAULT;
  }

  saveMarco(marco: MarcoType): void {
    try {
      window.sessionStorage.setItem(MARCO_STORAGE_KEY, marco);
    } catch {
      // Ignore storage errors in restricted environments
    }
  }
}

export const localStoragePreferencesAdapter = new LocalStoragePreferencesAdapter();
