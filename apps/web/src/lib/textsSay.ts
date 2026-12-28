import type { TextsSay } from "./contracts";

/** The ids of the readings "What the texts say for your chart" lists: the blocks below it leave
 * them out (NEXT-V150). */
export function listedReadings(section?: TextsSay | null): ReadonlySet<string> {
  return new Set((section?.groups ?? []).flatMap((group) => group.items.map((item) => item.reading_id)));
}
