import type { CommandBoard, CommandProposal } from "@/lib/competency";

export interface ApprovalDeskProps {
  board: CommandBoard | null;
}

/** The order levels, lowest to highest, for a compact rank badge (ADR-029). */
const LEVEL_RANK: Record<string, number> = {
  OBSERVE: 0,
  CONTAIN: 1,
  MANEUVER: 2,
  DOCTRINE: 3,
};

const LEVEL_LABEL: Record<string, string> = {
  OBSERVE: "observer",
  CONTAIN: "confiner",
  MANEUVER: "manœuvre",
  DOCTRINE: "doctrine",
};

function Card({ p }: { p: CommandProposal }) {
  return (
    <li className="cmd-card" data-level={p.level} data-route={p.route}>
      <div className="cmd-head">
        <span className={`cmd-level cmd-level-${LEVEL_RANK[p.level] ?? 0}`}>
          {LEVEL_LABEL[p.level] ?? p.level.toLowerCase()}
        </span>
        <span className="cmd-action">{p.action}</span>
      </div>
      <div className="cmd-meta muted">
        {p.rationale}
        {p.state === "done" ? (
          <span className="cmd-state ok"> · exécuté</span>
        ) : (
          <span className="cmd-state wait"> · en attente d&apos;approbation</span>
        )}
      </div>
    </li>
  );
}

/**
 * The général's approval desk (ARM-81): the autonomy gate (ADR-029) made visible. Each real
 * capture's defensive response is a proposal at an order level; the gate routes it. Below the
 * autonomy threshold the engine acts alone (left); at or above it, the action waits for the human
 * général (right). Rendered from the snapshot the bench writes — the console never drifts.
 */
export function ApprovalDesk({ board }: ApprovalDeskProps) {
  if (!board || board.proposals.length === 0) {
    return <p className="muted">Aucune décision de commandement à afficher.</p>;
  }
  const auto = board.proposals.filter((p) => p.route === "auto");
  const awaiting = board.proposals.filter((p) => p.route !== "auto");
  const thresholdLabel = LEVEL_LABEL[board.threshold] ?? board.threshold.toLowerCase();
  return (
    <div className="approval">
      <h2>Bureau d&apos;approbation du général</h2>
      <p className="muted">
        Seuil d&apos;autonomie : <strong>{thresholdLabel}</strong>. En dessous, l&apos;armée agit
        seule&nbsp;; à partir de ce niveau, l&apos;action attend l&apos;approbation du général
        humain. L&apos;IA propose, elle ne s&apos;approuve jamais elle-même.
      </p>
      <div className="approval-cols">
        <section className="approval-col" data-col="auto">
          <h3>
            Sur pilote automatique <span className="count">{board.autopilot}</span>
          </h3>
          <ul className="cmd-list">
            {auto.map((p) => (
              <Card key={`${p.scenario}-${p.action}`} p={p} />
            ))}
          </ul>
        </section>
        <section className="approval-col" data-col="awaiting">
          <h3>
            En attente du général <span className="count">{board.awaiting}</span>
          </h3>
          <ul className="cmd-list">
            {awaiting.map((p) => (
              <Card key={`${p.scenario}-${p.action}`} p={p} />
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
