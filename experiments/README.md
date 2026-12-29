# Engineering experiments

29 December 2026 · The historical findings below summarize operator reports. Private application sources, screenshots, account IDs and session URLs stay outside this public toolkit. Each result applies to the tested revision and client. Recheck it when either changes.

| Study | Question | Outcome |
|---|---|---|
| [001](001-005.md#001) | Can Default Cloud preview SwiftUI? | Brew compiled to WebAssembly and passed interaction checks |
| [002](001-005.md#002) | Does Git checkout interfere? | Checkout and preview coexisted |
| [003](001-005.md#003) | Can a named configuration repeat it? | Managed compiler volume and preview portal missing |
| [004](001-005.md#004) | Can a prototype exercise the intended workflow? | Simulated playback and navigation passed |
| [005](001-005.md#005) | Does the same source work in Xcode? | Passed after a project metadata fix |
| [005A](005A.md) | Can the CLI load repository skills? | 27 official and 39 extended entries loaded in isolated probes. Live authentication blocked |
| [005B](005B.md) | Does a late clone register skills in Cloud? | CLI 27/27, native list 0/27 |
| [005B-2](005B.md#005b-2) | Does a checkout at startup change discovery? | No toolkit entries observed |
| [005C](005C-005D.md#005c) | Can a personal plugin supply skills? | Seven available across two discovery methods |
| [005D](005C-005D.md#005d) | Can an explicit skill delegate? | Interview started using the shared dependency |
| [005E](005E.md) | Can all approved skills ship together? | Reproducible package. Client acceptance tracked separately |
| [005F](005F.md) | Did the in-place upgrade retain identity and expected Cloud visibility? | Yes, 11/11 visible. Explicit selection and execution outside scope |

## Proposed workflow

Keep reusable workflows here and application requirements, decisions, issues and acceptance tests in the application repository. Pin the toolkit version and application commit in each handoff. Record approvals before changing trackers or publishing code. Use a fresh Cloud chat to check the plugin and inspect the intended checkout before implementation. When preview is required, verify the managed compiler and portal first. Use synthetic data for UI iteration. Record which behaviors are simulated.

Transfer the exact reviewed source through Git or a checksummed archive. Validate Apple frameworks and the Xcode project on macOS. Run simulator tests and separate device checks for audio, permissions, persistence and offline operation. Save evidence with the application, then promote through normal code review. A browser pass alone cannot authorize a native release.
