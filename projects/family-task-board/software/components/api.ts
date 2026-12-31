export async function api<T = void>(method: string, url: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(url, {
      method,
      ...(body !== undefined && {
        headers: { "content-type": "application/json" },
        body: JSON.stringify(body),
      }),
    });
  } catch {
    throw new Error("连不上服务器，请检查网络");
  }
  if (res.status === 401 && url !== "/api/session") location.reload();
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(data?.error?.message ?? `请求失败（${res.status}）`);
  return data as T;
}

export const messageOf = (err: unknown) =>
  err instanceof Error ? err.message : String(err);
