// Hand-written API client. Replaces the orval-generated `@repo/api-client`
// package. One fetcher + thin React Query wrappers + a few shared response
// types. Add endpoint-specific types as you wire things up.

import {
  useMutation,
  useQuery,
  useSuspenseQuery,
  type UseMutationOptions,
  type UseQueryOptions,
  type UseSuspenseQueryOptions,
} from '@tanstack/react-query'
import { useEffect, useState } from 'react'

const BASE = '/api/v1'

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

type Params = Record<string, string | number | boolean | undefined | null>

type FetchOptions = {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  params?: Params
  signal?: AbortSignal
}

export async function apiFetch<T>(path: string, opts: FetchOptions = {}): Promise<T> {
  const qs = opts.params
    ? '?' +
      new URLSearchParams(
        Object.entries(opts.params)
          .filter(([, v]) => v !== undefined && v !== null && v !== '')
          .map(([k, v]) => [k, String(v)]),
      ).toString()
    : ''
  const res = await fetch(`${BASE}${path}${qs}`, {
    method: opts.method ?? 'GET',
    headers: opts.body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    signal: opts.signal,
  })
  if (!res.ok) {
    let detail: string = res.statusText
    try {
      const body = await res.json()
      detail = body?.detail ?? detail
    } catch {
      /* response wasn't JSON */
    }
    throw new ApiError(res.status, detail)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

// ---------- React Query wrappers ----------
//
// `useApi` for GETs, `useApiMutation` for POST/PUT/PATCH/DELETE. Pass the
// response type as the generic parameter.

export function useApi<T>(
  key: readonly unknown[],
  path: string,
  options: {
    params?: Params
    enabled?: boolean
    query?: Omit<UseQueryOptions<T, ApiError>, 'queryKey' | 'queryFn'>
  } = {},
) {
  return useQuery<T, ApiError>({
    queryKey: key,
    queryFn: ({ signal }) => apiFetch<T>(path, { params: options.params, signal }),
    enabled: options.enabled,
    ...options.query,
  })
}

export function useApiSuspense<T>(
  key: readonly unknown[],
  path: string,
  options: {
    params?: Params
    query?: Omit<UseSuspenseQueryOptions<T, ApiError>, 'queryKey' | 'queryFn'>
  } = {},
) {
  return useSuspenseQuery<T, ApiError>({
    queryKey: key,
    queryFn: ({ signal }) => apiFetch<T>(path, { params: options.params, signal }),
    ...options.query,
  })
}

export function useApiMutation<TBody, TResponse>(
  path: string | ((vars: TBody) => string),
  options: {
    method?: 'POST' | 'PUT' | 'PATCH' | 'DELETE'
    mutation?: Omit<UseMutationOptions<TResponse, ApiError, TBody>, 'mutationFn'>
  } = {},
) {
  return useMutation<TResponse, ApiError, TBody>({
    mutationFn: (vars) =>
      apiFetch<TResponse>(typeof path === 'function' ? path(vars) : path, {
        method: options.method ?? 'POST',
        body: vars,
      }),
    ...options.mutation,
  })
}

// ---------- SSE run stream ----------

export type RunEvent =
  | { type: 'progress'; index: number; total: number; result: unknown }
  | { type: 'done'; run_id: string; output: unknown }
  | { type: 'error'; run_id: string; error: string }

export function useRunStream(runId: string | null) {
  const [events, setEvents] = useState<RunEvent[]>([])
  const [terminal, setTerminal] = useState<RunEvent | null>(null)

  useEffect(() => {
    if (!runId) return
    setEvents([])
    setTerminal(null)
    const es = new EventSource(`${BASE}/runs/${runId}/stream`)
    es.onmessage = (e) => {
      const event = JSON.parse(e.data) as RunEvent
      setEvents((prev) => [...prev, event])
      if (event.type === 'done' || event.type === 'error') {
        setTerminal(event)
        es.close()
      }
    }
    es.onerror = () => es.close()
    return () => es.close()
  }, [runId])

  return {
    events,
    terminal,
    done: terminal?.type === 'done',
    error: terminal?.type === 'error' ? terminal.error : null,
  }
}

// ---------- Shared response types ----------
//
// Mirror the FastAPI Pydantic shapes. Extend as you add endpoints.

export type RawRecord = {
  id: number
  source: string
  data: Record<string, unknown>
  meta: Record<string, unknown>
  created_at: string
}

export type Source = { source: string; count: number }

export type RunStatus = 'pending' | 'running' | 'done' | 'error'

export type Run = {
  id: string
  kind: string
  input: Record<string, unknown>
  output: Record<string, unknown> | null
  meta: Record<string, unknown>
  status: RunStatus
  error: string | null
  created_at: string
  updated_at: string
}

export type StartRunResponse = { run_id: string }
