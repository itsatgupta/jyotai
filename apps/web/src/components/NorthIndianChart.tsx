import type { Chart, House, Planet } from "../lib/contracts";
import { titleCase } from "../lib/format";
import { currentLanguage, planetName, signName, t, tf } from "../lib/i18n";
import { northIndianHouseSlots, zodiacSignNumber } from "./northIndianHouseSlots";
import "./kundli.css";

const abbreviation: Record<string, string> = {
  sun: "Su", moon: "Mo", mars: "Ma", mercury: "Me", jupiter: "Ju",
  venus: "Ve", saturn: "Sa", rahu: "Ra", ketu: "Ke",
};
// NEXT-HINDI-01: the usual Hindi kundli abbreviations (गु for Jupiter, श for Saturn).
const hindiAbbreviation: Record<string, string> = {
  sun: "सू", moon: "चं", mars: "मं", mercury: "बु", jupiter: "गु",
  venus: "शु", saturn: "श", rahu: "रा", ketu: "के",
};

function placementLabel(planet: Planet) {
  return `${planetName(planet.body)}${planet.retrograde ? `, ${t("retrograde")}` : ""}`;
}

function HouseContents({ house, planets, isAscendant, selectedBody }: { house: House; planets: Planet[]; isAscendant: boolean; selectedBody?: string | null }) {
  const slot = northIndianHouseSlots[house.number];
  return <g className={`kundli-house ${planets.some((planet) => planet.body === selectedBody) ? "kundli-house-selected" : ""}`} data-testid="kundli-house" data-house-number={house.number}>
    <g data-testid={`kundli-house-label-${house.number}`} transform={`translate(${slot.signAnchor.x} ${slot.signAnchor.y})`}>
      <text className="kundli-house-number" textAnchor="middle" y="0">{zodiacSignNumber(house.sign)}</text>
      <text className="kundli-sign" textAnchor="middle" y="15">{currentLanguage() === "hi" ? signName(house.sign) : titleCase(house.sign).slice(0, 3)}</text>
      {isAscendant && <text className="kundli-ascendant" textAnchor="middle" y="29">{t("ASC")}</text>}
    </g>
    <g data-testid={`kundli-planets-house-${house.number}`} transform={`translate(${slot.planetAnchor.x} ${slot.planetAnchor.y})`} aria-label={`${isAscendant ? `${t("Ascendant")}, ` : ""}${tf("House {number}", { number: house.number })}, ${signName(house.sign)}${planets.length ? `: ${planets.map(placementLabel).join(", ")}` : `, ${t("empty")}`}`}>
      {planets.map((planet, index) => <text key={planet.body} className={`kundli-planet kundli-planet-${planet.body} ${planet.body === selectedBody ? "kundli-planet-selected" : ""}`} data-testid={`kundli-planet-${planet.body}`} textAnchor="middle" y={index * 13}>
        <title>{placementLabel(planet)}</title>{(currentLanguage() === "hi" ? hindiAbbreviation[planet.body] : abbreviation[planet.body]) ?? titleCase(planet.body).slice(0, 2)}{planet.retrograde ? " ℞" : ""}
      </text>)}
    </g>
  </g>;
}

export function NorthIndianChart({ chart, title = t("Lagna / Rashi Chart (D1)"), description = t("The primary natal chart shows supplied houses, signs, and planets."), selectedBody }: { chart: Chart; title?: string; description?: string; selectedBody?: string | null }) {
  const planetsByHouse = new Map<number, Planet[]>();
  chart.planets.forEach((planet) => {
    const planets = planetsByHouse.get(planet.house_number) ?? [];
    planets.push(planet);
    planetsByHouse.set(planet.house_number, planets);
  });
  const houses = [...chart.houses].sort((left, right) => left.number - right.number);
  return <article className="kundli-card" aria-label={title}>
    <header><div><span className="eyebrow">{t("Calculated chart")} · {t(chart.methodology.chart_type)}</span><h3>{title}</h3><p>{description}</p></div></header>
    <svg className="north-indian-chart" viewBox="0 0 400 400" role="img" aria-label={tf("North Indian style Lagna Kundli, {title}. All labels use supplied backend house and sign placements.", { title })} preserveAspectRatio="xMidYMid meet">
      <rect x="4" y="4" width="392" height="392" rx="3" className="kundli-outline" />
      <path className="kundli-lines" d="M4 4 200 200 396 4M396 4 200 200 396 396M396 396 200 200 4 396M4 396 200 200 4 4M4 200 200 4M200 4 396 200M396 200 200 396M200 396 4 200" />
      {houses.map((house) => <HouseContents key={house.number} house={house} planets={planetsByHouse.get(house.number) ?? []} isAscendant={house.number === 1} selectedBody={selectedBody} />)}
    </svg>
    <div className="chart-key" aria-label={t("Planet color key")}><span><i className="chart-key-fire" />{["sun", "mars", "ketu"].map(planetName).join(" · ")}</span><span><i className="chart-key-lunar" />{["moon", "venus"].map(planetName).join(" · ")}</span><span><i className="chart-key-earth" />{["mercury", "jupiter"].map(planetName).join(" · ")}</span><span><i className="chart-key-sky" />{["saturn", "rahu"].map(planetName).join(" · ")}</span></div>
    <details className="chart-house-list"><summary>{t("Read all 12 house placements")}</summary><ol>{houses.map((house) => <li key={house.number}>{tf("House {number}", { number: house.number })}, {signName(house.sign)}{house.number === 1 ? `, ${t("Ascendant")}` : ""}: {(planetsByHouse.get(house.number) ?? []).map(placementLabel).join(", ") || t("no planets")}.</li>)}</ol></details>
    <p className="chart-legend">{t("Houses follow the fixed North Indian layout. Numerals identify zodiac signs; sign names and planets come from calculated chart data. ℞ marks retrograde motion.")}</p>
  </article>;
}
