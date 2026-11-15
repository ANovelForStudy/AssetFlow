export function useApi() {
  const session = useSession();
  async function request<T>(
    path: string,
    options: {
      method?: "GET" | "POST" | "PUT" | "DELETE";
      body?: unknown;
      headers?: Record<string, string>;
      responseType?: "blob";
    } = {},
  ): Promise<T> {
    if (!session.access.value && !(await session.restore()))
      throw new Error("Please sign in");
    const send = () =>
      $fetch<T>(path, {
        ...options,
        body: options.body as BodyInit,
        headers: {
          ...options.headers,
          Authorization: `Bearer ${session.access.value}`,
        },
      });
    try {
      return (await send()) as T;
    } catch (error) {
      if (
        (error as { status?: number }).status === 401 &&
        (await session.restore())
      )
        return (await send()) as T;
      throw error;
    }
  }
  return request;
}
