import type { AlertMode } from './cubeEngine';

export interface FacePreset {
  id: string;
  nameZh: string;
  nameEn: string;
  descZh: string;
  descEn: string;
  faces: [number, number, number, number, number, number];
  defaultMode: AlertMode;
}

export const FACE_PRESETS: readonly FacePreset[] = [
  {
    id: 'classic-study',
    nameZh: '经典学习专注',
    nameEn: 'Classic Study',
    descZh: '出厂默认六面刻度，兼顾短冲刺与深度阅读',
    descEn: 'Factory 6-face scale for sprints and deep study',
    faces: [5, 10, 15, 25, 45, 60],
    defaultMode: 'SILENT_HAPTIC',
  },
  {
    id: 'hiit-workout',
    nameZh: '健身 HIIT 间歇',
    nameEn: 'HIIT Workout',
    descZh: '高强度间歇训练、平板支撑与组间休息',
    descEn: 'High-intensity intervals, planks, and recovery sets',
    faces: [1, 2, 3, 5, 10, 15],
    defaultMode: 'SOFT_BUZZER',
  },
  {
    id: 'deep-work',
    nameZh: '深度工作流',
    nameEn: 'Deep Work',
    descZh: '面向编程、写作与科研的长时间心流区间',
    descEn: 'Extended flow blocks for coding, writing & research',
    faces: [15, 25, 45, 60, 90, 120],
    defaultMode: 'SILENT_HAPTIC',
  },
  {
    id: 'pomodoro-sprint',
    nameZh: '番茄工作法循环',
    nameEn: 'Pomodoro Sprint',
    descZh: '5m短休 / 15m长休 / 25m标准番茄 / 50m双番茄',
    descEn: '5m break / 15m long break / 25m & 50m focus cycles',
    faces: [5, 15, 25, 25, 50, 50],
    defaultMode: 'LED_FLASH',
  },
];
