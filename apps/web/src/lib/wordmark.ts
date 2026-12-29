// NEXT-V181: the wordmark "ASTROATUL", drawn as thin lines in the letterforms and spacing of the
// owner's logo (public/brand/astroatul-logo.png), without its star, ".COM" or green ground. One
// geometry for the app (components/Wordmark.tsx) and for the files scripts/brand/wordmark.mjs makes.

/** The box: 168 units of letter height in 234, so 28 px of box is 20 px of letters. */
export const WORDMARK_BOX = { x: 0, y: -33, width: 1912, height: 234 };
export const WORDMARK_STROKE = 18;
export const WORDMARK_RATIO = WORDMARK_BOX.width / WORDMARK_BOX.height;

// Each letter stands in a 168-unit square; the next one begins 218 units on.
const PITCH = 218;
const LETTERS: Record<string, (x: number) => string> = {
  A: (x) => `M${x + 9} 168V84A75 75 0 0 1 ${x + 159} 84V168M${x + 41} 107H${x + 128}`,
  S: (x) => `M${x + 168} 9H${x + 46.5}A37.5 37.5 0 0 0 ${x + 46.5} 84H${x + 121.5}A37.5 37.5 0 0 1 ${x + 121.5} 159H${x}`,
  T: (x) => `M${x} 9H${x + 168}M${x + 84} 9V168`,
  R: (x) => `M${x} 9H${x + 121.5}A37.5 37.5 0 0 1 ${x + 121.5} 84H${x + 9}V168M${x + 121.5} 84A37.5 37.5 0 0 1 ${x + 159} 121.5V168`,
  O: (x) => `M${x + 9} 84A75 75 0 0 1 ${x + 159} 84A75 75 0 0 1 ${x + 9} 84Z`,
  U: (x) => `M${x + 9} 0V84A75 75 0 0 0 ${x + 159} 84V0`,
  L: (x) => `M${x + 9} 0V159H${x + 168}`,
};
export const WORDMARK_PATH = [..."ASTROATUL"].map((letter, index) => LETTERS[letter](index * PITCH)).join("");
