//! The guard binary: read its configuration from the environment and run the
//! reconcile loop, enforcing the defender's isolation order with the real `nft`.

use anyhow::Result;
use guard::{run, Config, NftApplier};

fn main() -> Result<()> {
    let cfg = Config::from_env()?;
    run(&cfg, &NftApplier)
}
