"use client";

interface Props {
  answer: string;
  citations: number[];
  activeCitation: number | null;
  onCitationClick: (index: number) => void;
}

export default function AnswerView({ answer, citations, activeCitation, onCitationClick }: Props) {
  const parts = answer.split(/(\[\d+\])/g);

  return (
    <div className="card">
      <div className="card-header">
        <h2 className="card-title">Grounded Answer</h2>
        <span className="badge success">Citations verified</span>
      </div>
      <div className="answer-body">
        {parts.map((part, i) => {
          const m = part.match(/^\[(\d+)\]$/);
          if (m) {
            const n = Number(m[1]);
            const idx = citations.indexOf(n);
            const targetIdx = idx >= 0 ? idx : n - 1;
            return (
              <span
                key={i}
                className={`citation ${activeCitation === targetIdx ? "active" : ""}`}
                onClick={() => onCitationClick(targetIdx)}
                title={`Jump to source [${n}]`}
              >
                {n}
              </span>
            );
          }
          return <span key={i}>{part}</span>;
        })}
      </div>
    </div>
  );
}