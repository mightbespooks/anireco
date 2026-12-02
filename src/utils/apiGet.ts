import { API_URL } from '../constants/constants';

export async function apiGet<T>(endpoint: string): Promise<T> {
    const response = await fetch(`${API_URL}${endpoint}`);
    if (!response.ok) { throw new Error(`${response.status}`); }
    
    return (await response.json()) as T;
}