// NEXT-LAUNCH-02: a Storage-shaped map; the shared tests start with consent given (the
// consent gate has its own tests in App.privacy.test.tsx).
export function installStorage(seed: Record<string, string> = {}) {
  const values = new Map<string, string>(Object.entries(seed));
  const storage = { getItem: (key: string) => values.get(key) ?? null, setItem: (key: string, value: string) => { values.set(key, value); }, removeItem: (key: string) => { values.delete(key); }, clear: () => values.clear(), key: (index: number) => [...values.keys()][index] ?? null, get length() { return values.size; } };
  Object.defineProperty(window, "localStorage", { configurable: true, value: storage });
  return values;
}
