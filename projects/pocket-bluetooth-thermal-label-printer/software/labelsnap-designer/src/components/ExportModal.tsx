import React, { useState } from 'react';
import type { LabelDocument, RasterOutput } from '../types';
import { formatHexPreview, type EscPosStreamResult } from '../lib/escposEncoder';
import {
  exportEscPosFile,
  exportMonoPng,
  exportProjectJson,
  getTransportSupport,
  sendViaWebBle,
  sendViaWebSerial,
} from '../lib/transport';

interface ExportModalProps {
  doc: LabelDocument;
  raster: RasterOutput;
  stream: EscPosStreamResult;
  lang: 'zh' | 'en';
  onChangeEncoding: (mode: 'gsv0' | 'rle') => void;
  onClose: () => void;
}

export const ExportModal: React.FC<ExportModalProps> = ({
  doc,
  raster,
  stream,
  lang,
  onChangeEncoding,
  onClose,
}) => {
  const support = getTransportSupport();
  const [status, setStatus] = useState<string>('');
  const [busy, setBusy] = useState(false);

  const handleBle = async () => {
    setBusy(true);
    setStatus(lang === 'zh' ? '正在搜索 LabelSnap-BT 设备...' : 'Scanning for LabelSnap-BT via WebBLE...');
    try {
      const name = await sendViaWebBle(stream.bytes, (pct) => {
        setStatus(`BLE ${pct}%`);
      });
      setStatus(lang === 'zh' ? `已通过蓝牙发送至 ${name} (${stream.bytes.length} B)` : `Sent ${stream.bytes.length} B to ${name}`);
    } catch (err) {
      setStatus(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleSerial = async () => {
    setBusy(true);
    setStatus(lang === 'zh' ? '正在打开 USB-C 串口 (115200)...' : 'Opening WebSerial USB-C port...');
    try {
      await sendViaWebSerial(stream.bytes, (pct) => {
        setStatus(`USB Serial ${pct}%`);
      });
      setStatus(lang === 'zh' ? `串口发送完成 (${stream.bytes.length} B)` : `Sent ${stream.bytes.length} B via USB Serial`);
    } catch (err) {
      setStatus(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal-backdrop" data-testid="export-modal" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="panel-title" style={{ marginBottom: 12 }}>
          <span>
            {lang === 'zh' ? 'ESC/POS 打印流与离线导出中心' : 'ESC/POS Stream, WebBLE/WebSerial & Offline Export'}
          </span>
          <button type="button" className="btn" onClick={onClose}>✕</button>
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 12 }}>
          <button
            type="button"
            data-testid="enc-mode-rle"
            className={`btn ${doc.encodingMode === 'rle' ? 'btn-primary' : ''}`}
            onClick={() => onChangeEncoding('rle')}
          >
            LabelSnap RLE (0x1F 0x11)
          </button>
          <button
            type="button"
            data-testid="enc-mode-gsv0"
            className={`btn ${doc.encodingMode === 'gsv0' ? 'btn-primary' : ''}`}
            onClick={() => onChangeEncoding('gsv0')}
          >
            Standard ESC/POS (GS v 0)
          </button>
        </div>

        <div className="metrics-grid" style={{ marginBottom: 12 }}>
          <div className="metric-card">
            <div className="metric-label">{lang === 'zh' ? '总字节数' : 'Total Stream Bytes'}</div>
            <div className="metric-val" data-testid="modal-total-bytes">{stream.bytes.length} B</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">{lang === 'zh' ? '原始位图 / 压缩率' : 'Raw Bitmap / Ratio'}</div>
            <div className="metric-val">
              {stream.rawBitmapBytes} B → {Math.round(stream.compressionRatio * 100)}%
            </div>
          </div>
        </div>

        <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--fjord)', marginBottom: 4 }}>
          {lang === 'zh' ? '二进制指令头与前 256 字节预览 (HEX)' : 'Binary Command Stream Preview (First 256 Bytes HEX)'}
        </div>
        <div className="hex-box" data-testid="hex-preview">
          {formatHexPreview(stream.bytes, 256)}
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 14 }}>
          <button type="button" className="btn btn-primary" disabled={busy} onClick={handleBle}>
            {lang === 'zh' ? 'WebBLE 蓝牙打印' : 'Print via WebBLE'} ({support.webBle ? 'API OK' : 'Offline'})
          </button>
          <button type="button" className="btn" disabled={busy} onClick={handleSerial}>
            {lang === 'zh' ? 'USB-C WebSerial 打印' : 'Print via WebSerial'} ({support.webSerial ? 'API OK' : 'Offline'})
          </button>
          <button
            type="button"
            data-testid="download-escpos-btn"
            className="btn"
            onClick={() => {
              exportEscPosFile(stream.bytes, doc.title || 'labelsnp');
              setStatus(lang === 'zh' ? '已导出 .escpos 打印流文件' : 'Downloaded .escpos binary file');
            }}
          >
            {lang === 'zh' ? '下载 .escpos' : 'Download .escpos'}
          </button>
          <button
            type="button"
            data-testid="download-png-btn"
            className="btn"
            onClick={() => {
              exportMonoPng(raster, doc.title || 'labelsnp');
              setStatus(lang === 'zh' ? '已导出 203 DPI 1-bit 预览 PNG' : 'Downloaded 203 DPI 1-bit PNG');
            }}
          >
            {lang === 'zh' ? '下载 203 DPI PNG' : 'Download 203 DPI PNG'}
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => {
              exportProjectJson(doc, doc.title || 'labelsnp');
              setStatus(lang === 'zh' ? '已导出工程 JSON' : 'Downloaded project JSON');
            }}
          >
            {lang === 'zh' ? '导出工程 JSON' : 'Export JSON'}
          </button>
        </div>

        {status && (
          <div className="status-banner" data-testid="export-status">
            {status}
          </div>
        )}
      </div>
    </div>
  );
};
