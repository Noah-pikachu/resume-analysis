import { useAuthStore } from "~/stores/auth";

export function useApi() {
  const { public: pub } = useRuntimeConfig();
  const auth = useAuthStore();

  function withAuth(init: RequestInit = {}): RequestInit {
    const h: Record<string, string> = {
      ...(init.headers as Record<string, string>),
    };
    if (auth.token) {
      h["Authorization"] = `Bearer ${auth.token}`;
    }
    return { ...init, headers: h };
  }

  const clientOpts = { credentials: "omit" as const };

  async function get<T>(path: string): Promise<T> {
    return $fetch<T>(`${pub.apiBase}${path}`, { ...clientOpts, ...withAuth() });
  }

  async function post<T>(path: string, body?: object): Promise<T> {
    return $fetch<T>(`${pub.apiBase}${path}`, { ...clientOpts, ...withAuth({ method: "POST", body }) });
  }

  async function put<T>(path: string, body: object): Promise<T> {
    return $fetch<T>(`${pub.apiBase}${path}`, { ...clientOpts, ...withAuth({ method: "PUT", body }) });
  }

  async function del(path: string): Promise<void> {
    await $fetch(`${pub.apiBase}${path}`, { ...clientOpts, ...withAuth({ method: "DELETE" }) });
  }

  async function upload(
    path: string,
    form: FormData,
  ): Promise<unknown> {
    return $fetch(`${pub.apiBase}${path}`, {
      method: "POST",
      body: form,
      credentials: "omit",
      headers: auth.token ? { Authorization: `Bearer ${auth.token}` } : {},
    });
  }

  async function uploadBulk(form: FormData) {
    return $fetch<{
      batch_id: number;
      total: number;
      processed: number;
      failed: number;
      status: string;
    }>(`${pub.apiBase}/api/resumes/upload-bulk`, {
      method: "POST",
      body: form,
      credentials: "omit",
      headers: auth.token ? { Authorization: `Bearer ${auth.token}` } : {},
    });
  }

  return { get, post, put, del, upload, uploadBulk, apiBase: pub.apiBase, auth, withAuth };
}
