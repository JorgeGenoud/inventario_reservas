import { MarcoType } from '../../domain/selectorAndFilters';

/**
 * Port for persisting and restoring user selector preferences
 * (equivalent to Streamlit `_persist_marco` / URL/local preference).
 */
export interface PreferencesPort {
  loadMarco(): MarcoType;
  saveMarco(marco: MarcoType): void;
}
