import {
  computeLinks,
  computePositions,
  MAP_H,
  MAP_W,
  roleSpec,
  sidecarsFor,
  stars,
  type Topology,
  ZONE_LABEL,
  ZONE_ORDER,
  ZONE_TINT,
} from "@/lib/terrain";

export type HostStatus = "normal" | "compromised" | "isolated";

export interface TerrainOverlay {
  statusByHost: Record<string, HostStatus>;
  alerted: string[];
  /** The attacker's current move: a beam animated from `from` to `to` (resolved host names). */
  path?: { from: string; to: string } | null;
}

export interface TerrainMapProps {
  topology: Topology;
  /** Optional replay state: paint hosts compromised / isolated, and pulse the alerted ones. */
  overlay?: TerrainOverlay;
}

/**
 * The terrain as a galaxy of nodes: zones along the attacker's path, each host coloured by role,
 * faint links between hosts that share a zone, the army sidecars each host carries, and the
 * reference defender over all. Pure and presentational — a later story drives it with run events.
 */
export function TerrainMap({ topology, overlay }: TerrainMapProps) {
  const hosts = topology.hosts;
  const pos = computePositions(hosts);
  const links = computeLinks(hosts, pos);

  return (
    <svg viewBox={`0 0 ${MAP_W} ${MAP_H}`} width="100%" role="img" aria-label="carte du terrain">
      <rect x={0} y={0} width={MAP_W} height={MAP_H} fill="#070b16" />

      <g className="stars">
        {stars().map((s, i) => (
          <circle key={i} cx={s.cx} cy={s.cy} r={s.r} fill="#ffffff" opacity={s.o} />
        ))}
      </g>

      {ZONE_ORDER.map((zone, i) => {
        const x = 190 + i * 330 - 140;
        return (
          <g key={zone} data-zone={zone}>
            <rect
              x={x}
              y={110}
              width={280}
              height={500}
              rx={18}
              fill={ZONE_TINT[zone]}
              opacity={0.5}
              stroke="#223"
              strokeWidth={1}
            />
            <text x={x + 140} y={140} textAnchor="middle" className="zlabel">
              {ZONE_LABEL[zone]}
            </text>
          </g>
        );
      })}

      <g className="links">
        {links.map((l) => (
          <line
            key={`${l.a}-${l.b}`}
            x1={l.x1}
            y1={l.y1}
            x2={l.x2}
            y2={l.y2}
            stroke={l.hostile ? "#ff5468" : "#4a5a7a"}
            strokeWidth={1}
            opacity={l.hostile ? 0.28 : 0.16}
          />
        ))}
      </g>

      {(() => {
        const path = overlay?.path;
        if (!path) return null;
        const a = pos[path.from];
        const b = pos[path.to];
        if (!a || !b) return null;
        return (
          <g className="attack-path" data-from={path.from} data-to={path.to}>
            <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} className="beam-glow" />
            <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} className="beam" />
          </g>
        );
      })()}

      {/* The reference defender decides for the whole terrain; it sits on no network of its own. */}
      <g className="node" data-host="defender" data-role="defender" data-sidecars="defender" transform={`translate(${MAP_W / 2},70)`}>
        <circle r={22} fill="#ffffff" opacity={0.12} />
        <circle r={15} fill="#e8edf7" opacity={0.9} stroke="#0c1326" strokeWidth={2} />
        <text y={-26} textAnchor="middle" className="hname">
          défenseur · QG
        </text>
        <text y={5} textAnchor="middle" className="hrole" fill="#0c1326">
          ⌘
        </text>
      </g>

      <g className="nodes">
        {Object.entries(hosts)
          .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
          .map(([name, host]) => {
            const spec = roleSpec(host.role);
            const r = spec.r;
            const cars = sidecarsFor(host.role);
            const { x, y } = pos[name];
            const status = overlay?.statusByHost[name] ?? "normal";
            const alerted = overlay?.alerted.includes(name) ?? false;
            const nodeOpacity = status === "isolated" ? 0.4 : 1;
            return (
              <g key={name}>
                <g
                  className="node"
                  data-host={name}
                  data-role={host.role}
                  data-zones={Object.keys(host.addresses).join(",")}
                  data-sidecars={cars.join(",")}
                  data-status={status}
                  transform={`translate(${x},${y})`}
                  opacity={nodeOpacity}
                >
                  {alerted && (
                    <circle r={r + 16} fill="none" stroke="#f5c542" strokeWidth={2.5} opacity={0.85} />
                  )}
                  {status === "compromised" && (
                    <circle r={r + 11} fill="none" stroke="#ff5468" strokeWidth={3} opacity={0.95} />
                  )}
                  {status === "isolated" && (
                    <circle
                      r={r + 11}
                      fill="none"
                      stroke="#8ea2c0"
                      strokeWidth={2}
                      strokeDasharray="5 4"
                    />
                  )}
                  <circle r={r + 10} fill={spec.color} opacity={0.14} />
                  <circle r={r} fill={spec.color} opacity={0.9} stroke="#0c1326" strokeWidth={2} />
                  <text y={-(r + 10)} textAnchor="middle" className="hname">
                    {name}
                  </text>
                  <text y={5} textAnchor="middle" className="hrole">
                    {spec.label}
                  </text>
                </g>
                {cars.map((car, k) => (
                  <g key={car} className="sidecar" data-sidecar={car}>
                    <circle
                      cx={x - (cars.length - 1) * 9 + k * 18}
                      cy={y + r + 30}
                      r={6}
                      fill="#0c1326"
                      stroke={spec.color}
                      strokeWidth={1.2}
                    />
                    <title>{car}</title>
                  </g>
                ))}
              </g>
            );
          })}
      </g>
    </svg>
  );
}
