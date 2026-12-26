# Merge offline book returns

This caller uses the public rejoin tag `v0.5.1`. The two writer numbers belong to this one run. Allocate distinct numbers outside any backup you might restore. Use a fresh writer after a fork or restore. The decrement records one return. Retry the merge, never the decrement. Handle overflow before reporting success.

Start in an empty directory on x86-64 Linux with AVX2. Use Bash, Git, GCC, Python 3, curl,
GNU tar, zstd, sha256sum and Bazelisk installed as `bazel`. The compiler
archive is the unofficial Rattle build used in CI. The root module supplies
all overrides, including those needed by dependencies.

```bash
set -euo pipefail
mkdir -p .cache/upstream src proofs
curl -fsSL https://github.com/BackendCat/rattle-prebuilt/releases/download/rattle-3237c1496/rattle-3237c1496-linux-x86_64.tar.zst -o .cache/compiler.tar.zst
echo 'b731d6d0c3fdf9127c165cf757b36b632e22212b0be28afb4628922cb0bb698f  .cache/compiler.tar.zst' | sha256sum -c -
tar --zstd -xf .cache/compiler.tar.zst -C .cache/upstream
echo .cache > .bazelignore
cat > .bazelversion <<'END'
9.3.1
END
cat > .bazelrc <<'END'
build --incompatible_strict_action_env
build --sandbox_default_allow_network=false
build --keep_going
# This takes your options for Rattle's folder.
try-import %workspace%/.cache/upstream/rattle/user.bazelrc
END
cat > MODULE.bazel <<'END'
module(name = "userejoin")
bazel_dep(name = "rejoin")
git_override(
    module_name = "rejoin",
    remote = "https://github.com/BackendCat/rejoin.git",
    tag = "v0.5.1",
)

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = ".cache/upstream/rattle",
)
END
cat > BUILD.bazel <<'END'
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "check",
    deps = ["@rejoin//:rejoin", "@rattle//library/std"],
)
END
cat > src/main.rt <<'END'
#![targets("x86_64-linux")]

use rejoin::{Replica, PnCounter, Overflow};

// A book drop works offline. Retrying its upload must not return a book twice.
fn loans() -> Result<i128, Overflow> {
    let mut desk = Replica::claim(1, PnCounter::new());
    desk.increment(3)?;
    let mut bin = Replica::claim(2, desk.state().clone());
    bin.decrement(1)?;
    desk.merge(bin.state());
    desk.merge(bin.state());
    Ok(desk.state().value())
}

#[unconfined]
fn main() -> u8 {
    if !matches!(loans(), Ok(2)) { return 1; }
    println!("two books out");
    0
}
END
cat > proofs/Lib.antt <<'END'
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
pub from Rattle.rejoin.specs.Lemmas.Auto use with_states as default_tactic
END
bazel build //:check
"$PWD/bazel-bin/check"
```

Expect `two books out` and exit status 0. A nonzero exit means a check or
setup step failed.
