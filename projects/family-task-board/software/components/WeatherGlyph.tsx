import type { WeatherIcon } from "@/lib/types";

const CLOUD = "M7 18h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.1 11.1 3.5 3.5 0 0 0 7 18Z";
const HIGH_CLOUD = "M7 14h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.1 7.1 3.5 3.5 0 0 0 7 14Z";
const PATHS: Record<WeatherIcon, string[]> = {
  clear: [
    "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z",
    "M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8",
  ],
  partly: ["M9 3v1.5M3.6 5.6l1.1 1.1M2 11h1.5M14.4 5.6l-1.1 1.1M5.6 9.6a3.5 3.5 0 0 1 6-2.6", "M9 19h8a3.5 3.5 0 0 0 .5-6.96A5 5 0 0 0 8 13a3 3 0 0 0 1 6Z"],
  cloudy: [CLOUD],
  rain: [HIGH_CLOUD, "M8 17l-1 3M12.5 17l-1 3M17 17l-1 3"],
  thunder: [HIGH_CLOUD, "M12.5 14.5 10 18.5h4l-2.5 4"],
  snow: [HIGH_CLOUD, "M8 18h.01M12 18h.01M16 18h.01M10 21h.01M14 21h.01"],
  fog: [HIGH_CLOUD, "M5 17.5h14M7.5 21h9"],
};

export function WeatherGlyph({ icon, size = 24 }: { icon: WeatherIcon; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {PATHS[icon].map((d) => <path key={d} d={d} />)}
    </svg>
  );
}
