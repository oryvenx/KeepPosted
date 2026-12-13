const API_URL = process.env.EXPO_PUBLIC_API_URL;
const API_KEY = process.env.EXPO_PUBLIC_API_KEY ?? '';
const TIMEOUT_MS = 10_000;

export type Topic = {
  id: number;
  title: string;
  what_it_is: string;
  why_people_talk: string;
  url: string;
  sources: string[];
  latest_post_at: string;
};

async function requestFeed(): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    return await fetch(`${API_URL}/feed`, {
      headers: { 'X-API-Key': API_KEY },
      signal: controller.signal,
    });
  } catch {
    throw new Error("Can't reach the server");
  } finally {
    clearTimeout(timer);
  }
}

/** Loads the topics, newest first. Throws an Error whose message can be shown to the user. */
export async function fetchFeed(): Promise<Topic[]> {
  const response = await requestFeed();
  if (response.status === 401) {
    throw new Error('Wrong API key');
  }
  if (!response.ok) {
    throw new Error(`The server answered with an error (${response.status})`);
  }
  return response.json();
}
