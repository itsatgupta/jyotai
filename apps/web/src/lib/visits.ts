// NEXT-VISITS: the visits so far, for the footer. main.tsx asks once for each time the page is
// opened, so moving about in the app, or drawing the footer again, counts nothing more. The request
// says nothing about the reader. No number (not set up, or no answer): the footer shows no line.
import { api } from "./api";

let visits: Promise<number | null> = Promise.resolve(null);

export function countVisit(): void {
  visits = api.visit().then(({ count }) => (Number.isSafeInteger(count) && (count as number) > 0 ? count : null)).catch(() => null);
}

export function visitCount(): Promise<number | null> { return visits; }
