/**
 * 5-tap Median + 1D Kalman RSSI Filter & Log-Distance Path Loss Estimator.
 * Mirrors firmware/src/findtag_rssi.c identically.
 */

export type ProximityZone = 'immediate' | 'near' | 'far' | 'weak';

export class RssiKalmanFilter {
  private readonly medianBuf: number[] = [];
  private readonly windowSize = 5;
  private initialized = false;
  private xEst = -70;
  private pCov = 4.0;
  private readonly qProc = 0.08;
  private readonly rMeas = 2.5;
  public readonly txPower1m: number;
  public readonly pathLossN: number;

  constructor(txPower1m = -59, pathLossN = 2.2) {
    this.txPower1m = txPower1m;
    this.pathLossN = pathLossN;
  }

  public update(rawRssi: number): number {
    const clamped = Math.max(-110, Math.min(-15, rawRssi));
    this.medianBuf.push(clamped);
    if (this.medianBuf.length > this.windowSize) {
      this.medianBuf.shift();
    }

    const sorted = [...this.medianBuf].sort((a, b) => a - b);
    const mid = Math.floor(sorted.length / 2);
    const zMed = sorted.length % 2 === 1 ? sorted[mid] : 0.5 * (sorted[mid - 1] + sorted[mid]);

    if (!this.initialized) {
      this.xEst = zMed;
      this.pCov = 2.0;
      this.initialized = true;
      return this.xEst;
    }

    const pPred = this.pCov + this.qProc;
    const kGain = pPred / (pPred + this.rMeas);
    this.xEst = this.xEst + kGain * (zMed - this.xEst);
    this.pCov = (1 - kGain) * pPred;
    return this.xEst;
  }

  public getFilteredRssi(): number {
    return this.xEst;
  }

  public estimateDistanceMeters(): number {
    if (!this.initialized) return 10.0;
    const exp = (this.txPower1m - this.xEst) / (10 * this.pathLossN);
    const d = Math.pow(10, exp);
    return Math.max(0.15, Math.min(35.0, d));
  }

  public static classifyZone(distanceM: number): ProximityZone {
    if (distanceM < 1.0) return 'immediate';
    if (distanceM < 3.5) return 'near';
    if (distanceM < 10.0) return 'far';
    return 'weak';
  }

  public static distanceToIdealRssi(distanceM: number, txPower1m = -59, pathLossN = 2.2): number {
    const d = Math.max(0.15, distanceM);
    return txPower1m - 10 * pathLossN * Math.log10(d);
  }
}
