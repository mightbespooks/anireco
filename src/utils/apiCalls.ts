import { API_URL } from '../constants/constants';

export async function apiGet<T>(endpoint: string): Promise<T> {
    const response = await fetch(`${API_URL}${endpoint}`);
    if (!response.ok) { throw new Error(`${response.status}`); }
    
    return (await response.json()) as T;
}

export async function apiPost<T>(endpoint: string, body?: unknown): Promise<T> {
    const response = await fetch(`${API_URL}${endpoint}`, {
        method: 'POST',
        headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
        body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) { throw new Error(`${response.status}`); }

    return (await response.json()) as T;
}