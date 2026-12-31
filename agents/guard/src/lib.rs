//! A guard enforces the defender's isolation order on the machine it protects.
//!
//! The defender decides whom to cut off and writes the order to a control file
//! (`{"sources": [ip...], "hosts": [name...]}`); the guard reads that order and
//! reconciles the host's packet filter to it, so a dropped source never reaches the
//! real service. The guard decides nothing of its own — it reads only the order.
//!
//! What the guard enforces depends on which machine it protects. On the treasure it
//! drops inbound from each isolated source (ARM-7). On a machine the order *names* — a
//! compromised foothold — it quarantines that machine, cutting it off in both directions
//! so the attacker resident there can reach nothing (ARM-9, eviction). The same binary
//! does both; `GUARD_HOST` tells it which machine it is.
//!
//! Everything here but the apply step and the loop is pure, so the drop-set and the
//! rendered ruleset are unit-tested without root and without a container.

use std::collections::BTreeSet;
use std::fs;
use std::io::{ErrorKind, Write};
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::thread;
use std::time::Duration;

use anyhow::{bail, Context, Result};
use serde::Deserialize;

/// Our own nftables table. A fixed internal identifier, not configuration: the guard
/// owns this table alone and rewrites it whole on every change, so it never disturbs
/// rules anyone else may keep in the same namespace.
const TABLE: &str = "armee_guard";

/// An isolation order, as the defender writes it. Missing keys mean "none".
#[derive(Debug, Default, Clone, PartialEq, Eq, Deserialize)]
pub struct Order {
    #[serde(default)]
    pub sources: Vec<String>,
    #[serde(default)]
    pub hosts: Vec<String>,
}

impl Order {
    /// Parse an order from the control file's text. Empty text means an empty order.
    pub fn parse(text: &str) -> Result<Order> {
        if text.trim().is_empty() {
            return Ok(Order::default());
        }
        serde_json::from_str(text).context("the isolation order is not valid JSON")
    }

    /// Both orders together: the defender's reflexes and the général's command (ADR-031).
    /// Sorted and de-duplicated, so the same union always renders the same ruleset.
    pub fn union(&self, other: &Order) -> Order {
        let merge = |a: &[String], b: &[String]| -> Vec<String> {
            let set: BTreeSet<&String> = a.iter().chain(b).collect();
            set.into_iter().cloned().collect()
        };
        Order {
            sources: merge(&self.sources, &other.sources),
            hosts: merge(&self.hosts, &other.hosts),
        }
    }
}

/// What the guard must make the packet filter do for the host it protects.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Enforcement {
    /// Nothing is isolated that concerns this host: allow all.
    AllowAll,
    /// Drop inbound traffic from these sources (sorted, de-duplicated).
    DropSources(Vec<String>),
    /// This host is itself isolated: cut it off entirely — drop everything in and out but
    /// loopback. Dropping egress as well as ingress is what *evicts* a compromised foothold
    /// (ARM-9): the attacker resident on this host can no longer reach the treasure, a
    /// decoy, or anywhere else, not merely be refused when reaching this host.
    Quarantine,
}

/// Decide what to enforce for `host`, given an order. Pure.
///
/// If the protected host is itself named in the order, it is quarantined (cut off
/// entirely); otherwise the guard drops inbound from each isolated source.
pub fn enforcement_for(order: &Order, host: &str) -> Enforcement {
    if order.hosts.iter().any(|h| h == host) {
        return Enforcement::Quarantine;
    }
    let sources: BTreeSet<&str> = order.sources.iter().map(String::as_str).collect();
    if sources.is_empty() {
        Enforcement::AllowAll
    } else {
        Enforcement::DropSources(sources.into_iter().map(str::to_owned).collect())
    }
}

/// Render one `filter` chain on `hook` with the given rule lines (already indented).
/// An empty body leaves an inert chain (policy accept, no rule).
fn chain(hook: &str, rules: &str) -> String {
    format!(
        "\x20   chain {hook} {{\n\
         \x20       type filter hook {hook} priority -300; policy accept;\n\
         {rules}\
         \x20   }}\n"
    )
}

/// Render the complete nftables ruleset for an enforcement. Pure.
///
/// The script is idempotent and atomic: `add` then `flush` guarantees our table
/// exists and is empty whatever was there before, then the block re-adds the chains
/// and the drops. A low hook priority runs it before anything else in the namespace.
/// Ingress-only enforcements (allow, drop-sources) render the `input` chain alone, so
/// their output is byte-for-byte what the treasure shield has always applied; a
/// quarantine adds an `output` chain so the host is severed in both directions.
pub fn render_ruleset(enforcement: &Enforcement) -> String {
    let chains = match enforcement {
        Enforcement::AllowAll => chain("input", ""),
        Enforcement::DropSources(sources) => {
            let set = sources.join(", ");
            chain("input", &format!("        ip saddr {{ {set} }} drop\n"))
        }
        Enforcement::Quarantine => {
            chain("input", "        iif \"lo\" accept\n        drop\n")
                + &chain("output", "        oif \"lo\" accept\n        drop\n")
        }
    };
    format!(
        "add table inet {TABLE}\n\
         flush table inet {TABLE}\n\
         table inet {TABLE} {{\n\
         {chains}\
         }}\n"
    )
}

/// Applies a rendered ruleset. Abstracted so the loop can be tested without the kernel.
pub trait Applier {
    fn apply(&self, ruleset: &str) -> Result<()>;
}

/// Applies the ruleset with the real `nft` binary (`nft -f -`).
pub struct NftApplier;

impl Applier for NftApplier {
    fn apply(&self, ruleset: &str) -> Result<()> {
        let mut child = Command::new("nft")
            .arg("-f")
            .arg("-")
            .stdin(Stdio::piped())
            .spawn()
            .context("failed to run nft (is nftables installed and NET_ADMIN granted?)")?;
        child
            .stdin
            .take()
            .context("nft stdin was not captured")?
            .write_all(ruleset.as_bytes())
            .context("failed to send the ruleset to nft")?;
        let status = child.wait().context("failed to wait for nft")?;
        if !status.success() {
            bail!("nft exited with {status}");
        }
        Ok(())
    }
}

/// The guard's configuration, all from the environment so nothing is hardcoded.
#[derive(Debug, Clone)]
pub struct Config {
    pub control_file: PathBuf,
    /// The général's command order (ADR-031), enforced together with the defender's. Optional:
    /// a guard with no général keeps enforcing the reflexes alone.
    pub command_file: Option<PathBuf>,
    /// Where the guard reports each général's order it has enforced (ARM-87), one JSON line per
    /// order. Optional: without it the guard enforces and stays silent.
    pub events_file: Option<PathBuf>,
    pub host: String,
    pub poll: Duration,
}

impl Config {
    pub fn from_env() -> Result<Config> {
        Ok(Config {
            control_file: PathBuf::from(require("GUARD_CONTROL_FILE")?),
            command_file: std::env::var("GUARD_COMMAND_FILE").ok().map(PathBuf::from),
            events_file: std::env::var("GUARD_EVENTS_FILE").ok().map(PathBuf::from),
            host: require("GUARD_HOST")?,
            poll: Duration::from_secs_f64(
                require("GUARD_POLL_S")?
                    .parse()
                    .context("GUARD_POLL_S must be a number of seconds")?,
            ),
        })
    }
}

fn require(key: &str) -> Result<String> {
    std::env::var(key).with_context(|| format!("required environment variable {key} is not set"))
}

/// Read the order from the control file. A missing or empty file is an empty order;
/// a present but unparseable file is an error the caller logs without changing state.
pub fn read_order(path: &std::path::Path) -> Result<Order> {
    match fs::read_to_string(path) {
        Ok(text) => Order::parse(&text),
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(Order::default()),
        Err(e) => Err(e).context("failed to read the control file"),
    }
}

/// Reconcile once: read the order, compute the ruleset, and apply it only when it
/// changed since last time. Returns the ruleset now in force, for the next comparison.
pub fn reconcile_once(
    cfg: &Config,
    applier: &dyn Applier,
    last: Option<&str>,
) -> Result<Option<String>> {
    let mut order = read_order(&cfg.control_file)?;
    if let Some(command) = &cfg.command_file {
        order = order.union(&read_order(command)?);
    }
    let ruleset = render_ruleset(&enforcement_for(&order, &cfg.host));
    if last == Some(ruleset.as_str()) {
        return Ok(None);
    }
    applier.apply(&ruleset)?;
    Ok(Some(ruleset))
}

/// The stamp the général put on its order (`issued_at`, seconds since the epoch), if any.
pub fn read_issued_at(path: &std::path::Path) -> Result<Option<f64>> {
    #[derive(Deserialize)]
    struct Stamp {
        issued_at: Option<f64>,
    }
    match fs::read_to_string(path) {
        Ok(text) if !text.trim().is_empty() => Ok(serde_json::from_str::<Stamp>(&text)
            .context("the command order is not valid JSON")?
            .issued_at),
        Ok(_) => Ok(None),
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(None),
        Err(e) => Err(e).context("failed to read the command file"),
    }
}

/// One `order_enforced` event: this host enforced the général's order issued at `issued_at`, at
/// `enforced_at`. `reaction_s` is the reactivity the bench grades (ARM-87). Pure.
pub fn enforced_event(host: &str, issued_at: f64, enforced_at: f64) -> String {
    serde_json::json!({
        "type": "order_enforced",
        "host": host,
        "issued_at": issued_at,
        "enforced_at": enforced_at,
        "reaction_s": ((enforced_at - issued_at) * 1000.0).round() / 1000.0,
    })
    .to_string()
}

/// After a reconcile, report the général's order once it is in force. `stamp` is the order's
/// `issued_at` as read *before* that reconcile, so a newer order written meanwhile is never
/// reported as enforced. Appends one `order_enforced` line for a stamp not yet reported; returns
/// the last stamp reported, for the next call.
pub fn report_enforced(
    cfg: &Config,
    stamp: Option<f64>,
    last: Option<f64>,
    now: f64,
) -> Result<Option<f64>> {
    let (Some(events), Some(issued_at)) = (&cfg.events_file, stamp) else {
        return Ok(last);
    };
    if last == Some(issued_at) {
        return Ok(last);
    }
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(events)
        .context("failed to open the events file")?;
    writeln!(file, "{}", enforced_event(&cfg.host, issued_at, now))
        .context("failed to write the events file")?;
    Ok(Some(issued_at))
}

fn epoch_seconds() -> f64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or_default()
}

/// Run the reconcile loop forever: apply an empty baseline, then poll the control
/// file and re-apply whenever the order changes. A transient read error is logged and
/// the current rules are left in place.
pub fn run(cfg: &Config, applier: &dyn Applier) -> Result<()> {
    eprintln!(
        "guard: protecting {host}, watching {file}{command}",
        host = cfg.host,
        file = cfg.control_file.display(),
        command = cfg
            .command_file
            .as_ref()
            .map(|c| format!(" and {}", c.display()))
            .unwrap_or_default()
    );
    let mut current: Option<String> = None;
    let mut reported: Option<f64> = None;
    loop {
        // Read the général's stamp first: what is reported below is what this reconcile saw.
        let stamp = match &cfg.command_file {
            Some(command) => read_issued_at(command).unwrap_or_default(),
            None => None,
        };
        match reconcile_once(cfg, applier, current.as_deref()) {
            Ok(applied) => {
                if let Some(ruleset) = applied {
                    eprintln!("guard: isolation order changed; packet filter reconciled");
                    current = Some(ruleset);
                }
                // The rules now in force include the général's latest order: report it once.
                match report_enforced(cfg, stamp, reported, epoch_seconds()) {
                    Ok(last) => reported = last,
                    Err(e) => eprintln!("guard: could not report the enforced order: {e:#}"),
                }
            }
            Err(e) => eprintln!("guard: skipping this tick: {e:#}"),
        }
        thread::sleep(cfg.poll);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn empty_text_is_an_empty_order() {
        assert_eq!(Order::parse("").unwrap(), Order::default());
        assert_eq!(Order::parse("  \n").unwrap(), Order::default());
    }

    #[test]
    fn parses_the_defenders_order_shape() {
        let o = Order::parse(r#"{"sources":["10.66.3.22"],"hosts":["ws2"]}"#).unwrap();
        assert_eq!(o.sources, vec!["10.66.3.22"]);
        assert_eq!(o.hosts, vec!["ws2"]);
    }

    #[test]
    fn missing_keys_default_to_empty() {
        let o = Order::parse("{}").unwrap();
        assert!(o.sources.is_empty() && o.hosts.is_empty());
        let o = Order::parse(r#"{"sources":["1.2.3.4"]}"#).unwrap();
        assert_eq!(o.sources, vec!["1.2.3.4"]);
        assert!(o.hosts.is_empty());
    }

    #[test]
    fn invalid_json_is_an_error() {
        assert!(Order::parse("not json").is_err());
    }

    #[test]
    fn no_order_allows_all() {
        assert_eq!(
            enforcement_for(&Order::default(), "db"),
            Enforcement::AllowAll
        );
    }

    #[test]
    fn an_isolated_source_is_dropped() {
        let order = Order {
            sources: vec!["10.66.3.22".into()],
            hosts: vec!["ws2".into()],
        };
        // The guard protects db: ws2 is not db, so db drops the source, not itself.
        assert_eq!(
            enforcement_for(&order, "db"),
            Enforcement::DropSources(vec!["10.66.3.22".into()])
        );
    }

    #[test]
    fn sources_are_sorted_and_deduplicated() {
        let order = Order {
            sources: vec!["10.0.0.9".into(), "10.0.0.1".into(), "10.0.0.9".into()],
            hosts: vec![],
        };
        assert_eq!(
            enforcement_for(&order, "db"),
            Enforcement::DropSources(vec!["10.0.0.1".into(), "10.0.0.9".into()])
        );
    }

    #[test]
    fn the_protected_host_being_isolated_quarantines_it() {
        let order = Order {
            sources: vec!["10.66.3.22".into()],
            hosts: vec!["db".into()],
        };
        assert_eq!(enforcement_for(&order, "db"), Enforcement::Quarantine);
    }

    #[test]
    fn allow_all_renders_an_inert_table() {
        let r = render_ruleset(&Enforcement::AllowAll);
        assert!(r.contains("add table inet armee_guard"));
        assert!(r.contains("flush table inet armee_guard"));
        assert!(r.contains("policy accept;"));
        assert!(!r.contains("drop"));
    }

    #[test]
    fn dropping_sources_renders_a_saddr_set() {
        let r = render_ruleset(&Enforcement::DropSources(vec![
            "10.66.3.22".into(),
            "10.66.2.66".into(),
        ]));
        assert!(r.contains("ip saddr { 10.66.3.22, 10.66.2.66 } drop"));
        assert!(r.contains("flush table inet armee_guard"));
    }

    #[test]
    fn quarantine_keeps_loopback_and_drops_the_rest() {
        let r = render_ruleset(&Enforcement::Quarantine);
        assert!(r.contains("iif \"lo\" accept"));
        assert!(r.contains("\n        drop\n"));
    }

    #[test]
    fn quarantine_cuts_both_directions_to_evict_a_foothold() {
        // Eviction (ARM-9): a named host is severed at its own interface, in and out.
        let r = render_ruleset(&Enforcement::Quarantine);
        assert!(r.contains("hook input"), "ingress is filtered");
        assert!(r.contains("hook output"), "egress is filtered too");
        assert!(r.contains("iif \"lo\" accept") && r.contains("oif \"lo\" accept"));
        // Each direction drops everything but loopback: exactly two blanket drops.
        assert_eq!(r.matches("\n        drop\n").count(), 2);
    }

    #[test]
    fn ingress_only_enforcements_render_the_input_chain_alone() {
        // Allow and drop-sources are unchanged by eviction: no output chain, so the
        // treasure shield applies exactly the ruleset it always has.
        for e in [
            Enforcement::AllowAll,
            Enforcement::DropSources(vec!["10.66.3.22".into()]),
        ] {
            assert!(!render_ruleset(&e).contains("hook output"));
        }
    }

    struct Recorder {
        applied: std::cell::RefCell<Vec<String>>,
    }
    impl Applier for Recorder {
        fn apply(&self, ruleset: &str) -> Result<()> {
            self.applied.borrow_mut().push(ruleset.to_string());
            Ok(())
        }
    }

    #[test]
    fn reconcile_applies_once_and_skips_when_unchanged() {
        let dir = std::env::temp_dir().join(format!("guard-test-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("isolated.json");
        std::fs::write(&file, r#"{"sources":["10.66.3.22"],"hosts":["ws2"]}"#).unwrap();
        let cfg = Config {
            control_file: file.clone(),
            command_file: None,
            events_file: None,
            host: "db".into(),
            poll: Duration::from_millis(1),
        };
        let rec = Recorder {
            applied: std::cell::RefCell::new(vec![]),
        };

        let first = reconcile_once(&cfg, &rec, None).unwrap();
        assert!(first.is_some(), "the first reconcile applies");
        assert_eq!(rec.applied.borrow().len(), 1);
        assert!(rec.applied.borrow()[0].contains("ip saddr { 10.66.3.22 } drop"));

        // Nothing changed: the second reconcile applies nothing.
        let second = reconcile_once(&cfg, &rec, first.as_deref()).unwrap();
        assert!(second.is_none());
        assert_eq!(rec.applied.borrow().len(), 1);

        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn the_command_order_adds_to_the_defenders() {
        let reflex = Order::parse(r#"{"sources":["10.66.1.66"]}"#).unwrap();
        let command =
            Order::parse(r#"{"sources":["10.66.2.22","10.66.1.66"],"hosts":["ws2"]}"#).unwrap();
        let both = reflex.union(&command);
        assert_eq!(both.sources, vec!["10.66.1.66", "10.66.2.22"]);
        assert_eq!(both.hosts, vec!["ws2"]);
    }

    #[test]
    fn reconcile_enforces_the_generals_command_file_too() {
        let dir = std::env::temp_dir().join(format!("guard-cmd-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let control = dir.join("isolated.json");
        let command = dir.join("command.json");
        std::fs::write(&command, r#"{"sources":["10.66.3.22"],"hosts":["ws2"]}"#).unwrap();
        let cfg = Config {
            control_file: control,
            command_file: Some(command),
            events_file: None,
            host: "db".into(),
            poll: Duration::from_millis(1),
        };
        let rec = Recorder {
            applied: std::cell::RefCell::new(vec![]),
        };
        reconcile_once(&cfg, &rec, None).unwrap();
        assert!(rec.applied.borrow()[0].contains("ip saddr { 10.66.3.22 } drop"));
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn an_enforced_order_is_reported_with_its_reaction_time() {
        let line = enforced_event("db", 100.0, 100.25);
        let v: serde_json::Value = serde_json::from_str(&line).unwrap();
        assert_eq!(v["type"], "order_enforced");
        assert_eq!(v["host"], "db");
        assert_eq!(v["issued_at"], 100.0);
        assert_eq!(v["enforced_at"], 100.25);
        assert_eq!(v["reaction_s"], 0.25);
    }

    #[test]
    fn each_new_order_is_reported_once() {
        let dir = std::env::temp_dir().join(format!("guard-report-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let command = dir.join("command.json");
        let events = dir.join("guard-db.jsonl");
        let cfg = Config {
            control_file: dir.join("isolated.json"),
            command_file: Some(command.clone()),
            events_file: Some(events.clone()),
            host: "db".into(),
            poll: Duration::from_millis(1),
        };

        // No order from the général yet: nothing to report.
        let stamp = read_issued_at(&command).unwrap();
        assert_eq!(report_enforced(&cfg, stamp, None, 50.0).unwrap(), None);

        std::fs::write(
            &command,
            r#"{"sources":["10.66.2.22"],"hosts":["ws2"],"issued_at":100.0}"#,
        )
        .unwrap();
        let stamp = read_issued_at(&command).unwrap();
        assert_eq!(stamp, Some(100.0));
        let last = report_enforced(&cfg, stamp, None, 100.5).unwrap();
        assert_eq!(last, Some(100.0));
        // The same order again: already reported.
        assert_eq!(report_enforced(&cfg, stamp, last, 101.0).unwrap(), last);

        let text = std::fs::read_to_string(&events).unwrap();
        assert_eq!(text.lines().count(), 1);
        assert!(text.contains(r#""reaction_s":0.5"#));
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn a_missing_control_file_is_an_empty_order() {
        let order = read_order(std::path::Path::new("/no/such/guard/control.json")).unwrap();
        assert_eq!(order, Order::default());
    }
}
