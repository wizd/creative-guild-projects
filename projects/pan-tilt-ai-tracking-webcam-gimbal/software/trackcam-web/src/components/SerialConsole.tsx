import React, { useState } from "react";
import { SerialLogEntry } from "../core/serialBridge";
import { Lang, STRINGS } from "../core/i18n";

interface Props {
  lang: Lang;
  logs: SerialLogEntry[];
  onSendCommand: (cmd: string) => void;
}

export const SerialConsole: React.FC<Props> = ({ lang, logs, onSendCommand }) => {
  const [input, setInput] = useState("");
  const t = STRINGS[lang];

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const cmd = input.trim();
    if (!cmd) return;
    onSendCommand(cmd);
    setInput("");
  };

  return (
    <div className="card serial-card">
      <div className="card-head">
        <h3>{t.serialTitle}</h3>
        <div className="quick-cmds">
          {["PING", "STATUS", "HOME"].map((c) => (
            <button
              key={c}
              type="button"
              className="btn btn-xs btn-ghost mono"
              onClick={() => onSendCommand(c)}
            >
              {c}
            </button>
          ))}
        </div>
      </div>
      <div className="serial-log mono" data-testid="serial-log">
        {logs.map((entry) => (
          <div key={entry.id} className={`log-line log-${entry.dir.toLowerCase()}`}>
            <span className="log-ts">{entry.ts}</span>
            <span className="log-dir">{entry.dir}</span>
            <span className="log-text">{entry.text}</span>
          </div>
        ))}
      </div>
      <form className="serial-form" onSubmit={handleSubmit}>
        <input
          type="text"
          className="serial-input mono"
          placeholder="PRESET 2 | GOTO 30 10 | PRIVACY 1 | STATUS"
          value={input}
          data-testid="serial-input"
          onChange={(e) => setInput(e.target.value)}
        />
        <button type="submit" className="btn btn-sm btn-copper" data-testid="serial-send">
          {t.sendCmd}
        </button>
      </form>
    </div>
  );
};
