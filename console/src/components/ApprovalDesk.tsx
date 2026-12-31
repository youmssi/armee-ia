"use client";

import { useState } from "react";

import type { CommandBoard } from "@/lib/competency";
import {
  type CommandFetcher,
  type DecisionPoster,
  defaultDecisionPoster,
  type HqCommandBoard,
  useHqCommand,
} from "@/lib/live";

export interface ApprovalDeskProps {
  /** The static board the bench writes into the snapshot — the offline fallback (no buttons). */
  board: CommandBoard | null;
  /** hq base URL (NEXT_PUBLIC_HQ_URL). When set and hq answers, the board is live and the
   * général can approve/reject escalated proposals. */
  hqUrl?: string;
  /** Injectable for tests. */
  fetcher?: CommandFetcher;
  poster?: DecisionPoster;
}

/** The label the console records as the approver: the human général at the console. hq refuses
 * any machine id (engine/ai/autopilot), so this must be a human-looking name (ARM-82). */
const CONSOLE_APPROVER = "general-console";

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

/** The fields the desk renders — satisfied by both the snapshot's proposals (no id) and hq's
 * live proposals (with id). An id plus a pending escalation is what earns the général's buttons. */
interface DeskProposal {
  id?: string;
  action: string;
  level: string;
  rationale: string;
  route: string;
  state: string;
  approver?: string | null;
}

interface DeskBoard {
  threshold: string;
  proposals: DeskProposal[];
  autopilot: number;
  awaiting: number;
}

function toDesk(board: CommandBoard | HqCommandBoard): DeskBoard {
  return {
    threshold: board.threshold,
    autopilot: board.autopilot,
    awaiting: board.awaiting,
    proposals: board.proposals.map((p) => ({
      id: "id" in p ? p.id : undefined,
      action: p.action,
      level: p.level,
      rationale: p.rationale,
      route: p.route,
      state: p.state,
      approver: p.approver,
    })),
  };
}

function stateNote(p: DeskProposal) {
  if (p.state === "done") return <span className="cmd-state ok"> · exécuté</span>;
  if (p.state === "approved") {
    return <span className="cmd-state ok"> · approuvé{p.approver ? ` (${p.approver})` : ""}</span>;
  }
  if (p.state === "rejected") return <span className="cmd-state no"> · rejeté</span>;
  return <span className="cmd-state wait"> · en attente d&apos;approbation</span>;
}

interface CardProps {
  p: DeskProposal;
  onApprove?: () => void;
  onReject?: () => void;
  busy?: boolean;
}

function Card({ p, onApprove, onReject, busy }: CardProps) {
  const decidable = Boolean(onApprove && onReject && p.state === "pending");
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
        {stateNote(p)}
      </div>
      {decidable && (
        <div className="cmd-actions">
          <button type="button" className="btn-approve" disabled={busy} onClick={onApprove}>
            Approuver
          </button>
          <button type="button" className="btn-reject" disabled={busy} onClick={onReject}>
            Rejeter
          </button>
        </div>
      )}
    </li>
  );
}

/**
 * The général's approval desk (ARM-81, ARM-83): the autonomy gate (ADR-029) made visible and,
 * when hq is reachable, actionable. Each real capture's defensive response is a proposal at an
 * order level; the gate routes it. Below the autonomy threshold the engine acts alone (left); at
 * or above it, the action waits for the human général (right), who now approves or rejects it —
 * the decision goes to hq (ARM-82), which refuses any approval from the AI itself. With no hq, the
 * desk falls back to the snapshot the bench writes, read-only.
 */
export function ApprovalDesk({ board, hqUrl, fetcher, poster }: ApprovalDeskProps) {
  const [reloadKey, setReloadKey] = useState(0);
  const [busy, setBusy] = useState<Record<string, boolean>>({});
  const live = useHqCommand(hqUrl ? hqUrl : null, { fetcher, reloadKey });

  const source = live.board ?? board;
  if (!source || source.proposals.length === 0) {
    return <p className="muted">Aucune décision de commandement à afficher.</p>;
  }
  const shown = toDesk(source);
  const interactive = Boolean(hqUrl) && live.ok && live.board !== null;

  const decide = async (id: string, decision: "approve" | "reject") => {
    if (!hqUrl) return;
    const post = poster ?? defaultDecisionPoster;
    setBusy((m) => ({ ...m, [id]: true }));
    try {
      await post(hqUrl, id, decision, CONSOLE_APPROVER);
      setReloadKey((k) => k + 1);
    } finally {
      setBusy((m) => ({ ...m, [id]: false }));
    }
  };

  const auto = shown.proposals.filter((p) => p.route === "auto");
  const awaiting = shown.proposals.filter((p) => p.route !== "auto");
  const thresholdLabel = LEVEL_LABEL[shown.threshold] ?? shown.threshold.toLowerCase();

  return (
    <div className="approval">
      <h2>Bureau d&apos;approbation du général</h2>
      <p className="muted">
        Seuil d&apos;autonomie : <strong>{thresholdLabel}</strong>. En dessous, l&apos;armée agit
        seule&nbsp;; à partir de ce niveau, l&apos;action attend l&apos;approbation du général
        humain. L&apos;IA propose, elle ne s&apos;approuve jamais elle-même.
        {interactive ? (
          <span className="cmd-live"> · relié à hq</span>
        ) : (
          hqUrl && <span className="cmd-offline"> · hq hors ligne (lecture seule)</span>
        )}
      </p>
      <div className="approval-cols">
        <section className="approval-col" data-col="auto">
          <h3>
            Sur pilote automatique <span className="count">{shown.autopilot}</span>
          </h3>
          <ul className="cmd-list">
            {auto.map((p) => (
              <Card key={p.id ?? `${p.action}`} p={p} />
            ))}
          </ul>
        </section>
        <section className="approval-col" data-col="awaiting">
          <h3>
            En attente du général <span className="count">{shown.awaiting}</span>
          </h3>
          <ul className="cmd-list">
            {awaiting.map((p) => {
              const canDecide = interactive && p.id !== undefined;
              return (
                <Card
                  key={p.id ?? `${p.action}`}
                  p={p}
                  busy={p.id ? busy[p.id] : false}
                  onApprove={canDecide ? () => void decide(p.id as string, "approve") : undefined}
                  onReject={canDecide ? () => void decide(p.id as string, "reject") : undefined}
                />
              );
            })}
          </ul>
        </section>
      </div>
    </div>
  );
}
