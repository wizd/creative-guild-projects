export interface MorseStep {
  symbol: "DIT" | "DAH" | "SYM_GAP" | "CHAR_GAP" | "WORD_GAP";
  units: number;
  isMark: boolean;
}

const MORSE_TABLE: Record<string, string> = {
  A: ".-", B: "-...", C: "-.-.", D: "-..", E: ".", F: "..-.", G: "--.",
  H: "....", I: "..", J: ".---", K: "-.-", L: ".-..", M: "--", N: "-.",
  O: "---", P: ".--.", Q: "--.-", R: ".-.", S: "...", T: "-", U: "..-",
  V: "...-", W: ".--", X: "-..-", Y: "-.--", Z: "--..",
  "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
  "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
  ".": ".-.-.-", ",": "--..--", "?": "..--..", "/": "-..-.", "-": "-....-",
  ":": "---...", "@": ".--.-.", "!": "-.-.--", "+": ".-.-.", "=": "-...-",
};

export function encodeMorseString(text: string): string {
  const words = text.trim().toUpperCase().split(/\s+/).filter(Boolean);
  const encodedWords: string[] = [];
  for (const word of words) {
    const letters: string[] = [];
    for (const ch of word) {
      const code = MORSE_TABLE[ch];
      if (code) letters.push(code);
    }
    if (letters.length > 0) encodedWords.push(letters.join(" "));
  }
  return encodedWords.join(" / ");
}

export function encodeMorseSteps(text: string): MorseStep[] {
  const steps: MorseStep[] = [];
  const words = text.trim().toUpperCase().split(/\s+/).filter(Boolean);
  words.forEach((word, wi) => {
    if (wi > 0 && steps.length > 0) {
      steps.push({ symbol: "WORD_GAP", units: 7, isMark: false });
    }
    let charEmitted = false;
    for (const ch of word) {
      const code = MORSE_TABLE[ch];
      if (!code) continue;
      if (charEmitted) {
        steps.push({ symbol: "CHAR_GAP", units: 3, isMark: false });
      }
      for (let i = 0; i < code.length; i++) {
        if (i > 0) steps.push({ symbol: "SYM_GAP", units: 1, isMark: false });
        steps.push(
          code[i] === "."
            ? { symbol: "DIT", units: 1, isMark: true }
            : { symbol: "DAH", units: 3, isMark: true },
        );
      }
      charEmitted = true;
    }
  });
  return steps;
}

export function morseUnitMs(wpm: number): number {
  const clamped = Math.max(5, Math.min(25, Math.round(wpm)));
  return Math.round(1200 / clamped);
}

export function angleToPulseUs(angleDeg: number, minUs = 550, maxUs = 2450): number {
  const a = Math.max(0, Math.min(180, angleDeg));
  return Math.round(minUs + (a / 180) * (maxUs - minUs));
}

export function isInDndWindow(
  enabled: boolean,
  startHour: number,
  startMin: number,
  endHour: number,
  endMin: number,
  hour: number,
  minute: number,
): boolean {
  if (!enabled) return false;
  const now = (hour % 24) * 60 + (minute % 60);
  const start = (startHour % 24) * 60 + (startMin % 60);
  const end = (endHour % 24) * 60 + (endMin % 60);
  if (start === end) return false;
  return start < end ? now >= start && now < end : now >= start || now < end;
}
