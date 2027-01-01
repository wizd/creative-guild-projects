export type RadioBand = 'NOAA_WB' | 'FM' | 'AM';

export interface StationPreset {
  id: string;
  regionId: string;
  band: RadioBand;
  freqKhz: number;
  label: string;
  callsign: string;
  role: 'WEATHER_ALERT' | 'EMERGENCY_NEWS' | 'TRAFFIC' | 'COMMUNITY';
  baseRssiDbuv: number;
  baseSnrDb: number;
}

export interface RegionProfile {
  id: string;
  name: string;
  nameZh: string;
  country: string;
  fmStepKhz: 100 | 200;
  amStepKhz: 9 | 10;
  noaaSupported: boolean;
  hazardFocus: string;
  presets: StationPreset[];
}

export const NOAA_CHANNELS_KHZ = [
  162400, 162425, 162450, 162475, 162500, 162525, 162550,
] as const;

export const REGION_PROFILES: RegionProfile[] = [
  {
    id: 'us-seattle',
    name: 'Seattle / Puget Sound, WA',
    nameZh: '西雅图 / 华盛顿州',
    country: 'US',
    fmStepKhz: 200,
    amStepKhz: 10,
    noaaSupported: true,
    hazardFocus: 'Earthquake · Windstorm · Cascade Flood',
    presets: [
      { id: 'sea-wx7', regionId: 'us-seattle', band: 'NOAA_WB', freqKhz: 162550, label: 'NOAA WX7 Marine/Metro', callsign: 'KHB60', role: 'WEATHER_ALERT', baseRssiDbuv: 56, baseSnrDb: 24 },
      { id: 'sea-wx2', regionId: 'us-seattle', band: 'NOAA_WB', freqKhz: 162425, label: 'NOAA WX2 Olympia Backup', callsign: 'WXM62', role: 'WEATHER_ALERT', baseRssiDbuv: 39, baseSnrDb: 15 },
      { id: 'sea-fm1', regionId: 'us-seattle', band: 'FM', freqKhz: 94900, label: 'KUOW Public Emergency', callsign: 'KUOW-FM', role: 'EMERGENCY_NEWS', baseRssiDbuv: 54, baseSnrDb: 22 },
      { id: 'sea-fm2', regionId: 'us-seattle', band: 'FM', freqKhz: 88500, label: 'KNKX Regional News', callsign: 'KNKX', role: 'EMERGENCY_NEWS', baseRssiDbuv: 48, baseSnrDb: 19 },
      { id: 'sea-am1', regionId: 'us-seattle', band: 'AM', freqKhz: 710, label: 'KIRO Newsradio EAS', callsign: 'KIRO', role: 'EMERGENCY_NEWS', baseRssiDbuv: 51, baseSnrDb: 17 },
      { id: 'sea-am2', regionId: 'us-seattle', band: 'AM', freqKhz: 1000, label: 'KNWN All-News', callsign: 'KNWN', role: 'TRAFFIC', baseRssiDbuv: 45, baseSnrDb: 14 },
    ],
  },
  {
    id: 'us-sf',
    name: 'San Francisco Bay Area, CA',
    nameZh: '旧金山湾区 / 加州',
    country: 'US',
    fmStepKhz: 200,
    amStepKhz: 10,
    noaaSupported: true,
    hazardFocus: 'Earthquake · Wildfire · Tsunami',
    presets: [
      { id: 'sf-wx1', regionId: 'us-sf', band: 'NOAA_WB', freqKhz: 162400, label: 'NOAA WX1 Monterey/Bay', callsign: 'KEC49', role: 'WEATHER_ALERT', baseRssiDbuv: 54, baseSnrDb: 22 },
      { id: 'sf-wx3', regionId: 'us-sf', band: 'NOAA_WB', freqKhz: 162450, label: 'NOAA WX3 South Bay', callsign: 'WWF64', role: 'WEATHER_ALERT', baseRssiDbuv: 44, baseSnrDb: 17 },
      { id: 'sf-fm1', regionId: 'us-sf', band: 'FM', freqKhz: 88500, label: 'KQED Public Radio EAS', callsign: 'KQED-FM', role: 'EMERGENCY_NEWS', baseRssiDbuv: 58, baseSnrDb: 25 },
      { id: 'sf-fm2', regionId: 'us-sf', band: 'FM', freqKhz: 106900, label: 'KCBS All-News FM', callsign: 'KFRC-FM', role: 'EMERGENCY_NEWS', baseRssiDbuv: 52, baseSnrDb: 21 },
      { id: 'sf-am1', regionId: 'us-sf', band: 'AM', freqKhz: 740, label: 'KCBS Primary EAS', callsign: 'KCBS', role: 'EMERGENCY_NEWS', baseRssiDbuv: 60, baseSnrDb: 23 },
    ],
  },
  {
    id: 'us-miami',
    name: 'Miami / South Florida, FL',
    nameZh: '迈阿密 / 佛罗里达',
    country: 'US',
    fmStepKhz: 200,
    amStepKhz: 10,
    noaaSupported: true,
    hazardFocus: 'Hurricane · Storm Surge · Tornado',
    presets: [
      { id: 'mia-wx7', regionId: 'us-miami', band: 'NOAA_WB', freqKhz: 162550, label: 'NOAA WX7 Hurricane Desk', callsign: 'KHB34', role: 'WEATHER_ALERT', baseRssiDbuv: 59, baseSnrDb: 26 },
      { id: 'mia-wx1', regionId: 'us-miami', band: 'NOAA_WB', freqKhz: 162400, label: 'NOAA WX1 Florida Keys', callsign: 'WNG663', role: 'WEATHER_ALERT', baseRssiDbuv: 41, baseSnrDb: 15 },
      { id: 'mia-fm1', regionId: 'us-miami', band: 'FM', freqKhz: 91300, label: 'WLRN Emergency Info', callsign: 'WLRN', role: 'EMERGENCY_NEWS', baseRssiDbuv: 55, baseSnrDb: 23 },
      { id: 'mia-am1', regionId: 'us-miami', band: 'AM', freqKhz: 610, label: 'WIOD Hurricane Watch', callsign: 'WIOD', role: 'EMERGENCY_NEWS', baseRssiDbuv: 53, baseSnrDb: 18 },
    ],
  },
  {
    id: 'us-nyc',
    name: 'New York Metro, NY',
    nameZh: '纽约都会区',
    country: 'US',
    fmStepKhz: 200,
    amStepKhz: 10,
    noaaSupported: true,
    hazardFocus: 'Blizzard · Coastal Flood · Grid Outage',
    presets: [
      { id: 'nyc-wx7', regionId: 'us-nyc', band: 'NOAA_WB', freqKhz: 162550, label: 'NOAA WX7 NYC Metro', callsign: 'KWO35', role: 'WEATHER_ALERT', baseRssiDbuv: 58, baseSnrDb: 25 },
      { id: 'nyc-wx4', regionId: 'us-nyc', band: 'NOAA_WB', freqKhz: 162475, label: 'NOAA WX4 Long Island', callsign: 'WXM80', role: 'WEATHER_ALERT', baseRssiDbuv: 43, baseSnrDb: 16 },
      { id: 'nyc-fm1', regionId: 'us-nyc', band: 'FM', freqKhz: 93900, label: 'WNYC Public EAS', callsign: 'WNYC-FM', role: 'EMERGENCY_NEWS', baseRssiDbuv: 57, baseSnrDb: 24 },
      { id: 'nyc-am1', regionId: 'us-nyc', band: 'AM', freqKhz: 1010, label: '1010 WINS All-News', callsign: 'WINS', role: 'EMERGENCY_NEWS', baseRssiDbuv: 55, baseSnrDb: 19 },
    ],
  },
  {
    id: 'cn-beijing',
    name: 'Beijing / North China',
    nameZh: '北京 / 华北应急广播',
    country: 'CN',
    fmStepKhz: 100,
    amStepKhz: 9,
    noaaSupported: false,
    hazardFocus: '暴雨防汛 · 地震应急 · 冬季寒潮',
    presets: [
      { id: 'bj-fm1', regionId: 'cn-beijing', band: 'FM', freqKhz: 106100, label: '中国之声 (国家应急主频)', callsign: 'CNR-1', role: 'EMERGENCY_NEWS', baseRssiDbuv: 60, baseSnrDb: 26 },
      { id: 'bj-fm2', regionId: 'cn-beijing', band: 'FM', freqKhz: 103900, label: '北京交通广播 (路况/防汛)', callsign: 'FM103.9', role: 'TRAFFIC', baseRssiDbuv: 56, baseSnrDb: 23 },
      { id: 'bj-fm3', regionId: 'cn-beijing', band: 'FM', freqKhz: 94500, label: '北京新闻广播', callsign: 'FM94.5', role: 'EMERGENCY_NEWS', baseRssiDbuv: 52, baseSnrDb: 21 },
      { id: 'bj-am1', regionId: 'cn-beijing', band: 'AM', freqKhz: 639, label: '中国之声中波主台', callsign: 'CNR-AM', role: 'EMERGENCY_NEWS', baseRssiDbuv: 58, baseSnrDb: 20 },
      { id: 'bj-am2', regionId: 'cn-beijing', band: 'AM', freqKhz: 828, label: '北京新闻中波台', callsign: 'BJ-AM', role: 'COMMUNITY', baseRssiDbuv: 49, baseSnrDb: 16 },
    ],
  },
  {
    id: 'jp-tokyo',
    name: 'Tokyo / Kanto, Japan',
    nameZh: '东京 / 关东防灾广播',
    country: 'JP',
    fmStepKhz: 100,
    amStepKhz: 9,
    noaaSupported: false,
    hazardFocus: 'Earthquake · Typhoon · Tsunami Warning',
    presets: [
      { id: 'tyo-fm1', regionId: 'jp-tokyo', band: 'FM', freqKhz: 82500, label: 'NHK-FM Tokyo Disaster', callsign: 'JOAK-FM', role: 'EMERGENCY_NEWS', baseRssiDbuv: 58, baseSnrDb: 25 },
      { id: 'tyo-fm2', regionId: 'jp-tokyo', band: 'FM', freqKhz: 90500, label: 'TBS Wide-FM Emergency', callsign: 'JOKR', role: 'EMERGENCY_NEWS', baseRssiDbuv: 53, baseSnrDb: 22 },
      { id: 'tyo-am1', regionId: 'jp-tokyo', band: 'AM', freqKhz: 594, label: 'NHK Radio 1 Primary', callsign: 'JOAK', role: 'EMERGENCY_NEWS', baseRssiDbuv: 61, baseSnrDb: 22 },
      { id: 'tyo-am2', regionId: 'jp-tokyo', band: 'AM', freqKhz: 693, label: 'NHK Radio 2 Weather', callsign: 'JOAB', role: 'WEATHER_ALERT', baseRssiDbuv: 55, baseSnrDb: 19 },
    ],
  },
];
