import { type Fusion } from "@/lib/competency";

export interface FusionPictureProps {
  fusion: Fusion | null;
}

/**
 * hq's fused intelligence picture (Arc D, ARM-96): what it holds firm against what it only pieced
 * together, and how a flow seen from both ends raised the partial fragments.
 *
 * Three readings of the same captures, rendered from the snapshot the bench writes so the console
 * never drifts from the fusion logic:
 * - reconstitution (ARM-93): the implant's fragments, confirmed (seen live) vs partial (carried in
 *   from a blackout);
 * - correlation (ARM-94): in-lab flows the two patrols each saw a leg of, confirmed from both ends;
 * - the payoff (ARM-95): a confirmed flow raising this host's partial fragments to a firm picture.
 */
export function FusionPicture({ fusion }: FusionPictureProps) {
  if (!fusion) {
    return <p className="muted">Pas encore d&apos;image de fusion : lancez une capture.</p>;
  }
  const { reconstitute: r, correlate: c, fuse: f, host, autonomy: a, capacity: cap } = fusion;
  const share = r.partial_share === null ? "—" : `${Math.round(r.partial_share * 100)} %`;
  const pct = (g: number | null) => (g === null ? "—" : `${Math.round(g * 100)} %`);
  return (
    <div data-fusion>
      <h2>Fusion du renseignement</h2>
      <p className="muted">
        Ce que hq tient pour sûr, ce qu&apos;il a reconstitué, et ce qu&apos;un flux vu des deux
        bouts a relevé — pour l&apos;hôte {host}.
      </p>

      <div className="fusion-row" data-testid="measures">
        <h3>L&apos;implant, coupé du commandement</h3>
        <p>
          Autonomie <span data-autonomy>{pct(a.grade)}</span> (actif {a.productive_cycles}/
          {a.offline_cycles} cycles coupé) · capacité{" "}
          <span data-capacity>{pct(cap.grade)}</span> ({cap.carried} enregistrements emportés).
        </p>
      </div>

      <div className="fusion-row" data-testid="reconstitute">
        <h3>Fragments remontés</h3>
        <p>
          <span data-confirmed>{r.confirmed}</span> confirmés,{" "}
          <span data-partial>{r.partial}</span> partiels ({r.partial_records} enregistrements
          reconstitués, <span data-share>{share}</span> de l&apos;image).
        </p>
      </div>

      <div className="fusion-row" data-testid="correlate">
        <h3>Flux corrélés</h3>
        <p>
          <span data-corr-confirmed>{c.confirmed}</span> confirmés des deux bouts,{" "}
          <span data-corr-half>{c.half}</span> à une seule moitié.
        </p>
        <ul>
          {c.exchanges.map((x) => (
            <li key={x.endpoints.join("↔")} data-exchange data-quality={x.quality}>
              {x.endpoints.join(" ↔ ")} — {x.hosts.join(", ")} ({x.quality})
            </li>
          ))}
        </ul>
      </div>

      <div className="fusion-row" data-testid="fuse" data-corroborated={String(f.corroborated)}>
        <h3>Après corrélation</h3>
        <p>
          {f.corroborated ? (
            <>
              <span data-lifted>{f.lifted}</span> fragments partiels de {host} relevés par{" "}
              {f.corroborating_flows} flux confirmé(s) ({f.lifted_records} enregistrements) — image
              ferme.
            </>
          ) : (
            <>Aucun flux ne corrobore {host} : {f.partial} fragments restent partiels.</>
          )}
        </p>
      </div>
    </div>
  );
}
