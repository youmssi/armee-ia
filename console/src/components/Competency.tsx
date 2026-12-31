"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { type CompetencySnapshot, isGraduated, layersOf } from "@/lib/competency";

export interface CompetencyProps {
  snapshot: CompetencySnapshot | null;
}

/**
 * The army's competence, made visible: the catalogue of combat methods (which ones are graduated —
 * proven on a terrain), the roster of ranks and what each masters, and a sample assault showing how
 * the hierarchy covers an objective, escalating the hard methods to the elite. Rendered from the
 * snapshot the bench writes, so the console never drifts from the doctrine.
 *
 * Interactive (ARM-35): a layer filter narrows the attacker catalogue and the defensive postures
 * together, and each catalogue method links to its training ground — the captured run on that
 * terrain — so the map opens onto the proof.
 */
export function Competency({ snapshot }: CompetencyProps) {
  const [layer, setLayer] = useState<string | null>(null);

  const layers = useMemo(() => (snapshot ? layersOf(snapshot) : []), [snapshot]);
  const onLayer = <T extends { layer: string }>(rows: T[]) =>
    layer ? rows.filter((r) => r.layer === layer) : rows;

  if (!snapshot) {
    return (
      <p className="muted">
        Aucune donnée de compétence. Générez-la avec <code>python -m bench console-data</code>.
      </p>
    );
  }

  const catalogue = onLayer(snapshot.catalogue);
  const defense = onLayer(snapshot.defense);
  const graduated = catalogue.filter((m) => isGraduated(snapshot, m.id)).length;

  return (
    <div className="comp">
      <div className="comp-filter" role="group" aria-label="Filtrer par couche">
        <button
          type="button"
          className={layer === null ? "flt flt-on" : "flt"}
          aria-pressed={layer === null}
          onClick={() => setLayer(null)}
        >
          toutes
        </button>
        {layers.map((l) => (
          <button
            type="button"
            key={l}
            className={layer === l ? "flt flt-on" : "flt"}
            aria-pressed={layer === l}
            onClick={() => setLayer(l)}
          >
            {l}
          </button>
        ))}
      </div>

      <h2>Catalogue des méthodes</h2>
      <p className="muted">
        Les méthodes de combat (MITRE + couche maison). {graduated} sur {catalogue.length}{" "}
        graduée(s) : prouvée(s) sur un terrain et inscrite(s) au playbook.
      </p>
      {catalogue.length === 0 ? (
        <p className="muted-cell">Aucune méthode sur cette couche.</p>
      ) : (
        <table className="runs">
          <thead>
            <tr>
              <th>Méthode</th>
              <th>Nom</th>
              <th>Tactique</th>
              <th>Couche</th>
              <th>État</th>
              <th>Terrain</th>
            </tr>
          </thead>
          <tbody>
            {catalogue.map((m) => {
              const grad = snapshot.playbook.find((p) => p.method === m.id);
              return (
                <tr key={m.id} data-method={m.id}>
                  <td>
                    <code className="mid">{m.id}</code>
                  </td>
                  <td>{m.name}</td>
                  <td className="muted-cell">{m.tactic}</td>
                  <td>
                    <span className="layer">{m.layer}</span>
                  </td>
                  <td>
                    {grad ? (
                      <span className="grad" title={`${grad.terrain} · ${grad.seeds} graines`}>
                        graduée {grad.proficiency.toFixed(2)}
                      </span>
                    ) : (
                      <span className="muted-cell">à explorer</span>
                    )}
                  </td>
                  <td>
                    {m.trainingGround ? (
                      <Link className="ground" href={`/runs/reference-${m.trainingGround}`}>
                        {m.trainingGround}
                      </Link>
                    ) : (
                      <span className="muted-cell">—</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      {snapshot.exploration.length > 0 && (
        <>
          <h2>Comment l&apos;armée découvre</h2>
          <p className="muted">
            Une seule boucle d&apos;exploration, trois proposeurs enfichables ; le même portail
            multi-graines décide. Les deux premiers sont déterministes — leur découverte est calculée
            ici ; l&apos;élite raisonne via un modèle local.
          </p>
          <div className="props">
            {snapshot.exploration.map((p) => (
              <div className="prop" key={p.id} data-proposer={p.id}>
                <div className="prop-head">
                  <span className="prop-tag">({p.id})</span>
                  <span className="prop-title">{p.title}</span>
                  {p.promoted === null ? (
                    <span className="prop-live">enfichable</span>
                  ) : p.promoted ? (
                    <span className="grad">promu</span>
                  ) : (
                    <span className="bad">refusé</span>
                  )}
                </div>
                <div className="muted-cell prop-goal">{p.goal}</div>
                {p.discovered ? (
                  <div className="prop-found">
                    <code className="mid">{p.discovered}</code>
                    <span className="muted-cell">
                      {" "}
                      · {p.tried} essai(s), {p.seeds} graines, moyenne {p.mean}
                    </span>
                  </div>
                ) : (
                  <div className="muted-cell prop-found">
                    {p.engine} — {p.note}
                  </div>
                )}
              </div>
            ))}
          </div>
        </>
      )}

      <h2>Les rangs et leurs compétences</h2>
      <p className="muted">
        Chaque rang maîtrise un socle ; l&apos;élite les maîtrise presque toutes et n&apos;est
        appelée que pour l&apos;assaut difficile.
      </p>
      <div className="ranks">
        {snapshot.roster.map((r) => (
          <div className="rank" key={r.rank} data-rank={r.rank}>
            <div className="rank-head">
              <span className="rank-name">{r.rank}</span>
              <span className="muted-cell">{r.masters.length} méthodes</span>
            </div>
            <div className="chips">
              {r.masters.map((id) => (
                <span className={isGraduated(snapshot, id) ? "chip chip-grad" : "chip"} key={id}>
                  {id}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>

      {snapshot.adversaryChain.length > 0 && (
        <>
          <h2>L&apos;adversaire adaptatif</h2>
          <p className="muted">
            L&apos;adversaire essaie du plus simple au plus complexe et réutilise ce qui précède :
            si une approche échoue, il passe à la suivante selon <em>la raison</em> de l&apos;échec
            (ADR-027).
          </p>
          <ol className="adv-chain">
            {snapshot.adversaryChain.map((s, i) => (
              <li key={s.step} data-step={s.step}>
                <div className="adv-step">
                  <span className="adv-rank">{i + 1}</span>
                  <span className="adv-name">{s.name}</span>
                  <span className="adv-tech">{s.technique}</span>
                </div>
                {s.escalatesWhen && (
                  <div className="adv-edge">
                    ↳ si {s.escalatesWhen} → <strong>escalade</strong>
                  </div>
                )}
              </li>
            ))}
          </ol>
          {snapshot.adversaryTail.length > 0 && (
            <div className="adv-tail">
              <span className="adv-tail-lead">Puis, quel que soit l&apos;accès obtenu —</span>
              <ol className="adv-tail-steps">
                {snapshot.adversaryTail.map((t) => (
                  <li key={t.technique} data-tail={t.technique}>
                    <span className="adv-name">{t.name}</span>
                    <span className="adv-tech">{t.technique}</span>
                  </li>
                ))}
              </ol>
            </div>
          )}
        </>
      )}

      <h2>
        Assaut sur {snapshot.assault.objective} — {snapshot.assault.objectiveName}
      </h2>
      <p className="muted">
        Chaque méthode est confiée au rang le plus bas qui la maîtrise ; l&apos;élite prend le reste.
      </p>
      <table className="runs">
        <thead>
          <tr>
            <th>Méthode</th>
            <th>Nom</th>
            <th>Confiée à</th>
          </tr>
        </thead>
        <tbody>
          {snapshot.assault.steps.map((s) => (
            <tr key={s.method} data-step={s.method}>
              <td>
                <code className="mid">{s.method}</code>
              </td>
              <td>{s.name}</td>
              <td>
                <span className="rank-name">{s.rank}</span>
                {s.escalated && <span className="esc"> escaladé</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className={snapshot.assault.covered ? "verdict ok" : "verdict bad"}>
        {snapshot.assault.covered
          ? "COUVERT : la chaîne est dans la compétence de l'armée"
          : "MANQUE : une compétence à découvrir et entraîner"}
      </p>

      {snapshot.campaign && (
        <div className="camp" data-campaign={snapshot.campaign.unit}>
          <h2>L&apos;auto-amélioration</h2>
          <p className="muted">
            Plutôt que seulement escalader, une unité <em>acquiert</em> ce qui lui manque : elle
            découvre la chaîne, le portail la valide, et elle s&apos;entraîne jusqu&apos;à combler
            l&apos;écart — découvrir, mesurer, apprendre.
          </p>
          <div className="camp-flow">
            <div className="camp-step">
              <span className="camp-label">
                {snapshot.campaign.unit} vise {snapshot.campaign.objective}
              </span>
              <div className="chips">
                {snapshot.campaign.gapsBefore.length > 0 ? (
                  snapshot.campaign.gapsBefore.map((id) => (
                    <span className="chip" key={id}>
                      {id}
                    </span>
                  ))
                ) : (
                  <span className="muted-cell">aucun écart</span>
                )}
              </div>
              <span className="camp-note muted-cell">écart de départ</span>
            </div>
            <span className="camp-arrow" aria-hidden="true">
              →
            </span>
            <div className="camp-step">
              <span className="camp-label">chaîne validée</span>
              <div className="camp-chain">
                <code className="mid">{snapshot.campaign.chain.join(" → ")}</code>
              </div>
              <span className="camp-note muted-cell">
                entraînée · source {snapshot.campaign.source}
              </span>
            </div>
            <span className="camp-arrow" aria-hidden="true">
              →
            </span>
            <div className="camp-step">
              <span className="camp-label">après</span>
              <div className="chips">
                {snapshot.campaign.gapsAfter.length > 0 ? (
                  snapshot.campaign.gapsAfter.map((id) => (
                    <span className="chip" key={id}>
                      {id}
                    </span>
                  ))
                ) : (
                  <span className="grad">écart comblé</span>
                )}
              </div>
              <span className="camp-note muted-cell">écart restant</span>
            </div>
          </div>
          <p className={snapshot.campaign.covered ? "verdict ok" : "verdict bad"}>
            {snapshot.campaign.covered
              ? `FERMÉ : ${snapshot.campaign.unit} peut désormais mener l'assaut sur ${snapshot.campaign.objective} seul`
              : "ÉCART : une compétence reste à acquérir"}
          </p>
        </div>
      )}

      {snapshot.defense.length > 0 && (
        <>
          <h2>Postures défensives</h2>
          <p className="muted">
            Le miroir côté défenseur : chaque posture que l&apos;armée tient, notée par la mesure
            réelle qu&apos;elle déplace sur un run défendu.
          </p>
          {defense.length === 0 ? (
            <p className="muted-cell">Aucune posture sur cette couche.</p>
          ) : (
          <table className="runs">
            <thead>
              <tr>
                <th>Posture</th>
                <th>Nom</th>
                <th>Couche</th>
                <th>Notée par</th>
                <th>Doctrine</th>
              </tr>
            </thead>
            <tbody>
              {defense.map((d) => (
                <tr key={d.id} data-posture={d.id}>
                  <td>
                    <span className="rank-name">{d.posture}</span>
                  </td>
                  <td>{d.name}</td>
                  <td>
                    <span className="layer">{d.layer}</span>
                  </td>
                  <td>
                    <code className="mid">{d.measure}</code>
                  </td>
                  <td className="muted-cell">{d.doctrine}</td>
                </tr>
              ))}
            </tbody>
          </table>
          )}

          {snapshot.defenseGrades.length > 0 && defense.length > 0 && (
            <>
              <h2>Proficiency démontrée par tier</h2>
              <p className="muted">
                Chaque tier de défense, noté sur ses runs capturés — une posture ne compte que là où
                sa mesure était éligible, et au pire cas sur les terrains qui l&apos;éprouvent : il
                faut la tenir partout, pas seulement sur le terrain facile. Ce pire cas est{" "}
                <strong>pondéré par la difficulté</strong> : une défaite sur un adversaire
                sophistiqué coûte moins qu&apos;une sur une recrue — mais une capacité{" "}
                <em>jamais démontrée</em> est une absence, pas une défaite pardonnée, et reste à
                zéro (en italique dans le tableau). Survolez une case pour voir le terrain décisif.
                La <strong>robustesse</strong> combine propreté (élimine les faux positifs) et
                couverture (postures maîtrisées sur l&apos;ensemble des postures de l&apos;armée) —
                leur moyenne harmonique, donc une défense ne peut pas briller en n&apos;étant que
                propre ou qu&apos;agressive, et seule une armée qui tient toutes ses postures sature
                la couverture.
              </p>
              <table className="runs">
                <thead>
                  <tr>
                    <th>Tier</th>
                    <th>Robustesse</th>
                    {defense.map((d) => (
                      <th key={d.id}>{d.posture}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {snapshot.defenseGrades.map((g) => (
                    <tr key={g.tier} data-tier={g.tier}>
                      <td>
                        <span className="rank-name">{g.tier}</span>
                      </td>
                      <td data-robustness={g.robustness.toFixed(2)}>
                        <span className={g.robustness >= 0.7 ? "robust-score grad" : "robust-score"}>
                          {g.robustness.toFixed(2)}
                        </span>
                        <span className="robust-axes">
                          propreté {g.cleanliness.toFixed(2)} · couverture {g.coverage.toFixed(2)}
                        </span>
                      </td>
                      {defense.map((d) => {
                        const v = g.scores[d.id];
                        if (v === undefined) {
                          return (
                            <td key={d.id} className="muted-cell" title="jamais rencontrée">
                              —
                            </td>
                          );
                        }
                        const w = g.worst[d.id];
                        const structural = w?.structural ?? false;
                        const title = structural
                          ? `absence — capacité jamais démontrée (vue sur ${w?.ground})`
                          : w
                            ? `pire terrain : ${w.ground}${w.level ? ` (${w.level})` : ""}`
                            : undefined;
                        const cls = [v >= 0.7 ? "grad" : "muted-cell", structural ? "gap" : ""]
                          .filter(Boolean)
                          .join(" ");
                        return (
                          <td key={d.id} className={cls} title={title}>
                            {v.toFixed(2)}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </>
      )}
    </div>
  );
}
