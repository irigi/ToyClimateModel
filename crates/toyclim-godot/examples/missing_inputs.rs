//! Lists every case under `cases/` whose input files are not there, with the files
//! (`scripts/check` prints it as a notice). The scan is the viewer's: `cases/scm` (no input
//! files) and `cases/archive` are left out. Run from the repository root.

use std::path::Path;
use toyclim_godot::catalog::scan_cases;

fn main() {
    let cases = scan_cases(Path::new("cases"), None);
    if cases.is_empty() {
        eprintln!("no cases found: run from the repository root");
        std::process::exit(1);
    }
    let mut none = true;
    for c in &cases {
        if !c.error.is_empty() {
            none = false;
            println!("NOTICE cases/{}.toml does not parse: {}", c.name, c.error);
        } else if !c.missing.is_empty() {
            none = false;
            let files = c.missing.join("; ");
            println!("NOTICE cases/{}.toml: missing input: {files}", c.name);
        }
    }
    if none {
        println!("no missing inputs ({} cases)", cases.len());
    }
}
