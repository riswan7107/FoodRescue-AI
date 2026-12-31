const RAW_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) || '';
export const API_BASE = RAW_BASE.replace(/\/+$/, '');

/** Build full API endpoint URL (works both locally via Vite proxy and in production with separate backend). */
export function apiUrl(path: string): string {
  if (!path) return API_BASE;
  if (/^https?:\/\//i.test(path)) return path;
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  return `${API_BASE}${cleanPath}`;
}

/** Build full URL for backend-served static uploads (food images, confirmation photos). */
export function assetUrl(path?: string | null): string {
  if (!path) return '';
  if (/^https?:\/\//i.test(path) || path.startsWith('blob:') || path.startsWith('data:')) {
    return path;
  }
  return apiUrl(path);
}

export function getToken(): string | null {
  return localStorage.getItem('foodrescue_token');
}

export function setToken(token: string | null) {
  if (token) {
    localStorage.setItem('foodrescue_token', token);
  } else {
    localStorage.removeItem('foodrescue_token');
  }
}

export async function apiRequest<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };

  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const resp = await fetch(apiUrl(path), {
    ...options,
    headers,
  });

  const ct = resp.headers.get('content-type') || '';

  if (!resp.ok) {
    let message = `Request failed (${resp.status})`;
    if (ct.includes('application/json')) {
      try {
        const err = await resp.json();
        message = err.detail || err.message || message;
      } catch {
        // keep fallback
      }
    } else if (resp.status === 404 || resp.status === 405) {
      message =
        'Backend API could not be reached (404/405). If deployed on Vercel, make sure VITE_API_BASE_URL is set to your running Render backend URL (e.g. https://foodrescue-ai-api.onrender.com) and redeploy.';
    }
    throw new Error(message);
  }

  if (ct.includes('application/json')) {
    return resp.json();
  }
  if (ct.includes('text/html') && path.startsWith('/api/')) {
    throw new Error(
      'Received HTML instead of JSON from the API. Please set VITE_API_BASE_URL in your hosting environment to your deployed FastAPI backend URL and redeploy.'
    );
  }
  return resp.text() as unknown as T;
}
