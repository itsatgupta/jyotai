import { useEffect, useState } from "react";
import { tf } from "../lib/i18n";
import { visitCount } from "../lib/visits";

/** "Visits: 12,34,567", very small, at the bottom of the footer; nothing while there is no number. */
export function VisitCount() {
  const [count, setCount] = useState<number | null>(null);
  useEffect(() => {
    let shown = true;
    void visitCount().then((value) => { if (shown) setCount(value); });
    return () => { shown = false; };
  }, []);
  return count === null ? null : <p className="visit-count">{tf("Visits: {count}", { count: count.toLocaleString("en-IN") })}</p>;
}
