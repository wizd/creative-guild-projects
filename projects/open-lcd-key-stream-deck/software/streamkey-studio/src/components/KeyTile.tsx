import React from 'react';
import { BUILTIN_ICONS } from '../data/presets';
import type { KeyConfig } from '../types';

interface KeyTileProps {
  index: number;
  config: KeyConfig;
  selected: boolean;
  pressed: boolean;
  simulateMode: boolean;
  onSelect: () => void;
  onSimulatePress: () => void;
  onDragStart: (e: React.DragEvent) => void;
  onDragOver: (e: React.DragEvent) => void;
  onDrop: (e: React.DragEvent) => void;
}

export const KeyTile: React.FC<KeyTileProps> = ({
  index,
  config,
  selected,
  pressed,
  simulateMode,
  onSelect,
  onSimulatePress,
  onDragStart,
  onDragOver,
  onDrop,
}) => {
  const presetSvg = BUILTIN_ICONS.find((i) => i.id === config.visual.iconValue) ?? BUILTIN_ICONS[0];
  const badgeText =
    config.actionType === 'folder'
      ? 'DIR'
      : config.actionType === 'back'
        ? 'BACK'
        : config.actionType.toUpperCase();

  return (
    <button
      type="button"
      data-testid={`deck-key-${index}`}
      draggable={!simulateMode}
      onDragStart={onDragStart}
      onDragOver={onDragOver}
      onDrop={onDrop}
      onClick={() => {
        if (simulateMode) {
          onSimulatePress();
        } else {
          onSelect();
        }
      }}
      onDoubleClick={onSimulatePress}
      className={`sk-key ${selected ? 'is-selected' : ''} ${pressed ? 'is-pressed' : ''}`}
      style={
        {
          '--accent': config.visual.accentColor,
          background: `linear-gradient(145deg, ${config.visual.bgStart}, ${config.visual.bgEnd})`,
        } as React.CSSProperties
      }
      aria-label={`Key ${index + 1}: ${config.title}`}
    >
      <span className="sk-key-index">{index + 1}</span>
      <span className="sk-key-badge">{badgeText}</span>

      <div className="sk-key-glyph">
        {config.visual.iconType === 'image' && config.visual.iconValue ? (
          <img src={config.visual.iconValue} alt={config.title} className="sk-key-img" />
        ) : config.visual.iconType === 'emoji' ? (
          <span className="sk-key-emoji">{config.visual.iconValue}</span>
        ) : (
          <svg viewBox="0 0 72 72" className="sk-key-svg" aria-hidden="true">
            <path d={presetSvg.svgPath} fill={config.visual.accentColor} />
          </svg>
        )}
      </div>

      {config.visual.showLabel && <span className="sk-key-label">{config.visual.label}</span>}
    </button>
  );
};
