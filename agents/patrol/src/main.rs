//! The patrol binary: read its configuration from the environment and watch the protected
//! machine's outbound connections, reporting each call home to a destination off the map.

use anyhow::Result;
use patrol::{run, Config, ProcTables, StdoutSink};

fn main() -> Result<()> {
    let cfg = Config::from_env()?;
    run(cfg, &ProcTables, &StdoutSink)
}
