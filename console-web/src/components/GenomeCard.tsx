import type { AttackVector } from "../console/types";

export function GenomeCard({
  vector,
  selected,
  onSelect,
}: {
  vector: AttackVector;
  selected: boolean;
  onSelect: (id: string) => void;
}) {
  const warm = vector.status === "EVADING";
  const recall =
    vector.current_recall === null ? "—" : `${Math.round(vector.current_recall * 100)}%`;
  return (
    <button
      type="button"
      className={`genome-card${selected ? " is-selected" : ""}`}
      data-testid="genome-card"
      data-vector={vector.vector_id}
      data-status={vector.status}
      onClick={() => onSelect(vector.vector_id)}
    >
      <header className="genome-card__head">
        <span className="mono genome-card__id">{vector.vector_id}</span>
        <span className={`status-chip${warm ? " is-warm" : ""}`}>{vector.status}</span>
      </header>
      <p className="genome-card__name">{vector.name}</p>
      <dl className="genome-card__meta">
        <div>
          <dt className="eyebrow">Rail / channel</dt>
          <dd>
            {vector.rail} · {vector.channel}
          </dd>
        </div>
        <div>
          <dt className="eyebrow">Amplifier</dt>
          <dd>{vector.amplifier ?? "—"}</dd>
        </div>
        <div>
          <dt className="eyebrow">Recall</dt>
          <dd className="mono">{recall}</dd>
        </div>
      </dl>
    </button>
  );
}
