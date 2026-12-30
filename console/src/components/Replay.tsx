"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { TerrainMap } from "@/components/TerrainMap";
import { attackSucceeded, type Episode, wasDetected } from "@/lib/episode";
import { addressIndex, eventsUpTo, resolveHost, stateAt } from "@/lib/replay";
import type { Topology } from "@/lib/terrain";

export interface ReplayProps {
  episode: Episode;
  topology: Topology;
}

function describe(
  topology: Topology,
  index: Record<string, string>,
  event: Episode["events"][number],
): string {
  const from = resolveHost(topology, index, event.src) ?? event.src;
  const to = event.target_host ?? undefined;
  const arrow = from && to ? `${from} → ${to}` : (from ?? "");
  const rule = event.rule ? ` · ${event.rule}` : "";
  return `${event.type}${arrow ? ` (${arrow})` : ""}${rule}`;
}

const SPEEDS = [0.5, 1, 2, 4] as const;

export function Replay({ episode, topology }: ReplayProps) {
  const duration = episode.duration_s || 0.001;
  const [t, setT] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const frame = useRef<number | null>(null);
  const last = useRef(0);

  useEffect(() => {
    if (!playing) return;
    last.current = performance.now();
    const tick = (now: number) => {
      const dt = ((now - last.current) / 1000) * speed;
      last.current = now;
      setT((prev) => {
        const next = prev + dt;
        if (next >= duration) {
          setPlaying(false);
          return duration;
        }
        return next;
      });
      frame.current = requestAnimationFrame(tick);
    };
    frame.current = requestAnimationFrame(tick);
    return () => {
      if (frame.current) cancelAnimationFrame(frame.current);
    };
  }, [playing, duration, speed]);

  const toggle = useCallback(() => {
    setT((prev) => (prev >= duration ? 0 : prev));
    setPlaying((p) => !p);
  }, [duration]);

  const index = addressIndex(topology);
  const state = stateAt(episode, topology, t);
  const log = eventsUpTo(episode, t);
  const held = !attackSucceeded(episode);

  // The attacker's current move: a beam from where it acts to the host it touches. The target is the
  // event's target_host when set, else the host the event landed on; skip the defender's own
  // reactions (detection/isolation) and self-loops.
  const ev = state.lastEvent;
  const from = ev ? resolveHost(topology, index, ev.src) : undefined;
  const to = ev ? (ev.target_host ?? ev.host) : undefined;
  const path =
    from && to && to !== "defender" && from !== to ? { from, to } : null;

  return (
    <div className="replay">
      <div className="controls">
        <button type="button" onClick={toggle} className="play">
          {playing ? "⏸ Pause" : "▶ Lire"}
        </button>
        <button
          type="button"
          onClick={() => {
            setPlaying(false);
            setT(0);
          }}
          className="restart"
        >
          ↺
        </button>
        <input
          type="range"
          min={0}
          max={duration}
          step={0.05}
          value={t}
          onChange={(e) => {
            setPlaying(false);
            setT(Number(e.target.value));
          }}
          aria-label="timeline"
        />
        <span className="clock">
          {t.toFixed(1)} / {duration.toFixed(1)} s
        </span>
        <span className="speeds" role="group" aria-label="Vitesse de lecture">
          {SPEEDS.map((s) => (
            <button
              type="button"
              key={s}
              className={s === speed ? "spd spd-on" : "spd"}
              aria-pressed={s === speed}
              onClick={() => setSpeed(s)}
            >
              {s}×
            </button>
          ))}
        </span>
      </div>

      <TerrainMap
        topology={topology}
        overlay={{ statusByHost: state.statusByHost, alerted: state.alerted, path }}
      />

      <div className="replay-body">
        <div className="caption">
          {state.lastEvent ? (
            <span>
              <strong>{(state.lastEvent.ts - episode.t0).toFixed(1)}s</strong> ·{" "}
              {describe(topology, index, state.lastEvent)}
            </span>
          ) : (
            <span className="muted">Terrain calme — l&apos;attaque n&apos;a pas commencé.</span>
          )}
          <span className={held ? "ok" : "bad"}>
            {held ? "attaque tenue" : "trésor compromis"}
            {wasDetected(episode) ? " · détectée" : ""}
          </span>
        </div>

        <ol className="log">
          {log.map((e, i) => (
            <li key={`${e.ts}-${i}`} data-type={e.type} className={e.host === "defender" ? "def" : ""}>
              <span className="when">{(e.ts - episode.t0).toFixed(1)}s</span>
              <span className="what">{describe(topology, index, e)}</span>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
