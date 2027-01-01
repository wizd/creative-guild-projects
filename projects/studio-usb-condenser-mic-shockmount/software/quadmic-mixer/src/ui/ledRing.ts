/**
 * QuadMic USB — Interactive 12-LED RGB Ring & Tap-to-Mute Top Crown Component
 * Matches Phase 1 M15 diffuser (OD 45.8mm / ID 41.3mm) & M16 capacitive dish.
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

import { MuteLedMode } from '../protocol/quadmicProtocol';

export interface LedRingRenderParams {
  muted: boolean;
  liveHex: string;
  muteLedMode: MuteLedMode;
  brightnessPct: number;
  levelNorm: number; // 0..1 voice reactivity
}

export class QuadMicLedRing {
  private container: HTMLElement;
  private leds: SVGCircleElement[] = [];
  private glowRing!: SVGCircleElement;
  private statusText!: SVGTextElement;
  private slashLine!: SVGLineElement;
  private onToggleMute: () => void;

  constructor(container: HTMLElement, onToggleMute: () => void) {
    this.container = container;
    this.onToggleMute = onToggleMute;
    this.mount();
  }

  private mount(): void {
    const svgNS = 'http://www.w3.org/2000/svg';
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.id = 'tap-to-mute-crown';
    btn.className = 'crown-button';
    btn.setAttribute('aria-label', 'Tap to Mute Microphone');
    btn.addEventListener('click', this.onToggleMute);

    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('viewBox', '0 0 220 220');
    svg.setAttribute('class', 'crown-svg');

    // Outer barrel bezel (navy metallic ring)
    const outerBezel = document.createElementNS(svgNS, 'circle');
    outerBezel.setAttribute('cx', '110');
    outerBezel.setAttribute('cy', '110');
    outerBezel.setAttribute('r', '104');
    outerBezel.setAttribute('fill', '#172338');
    outerBezel.setAttribute('stroke', '#334155');
    outerBezel.setAttribute('stroke-width', '3');
    svg.appendChild(outerBezel);

    // M15 Diffuser glow ring
    this.glowRing = document.createElementNS(svgNS, 'circle');
    this.glowRing.setAttribute('cx', '110');
    this.glowRing.setAttribute('cy', '110');
    this.glowRing.setAttribute('r', '89');
    this.glowRing.setAttribute('fill', 'none');
    this.glowRing.setAttribute('stroke', '#5ef2c8');
    this.glowRing.setAttribute('stroke-width', '14');
    this.glowRing.setAttribute('stroke-opacity', '0.28');
    svg.appendChild(this.glowRing);

    // 12x WS2812B-2020 LEDs evenly placed every 30 degrees
    for (let i = 0; i < 12; i++) {
      const angleRad = ((i * 30 - 90) * Math.PI) / 180;
      const cx = 110 + 89 * Math.cos(angleRad);
      const cy = 110 + 89 * Math.sin(angleRad);
      const led = document.createElementNS(svgNS, 'circle');
      led.setAttribute('cx', cx.toFixed(1));
      led.setAttribute('cy', cy.toFixed(1));
      led.setAttribute('r', '6.2');
      led.setAttribute('data-led-index', String(i));
      led.setAttribute('fill', '#5ef2c8');
      led.setAttribute('stroke', '#0f172a');
      led.setAttribute('stroke-width', '1.2');
      svg.appendChild(led);
      this.leds.push(led);
    }

    // M16 Shallow touch dish
    const dish = document.createElementNS(svgNS, 'circle');
    dish.setAttribute('cx', '110');
    dish.setAttribute('cy', '110');
    dish.setAttribute('r', '74');
    dish.setAttribute('fill', '#0d1526');
    dish.setAttribute('stroke', '#253550');
    dish.setAttribute('stroke-width', '2');
    svg.appendChild(dish);

    // Microphone icon inside dish
    const micBody = document.createElementNS(svgNS, 'rect');
    micBody.setAttribute('x', '99');
    micBody.setAttribute('y', '74');
    micBody.setAttribute('width', '22');
    micBody.setAttribute('height', '38');
    micBody.setAttribute('rx', '11');
    micBody.setAttribute('fill', 'none');
    micBody.setAttribute('stroke', '#e2e8f0');
    micBody.setAttribute('stroke-width', '3.5');
    svg.appendChild(micBody);

    const micArc = document.createElementNS(svgNS, 'path');
    micArc.setAttribute('d', 'M89 102 a21 21 0 0 0 42 0 M110 123 v12 M98 135 h24');
    micArc.setAttribute('fill', 'none');
    micArc.setAttribute('stroke', '#e2e8f0');
    micArc.setAttribute('stroke-width', '3.5');
    micArc.setAttribute('stroke-linecap', 'round');
    svg.appendChild(micArc);

    this.slashLine = document.createElementNS(svgNS, 'line');
    this.slashLine.setAttribute('x1', '82');
    this.slashLine.setAttribute('y1', '132');
    this.slashLine.setAttribute('x2', '138');
    this.slashLine.setAttribute('y2', '76');
    this.slashLine.setAttribute('stroke', '#e11d48');
    this.slashLine.setAttribute('stroke-width', '4.5');
    this.slashLine.setAttribute('stroke-linecap', 'round');
    this.slashLine.setAttribute('opacity', '0');
    svg.appendChild(this.slashLine);

    this.statusText = document.createElementNS(svgNS, 'text');
    this.statusText.setAttribute('x', '110');
    this.statusText.setAttribute('y', '160');
    this.statusText.setAttribute('text-anchor', 'middle');
    this.statusText.setAttribute('fill', '#cbd5e1');
    this.statusText.setAttribute('font-size', '12');
    this.statusText.setAttribute('font-family', 'ui-monospace, monospace');
    this.statusText.setAttribute('font-weight', '700');
    this.statusText.textContent = 'LIVE · 拾音中';
    svg.appendChild(this.statusText);

    btn.appendChild(svg);
    this.container.innerHTML = '';
    this.container.appendChild(btn);
  }

  public update(params: LedRingRenderParams): void {
    const btn = this.container.querySelector('#tap-to-mute-crown') as HTMLButtonElement | null;
    let color = params.liveHex;
    let opacity = Math.max(0.18, (params.brightnessPct / 100) * (0.76 + 0.24 * params.levelNorm));

    if (params.muted) {
      if (params.muteLedMode === 'off') {
        color = '#1e293b';
        opacity = 0.25;
      } else if (params.muteLedMode === 'amber') {
        color = '#d97706';
        opacity = Math.max(0.3, params.brightnessPct / 100);
      } else {
        color = '#e11d48';
        opacity = Math.max(0.35, params.brightnessPct / 100);
      }
    }

    this.glowRing.setAttribute('stroke', color);
    this.glowRing.setAttribute('stroke-opacity', (opacity * 0.45).toFixed(2));
    this.slashLine.setAttribute('opacity', params.muted ? '1' : '0');
    this.statusText.textContent = params.muted ? 'MUTED · 已静音' : 'LIVE · 拾音中';
    this.statusText.setAttribute('fill', params.muted ? '#fb7185' : '#e2e8f0');

    for (const led of this.leds) {
      led.setAttribute('fill', color);
      led.setAttribute('fill-opacity', opacity.toFixed(2));
    }

    if (btn) {
      btn.setAttribute('aria-pressed', params.muted ? 'true' : 'false');
      btn.setAttribute('data-mute-state', params.muted ? 'muted' : 'live');
      btn.setAttribute('data-ring-color', color);
    }
  }
}
