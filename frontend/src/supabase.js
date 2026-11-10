import { createClient } from "@supabase/supabase-js";

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;

export const supabase = url && key?.startsWith("sb_publishable_") ? createClient(url, key) : null;

export async function authenticatedFetch(url, options, userId, signal) {
  const { data, error } = await supabase.auth.getSession();
  if (signal.aborted) throw new DOMException("Request cancelled", "AbortError");
  if (error || !data.session || data.session.user.id !== userId) {
    throw new Error("Your session has ended. Please sign in again.");
  }
  const response = await fetch(url, {
    ...options,
    signal,
    headers: { ...options?.headers, Authorization: `Bearer ${data.session.access_token}` },
  });
  if (signal.aborted) throw new DOMException("Request cancelled", "AbortError");
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    if (response.status === 401) await supabase.auth.signOut({ scope: "local" });
    throw new Error(typeof body.detail === "string" ? body.detail : "The request failed. Please try again.");
  }
  return response;
}
