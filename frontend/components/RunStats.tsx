"use client";

interface Props {
  latencyMs: number;
  tokens: number;
  costUsd: number;
  sourceCount: number;
}

export default function RunStats({ latencyMs, tokens, costUsd, sourceCount }: Props) {
  return (
    <div className="stats-strip">
      <div className="stat-box">
        <div className="stat-label">Latency</div>
        <div className="stat-value">{latencyMs.toFixed(0)} ms</div>
      </div>
      <div className="stat-box">
        <div className="stat-label">Tokens</div>
        <div className="stat-value">{tokens}</div>
      </div>
      <div className="stat-box">
        <div className="stat-label">Cost / Query</div>
        <div className="stat-value">${costUsd.toFixed(5)}</div>
      </div>
      <div className="stat-box">
        <div className="stat-label">Sources</div>
        <div className="stat-value">{sourceCount}</div>
      </div>
    </div>
  );
}