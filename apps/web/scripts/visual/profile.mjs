// NEXT-V150: the synthetic profile (UTC, 0°, 0°) the newer visual scripts share.
import { L } from "./lang.mjs";

export async function makeProfile(page, date = "1960-04-01", time = "12:00", asOf = "2026-01-01") {
  const agree = page.getByRole("button", { name: L("I agree, continue") });
  if (await agree.count()) await agree.click();
  const form = page.locator("#birth-profile");
  await form.getByLabel(L("Date of Birth")).fill(date);
  await form.getByLabel(L("Time of Birth")).fill(time);
  await form.getByPlaceholder(L("Search city, town, or address")).fill("Test Location");
  await form.locator(".advanced-details summary").click();
  await form.getByLabel(L("Selected timezone")).fill("UTC");
  await form.getByLabel(L("Latitude")).fill("0");
  await form.getByLabel(L("Longitude")).fill("0");
  await form.getByLabel(L("As-of date")).fill(asOf);
  await form.getByLabel(L("As-of time"), { exact: true }).fill("00:00");
  await form.getByLabel(L("As-of timezone")).fill("UTC");
  await form.getByRole("button", { name: L("Create My Horoscope") }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
}
