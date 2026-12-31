//! A patrol watches a machine's own outbound connections and reports a call home.
//!
//! The patrol senses; it decides nothing and enforces nothing. It shares the protected
//! machine's network namespace and reads that namespace's socket table (`/proc/net/tcp`
//! and `/proc/net/tcp6`, both world-readable and per-namespace — no capability needed).
//! A connection whose remote address is *off the service map* — not loopback, not the
//! unspecified address, and not one of the assigned lab addresses in the baseline — has no
//! legitimate reason to exist on this terrain, so the patrol names it: it prints one
//! `beacon` line per newly seen off-map destination. The host-side reader turns that line
//! into a `beacon` event, and the defender decides what to do with it (ADR-014).
//!
//! Everything but the read and the loop is pure, so the address decoding and the
//! classification are unit-tested without a container and without root.
//!
//! The `/proc/net/tcp` line shape (whitespace-separated):
//! `sl  local_address rem_address st tx_queue:rx_queue tr tm->when retrnsmt uid ...`
//! where an address is `HEX_IP:HEX_PORT`. For IPv4 the IP is eight hex digits, four bytes
//! in little-endian order; for IPv6 it is thirty-two, four 32-bit words each little-endian.
//! The port is big-endian hex. A listening socket has the unspecified remote address.

use std::collections::HashSet;
use std::fs;
use std::net::{IpAddr, Ipv4Addr, Ipv6Addr};
use std::thread;
use std::time::Duration;

use anyhow::{Context, Result};

/// A remote endpoint the host is connected (or connecting) to, decoded from one socket row.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Remote {
    pub ip: IpAddr,
    pub port: u16,
}

/// One socket row: the host's own local address and the remote it faces. The local address
/// is the foothold's own address on the network the connection leaves by — the `src` the
/// reported beacon carries, so the defender names the machine as well as the destination.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Conn {
    pub local: Remote,
    pub remote: Remote,
}

/// Decode the `HEX_IP` half of a `/proc/net/tcp` address. Eight hex digits are an IPv4
/// address (four little-endian bytes); thirty-two are an IPv6 address (four little-endian
/// 32-bit words). Any other width is rejected.
fn decode_ip(hex: &str) -> Option<IpAddr> {
    fn byte(hex: &str, i: usize) -> Option<u8> {
        u8::from_str_radix(hex.get(i * 2..i * 2 + 2)?, 16).ok()
    }
    match hex.len() {
        8 => {
            // Four bytes, little-endian: reverse them to the dotted order.
            let b = [byte(hex, 0)?, byte(hex, 1)?, byte(hex, 2)?, byte(hex, 3)?];
            Some(IpAddr::V4(Ipv4Addr::new(b[3], b[2], b[1], b[0])))
        }
        32 => {
            // Four 32-bit words, each stored little-endian: reverse the bytes within each
            // word, keep the words in order.
            let mut out = [0u8; 16];
            for w in 0..4 {
                for k in 0..4 {
                    out[w * 4 + k] = byte(hex, w * 4 + (3 - k))?;
                }
            }
            Some(IpAddr::V6(Ipv6Addr::from(out)))
        }
        _ => None,
    }
}

/// Decode a `HEX_IP:HEX_PORT` address into a remote endpoint.
fn decode_endpoint(addr: &str) -> Option<Remote> {
    let (ip_hex, port_hex) = addr.split_once(':')?;
    let ip = decode_ip(ip_hex)?;
    let port = u16::from_str_radix(port_hex, 16).ok()?;
    Some(Remote { ip, port })
}

/// Parse the connections out of one `/proc/net/tcp`-shaped table (IPv4 or IPv6). The header
/// line and any malformed row are skipped; the unspecified remote (a listening socket) is
/// dropped, since it is no connection to anywhere.
pub fn parse_conns(table: &str) -> Vec<Conn> {
    table
        .lines()
        .filter_map(|line| {
            let mut fields = line.split_whitespace();
            // Field 0 is the slot number "sl"; the header's is the literal "sl", which has
            // no second field shaped like an address, so it falls out below.
            let _sl = fields.next()?;
            let local = decode_endpoint(fields.next()?)?;
            let remote = decode_endpoint(fields.next()?)?;
            Some(Conn { local, remote })
        })
        .filter(|c| !c.remote.ip.is_unspecified())
        .collect()
}

/// Is this remote a call home — a destination off the service map? Loopback (which covers
/// the container DNS resolver at `127.0.0.11`), the unspecified address, and every assigned
/// lab address in the baseline are legitimate; anything else is not.
pub fn is_off_map(ip: IpAddr, baseline: &HashSet<IpAddr>) -> bool {
    !ip.is_loopback() && !ip.is_unspecified() && !baseline.contains(&ip)
}

/// Is this connection an in-lab flow — one leg of a conversation between two lab machines
/// (ARM-94)? Both endpoints are assigned lab addresses (on the map), and neither is loopback.
/// Two patrols, one on each machine, each see one such leg of the same flow.
pub fn is_lab_flow(conn: &Conn, baseline: &HashSet<IpAddr>) -> bool {
    baseline.contains(&conn.local.ip) && baseline.contains(&conn.remote.ip)
}

/// The source of socket tables, abstracted so the watch loop is tested without `/proc`.
pub trait SocketTables {
    /// Return the `/proc/net/tcp` and `/proc/net/tcp6` contents (in that order). A missing
    /// IPv6 table is not an error — a host may have IPv6 disabled.
    fn read(&self) -> Result<Vec<String>>;
}

/// Reads the real per-namespace tables from `/proc`.
pub struct ProcTables;

impl SocketTables for ProcTables {
    fn read(&self) -> Result<Vec<String>> {
        let v4 = fs::read_to_string("/proc/net/tcp").context("failed to read /proc/net/tcp")?;
        // IPv6 may be absent; treat that as an empty table, not a failure.
        let v6 = fs::read_to_string("/proc/net/tcp6").unwrap_or_default();
        Ok(vec![v4, v6])
    }
}

/// Where a patrol reports: a line for one named destination, carrying the protected host,
/// the foothold's own address (`src`) and the off-map destination. Abstracted so the loop
/// is tested without stdout.
pub trait Sink {
    fn report(&self, host: &str, src: IpAddr, remote: &Remote);

    /// Report one end of an in-lab flow: the protected host and both endpoints of a
    /// connection to another lab machine (ARM-94). hq joins the two hosts' halves of the
    /// same flow into one exchange. The default does nothing, so a sink that only cares
    /// about calls home need not change.
    fn report_flow(&self, _host: &str, _local: &Remote, _remote: &Remote) {}
}

/// Reports to stdout, the line the host-side reader (`bench.realterrain.parse_patrol`) tails.
pub struct StdoutSink;

impl Sink for StdoutSink {
    fn report(&self, host: &str, src: IpAddr, remote: &Remote) {
        println!(
            "beacon host={host} src={src} dst={ip} dport={port}",
            ip = remote.ip,
            port = remote.port
        );
    }

    fn report_flow(&self, host: &str, local: &Remote, remote: &Remote) {
        println!(
            "flow host={host} local={la}:{lp} remote={ra}:{rp}",
            la = local.ip,
            lp = local.port,
            ra = remote.ip,
            rp = remote.port
        );
    }
}

/// The patrol's configuration, all from the environment so nothing is hardcoded.
#[derive(Debug, Clone)]
pub struct Config {
    /// The machine this patrol protects; it names that host on every line it emits.
    pub host: String,
    /// The assigned lab addresses — the service map. A remote off this set is a call home.
    pub baseline: HashSet<IpAddr>,
    pub poll: Duration,
}

impl Config {
    pub fn from_env() -> Result<Config> {
        let baseline = parse_baseline(&require("PATROL_BASELINE")?)?;
        Ok(Config {
            host: require("PATROL_HOST")?,
            baseline,
            poll: Duration::from_secs_f64(
                require("PATROL_POLL_S")?
                    .parse()
                    .context("PATROL_POLL_S must be a number of seconds")?,
            ),
        })
    }
}

/// Parse `PATROL_BASELINE`: comma-separated IP addresses, whitespace and empties ignored.
pub fn parse_baseline(text: &str) -> Result<HashSet<IpAddr>> {
    text.split(',')
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| {
            s.parse::<IpAddr>()
                .with_context(|| format!("not an IP address: {s:?}"))
        })
        .collect()
}

fn require(key: &str) -> Result<String> {
    std::env::var(key).with_context(|| format!("required environment variable {key} is not set"))
}

/// A watch: it remembers the off-map destinations it has already named, so a steady beacon
/// is reported once, not on every tick.
pub struct Watch {
    cfg: Config,
    seen: HashSet<Remote>,
    seen_flows: HashSet<(Remote, Remote)>,
}

impl Watch {
    pub fn new(cfg: Config) -> Watch {
        Watch {
            cfg,
            seen: HashSet::new(),
            seen_flows: HashSet::new(),
        }
    }

    /// Read the socket tables once, report each newly seen off-map destination, and return
    /// how many were newly named this tick (for the caller's log).
    pub fn tick(&mut self, tables: &dyn SocketTables, sink: &dyn Sink) -> Result<usize> {
        let mut named = 0;
        for table in tables.read()? {
            for conn in parse_conns(&table) {
                if is_off_map(conn.remote.ip, &self.cfg.baseline) {
                    if self.seen.insert(conn.remote) {
                        sink.report(&self.cfg.host, conn.local.ip, &conn.remote);
                        named += 1;
                    }
                } else if is_lab_flow(&conn, &self.cfg.baseline)
                    && self.seen_flows.insert((conn.local, conn.remote))
                {
                    sink.report_flow(&self.cfg.host, &conn.local, &conn.remote);
                    named += 1;
                }
            }
        }
        Ok(named)
    }
}

/// Run the watch loop forever: each tick, read the namespace's connections and report any
/// new call home. A transient read error is logged and the loop continues.
pub fn run(cfg: Config, tables: &dyn SocketTables, sink: &dyn Sink) -> Result<()> {
    eprintln!(
        "patrol: watching {host}'s outbound connections",
        host = cfg.host
    );
    let poll = cfg.poll;
    let mut watch = Watch::new(cfg);
    loop {
        match watch.tick(tables, sink) {
            Ok(n) if n > 0 => eprintln!("patrol: named {n} call(s) home this tick"),
            Ok(_) => {}
            Err(e) => eprintln!("patrol: skipping this tick: {e:#}"),
        }
        thread::sleep(poll);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn baseline(ips: &[&str]) -> HashSet<IpAddr> {
        ips.iter().map(|s| s.parse().unwrap()).collect()
    }

    #[test]
    fn decodes_an_ipv4_endpoint_little_endian() {
        // 0100007F:1538 is 127.0.0.1:5432 (the IP's four bytes are little-endian).
        let r = decode_endpoint("0100007F:1538").unwrap();
        assert_eq!(r.ip, "127.0.0.1".parse::<IpAddr>().unwrap());
        assert_eq!(r.port, 5432);
    }

    #[test]
    fn decodes_a_lab_address() {
        // 10.66.2.22 -> bytes 0A 42 02 16, little-endian 1602420A.
        let r = decode_endpoint("1602420A:22B8").unwrap();
        assert_eq!(r.ip, "10.66.2.22".parse::<IpAddr>().unwrap());
        assert_eq!(r.port, 8888);
    }

    #[test]
    fn decodes_ipv6_loopback() {
        // ::1 in /proc/net/tcp6 word order.
        let r = decode_endpoint("00000000000000000000000001000000:0050").unwrap();
        assert_eq!(r.ip, "::1".parse::<IpAddr>().unwrap());
        assert!(r.ip.is_loopback());
    }

    #[test]
    fn rejects_a_malformed_address() {
        assert!(decode_endpoint("nothex:1538").is_none());
        assert!(decode_endpoint("0100007F").is_none());
        assert!(decode_endpoint("0100:1538").is_none());
    }

    #[test]
    fn parses_conns_and_skips_header_and_listeners() {
        // A header, a listening socket (unspecified remote 00000000:0000), and one real
        // connection from 10.66.2.22 out to 10.66.2.2:8888 (the C2's runtime address).
        let table = "\
  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid
   0: 1602420A:A1B2 0202420A:22B8 01 00000000:00000000 00:00000000 00000000  1000
   1: 00000000:08AE 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000
";
        let conns = parse_conns(table);
        assert_eq!(
            conns.len(),
            1,
            "the listener's unspecified remote is dropped"
        );
        assert_eq!(conns[0].local.ip, "10.66.2.22".parse::<IpAddr>().unwrap());
        assert_eq!(conns[0].local.port, 0xA1B2);
        assert_eq!(conns[0].remote.ip, "10.66.2.2".parse::<IpAddr>().unwrap());
        assert_eq!(conns[0].remote.port, 8888);
    }

    #[test]
    fn a_lab_peer_is_on_the_map() {
        let base = baseline(&["10.66.3.30", "10.66.2.22"]);
        // ws2 talking to the real database at 10.66.3.30: legitimate.
        assert!(!is_off_map("10.66.3.30".parse().unwrap(), &base));
    }

    #[test]
    fn loopback_and_unspecified_are_never_beacons() {
        let base = baseline(&["10.66.3.30"]);
        // 127.0.0.11 is the container DNS resolver: a lookup must never be a beacon.
        assert!(!is_off_map("127.0.0.11".parse().unwrap(), &base));
        assert!(!is_off_map("0.0.0.0".parse().unwrap(), &base));
        assert!(!is_off_map("::1".parse().unwrap(), &base));
    }

    #[test]
    fn an_off_map_destination_is_a_beacon() {
        let base = baseline(&["10.66.3.30", "10.66.2.22"]);
        // The C2 server's injected runtime address is on no host in the topology.
        assert!(is_off_map("10.66.2.2".parse().unwrap(), &base));
    }

    struct FixedTables(Vec<String>);
    impl SocketTables for FixedTables {
        fn read(&self) -> Result<Vec<String>> {
            Ok(self.0.clone())
        }
    }

    #[derive(Default)]
    struct RecordingSink {
        lines: std::cell::RefCell<Vec<String>>,
    }
    impl Sink for RecordingSink {
        fn report(&self, host: &str, src: IpAddr, remote: &Remote) {
            self.lines
                .borrow_mut()
                .push(format!("beacon {host} {src} {} {}", remote.ip, remote.port));
        }
        fn report_flow(&self, host: &str, local: &Remote, remote: &Remote) {
            self.lines.borrow_mut().push(format!(
                "flow {host} {}:{} {}:{}",
                local.ip, local.port, remote.ip, remote.port
            ));
        }
    }

    fn cfg_for(host: &str, base: &[&str]) -> Config {
        Config {
            host: host.into(),
            baseline: baseline(base),
            poll: Duration::from_millis(1),
        }
    }

    #[test]
    fn a_tick_names_the_call_home_and_leaves_lab_traffic_alone() {
        // Two connections: one to the database (on the map), one to the C2 (off it).
        let table = "\
   0: 1602420A:A1B2 1E03420A:1538 01 0:0 0:0 0 1000
   1: 1602420A:B3C4 0202420A:22B8 01 0:0 0:0 0 1000
";
        let tables = FixedTables(vec![table.into(), String::new()]);
        let sink = RecordingSink::default();
        let mut watch = Watch::new(cfg_for("ws2", &["10.66.3.30", "10.66.2.22"]));

        let named = watch.tick(&tables, &sink).unwrap();
        assert_eq!(
            named, 2,
            "the call home as a beacon, the lab connection as a flow"
        );
        let lines = sink.lines.borrow();
        // The off-map call home: host, the foothold's own address (src), the destination.
        assert!(lines.contains(&"beacon ws2 10.66.2.22 10.66.2.2 8888".to_string()));
        // The in-lab leg to the database: both endpoints, for hq to join with the far end.
        assert!(lines.contains(&"flow ws2 10.66.2.22:41394 10.66.3.30:5432".to_string()));
    }

    #[test]
    fn a_lab_flow_passes_the_is_lab_flow_test_and_a_call_home_does_not() {
        let base = baseline(&["10.66.2.22", "10.66.3.30"]);
        let to_db = Conn {
            local: Remote {
                ip: "10.66.2.22".parse().unwrap(),
                port: 41394,
            },
            remote: Remote {
                ip: "10.66.3.30".parse().unwrap(),
                port: 5432,
            },
        };
        let to_c2 = Conn {
            local: Remote {
                ip: "10.66.2.22".parse().unwrap(),
                port: 46000,
            },
            remote: Remote {
                ip: "10.66.2.2".parse().unwrap(),
                port: 8888,
            },
        };
        assert!(is_lab_flow(&to_db, &base));
        assert!(
            !is_lab_flow(&to_c2, &base),
            "a call home is a beacon, not a flow"
        );
    }

    #[test]
    fn a_steady_lab_flow_is_named_once() {
        // ws2 -> ws1 (both on the map): reported as a flow, and only the first time.
        let table = "   0: 1602420A:A1B2 1502420A:08AE 01 0:0 0:0 0 1000
";
        let tables = FixedTables(vec![table.into(), String::new()]);
        let sink = RecordingSink::default();
        let mut watch = Watch::new(cfg_for("ws2", &["10.66.2.22", "10.66.2.21"]));
        assert_eq!(watch.tick(&tables, &sink).unwrap(), 1);
        assert_eq!(
            watch.tick(&tables, &sink).unwrap(),
            0,
            "the same flow is not named twice"
        );
        assert_eq!(sink.lines.borrow().len(), 1);
        assert_eq!(
            sink.lines.borrow()[0],
            "flow ws2 10.66.2.22:41394 10.66.2.21:2222"
        );
    }

    #[test]
    fn a_steady_beacon_is_named_once() {
        let table = "   0: 1602420A:B3C4 0202420A:22B8 01 0:0 0:0 0 1000\n";
        let tables = FixedTables(vec![table.into(), String::new()]);
        let sink = RecordingSink::default();
        let mut watch = Watch::new(cfg_for("ws2", &["10.66.2.22"]));

        assert_eq!(watch.tick(&tables, &sink).unwrap(), 1);
        // The same connection on the next tick is not named again.
        assert_eq!(watch.tick(&tables, &sink).unwrap(), 0);
        assert_eq!(sink.lines.borrow().len(), 1);
    }

    #[test]
    fn parse_baseline_reads_a_comma_list() {
        let base = parse_baseline(" 10.66.3.30, 10.66.2.22 ,, ").unwrap();
        assert_eq!(base.len(), 2);
        assert!(base.contains(&"10.66.3.30".parse().unwrap()));
        assert!(parse_baseline("10.66.3.30, nope").is_err());
    }
}
