import {
  HttpMethod,
  createBackendConnectivityStack,
} from '@mapeo/shared';
import { downloadBlob } from '../utils/download';

export const API_BASE = '/api/v1';

const stack = createBackendConnectivityStack({ apiBase: API_BASE });

export const httpClient = stack.httpClient;
export const connectivityMonitor = stack.connectivityMonitor;
export const invalidateMastersHttpCache = stack.invalidateHttpCache;

export interface FetchJsonOptions {
  readonly method?: HttpMethod;
  readonly body?: unknown;
  readonly headers?: Record<string, string>;
  readonly signal?: AbortSignal;
  readonly idempotent?: boolean;
}

export async function fetchJson<T>(
  path: string,
  options: FetchJsonOptions = {}
): Promise<T> {
  const method = options.method ?? 'GET';
  const idempotent = options.idempotent ?? method === 'GET';
  const response = await httpClient.request<T>({
    path,
    method,
    body: options.body,
    headers: options.headers,
    signal: options.signal,
    idempotent,
    responseType: 'json',
  });
  return response.data;
}

export async function fetchBlob(
  path: string,
  options: FetchJsonOptions = {}
): Promise<{ blob: Blob; headers: Headers }> {
  const method = options.method ?? 'POST';
  const idempotent = options.idempotent ?? method === 'GET';
  const response = await httpClient.request<Blob>({
    path,
    method,
    body: options.body,
    headers: options.headers,
    signal: options.signal,
    idempotent,
    responseType: 'blob',
  });
  return { blob: response.data, headers: response.headers };
}

export async function triggerBlobDownload(
  path: string,
  body: unknown,
  fallbackFilename: string,
  signal?: AbortSignal
): Promise<string> {
  const { blob, headers } = await fetchBlob(path, {
    method: 'POST',
    body,
    signal,
    idempotent: true,
  });
  const cd = headers.get('Content-Disposition') || '';
  const match = cd.match(/filename="?([^";]+)"?/i);
  const filename = match ? match[1] : fallbackFilename;
  downloadBlob(blob, filename);
  return filename;
}
