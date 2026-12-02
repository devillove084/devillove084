# Initial public audit

The baseline was collected on December 2, 2026. It uses GitHub-authenticated REST and GraphQL, then checks the relevant PR descriptions, changed files, commits, and project design documents. Activity is public and attributed to the account.

| UTC window | Authored PRs | Merged | Open | Closed without merge | Inspected commits | Releases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 30 days | 5 | 2 | 2 | 1 | 14 | 1 |
| 90 days | 9 | 4 | 4 | 1 | 26 | 3 |
| 365 days | 14 | 7 | 5 | 2 | 67 | 4 |

The broader inventory contained 60 PRs, 46 issues, and 15 submitted reviews. The account had 48 publicly visible original repositories in the sampled inventory. The collector found no separately attributable issue or upstream review in the rolling year. Commit counts represent the inspected sample.

## Implementations reviewed

| Project | Code and maintenance observed | License | Design considered |
| --- | --- | --- | --- |
| [readme-scribe](https://github.com/muesli/readme-scribe/blob/d2f6ab3/action.yml) | Default branch last changed in June 2021 | MIT | A thin Action calls the Markscribe Docker image against a template. |
| [markscribe](https://github.com/muesli/markscribe/tree/d838b6e) | Default branch last changed in April 2023. GitHub reported a later push in July 2024. | MIT | Go templates wrap GitHub and RSS data. The formatter rounds time values to control incidental diffs. |
| [readme-auto-update](https://github.com/wuisabel-gif/readme-auto-update/tree/2de3bf0) | Default branch last changed in July 2026 | MIT | Python separates snapshots, generation and managed Markdown regions. The region model is a good fit for preserving hand-written prose. |
| [GitHubAutoProfil](https://github.com/yoanbernabeu/GitHubAutoProfil/tree/d67043c) | Default branch last changed in February 2026 | MIT | Go separates GitHub collection, independently ranked repository data, and embedded templates. |
| [Metrics](https://github.com/lowlighter/metrics/tree/366f8b9) | Default branch last changed in December 2023. GitHub reported a later push in May 2026. | MIT | A plugin pipeline transforms REST and GraphQL data into SVG and other formats. |
| [Profile Agent](https://github.com/panpawka/profile-agent/tree/cc8a26f) | Default branch last changed in October 2026 | No license detected | TypeScript combines template rendering and optional AI generation. |

The implementation here uses managed regions, an evidence snapshot, and repository-hosted SVGs. Source files were inspected without installing or running the reviewed projects. The collector and renderer are Python standard-library code, with a Markdown renderer available as a preview-only extra.

## Profile design references

- The centered introduction, statistics cards, and two-column work gallery follow templates 2, 4, and 7 in Beautiful GitHub Profile. The cards render from the repository’s existing public evidence. [Reviewed template collection](https://github.com/sissc0731/beautiful-github-profile/blob/d6653212d01ad3b0b543e41ee01e944f2f4d09c8/README.md)
- The current drawings use the Excalifont Latin file from Excalidraw and a small set of stroke paths generated with Rough.js 4.6.6. The profile renderer transforms those paths to match current public evidence. [Excalifont source](https://github.com/excalidraw/excalidraw/blob/21ffaf4d76bf8554c3ba5561ab8ff41ce89b55fa/packages/excalidraw/fonts/Excalifont/index.ts) · [Font license](../src/github_profile/fonts/OFL.txt) · [Rough.js](https://github.com/rough-stuff/rough)
- An earlier cover adapted the iridescent gradient, scale pattern, and diagonal sweep from Holographic Foil. [Template at the reviewed revision](https://github.com/beydemirfurkan/awesome-github-profile/tree/118ebdcf24265333f52be2ca30c3bba9773ef628/templates/09-avant-garde/holographic-foil) · [License](../licenses/awesome-github-profile-MIT.txt)
- A personal cover, short introduction, and contact links fit together on the first screen. [Braydon Coyer’s profile](https://github.com/braydoncoyer/braydoncoyer)
- Self-contained project cards keep their appearance inside GitHub’s Markdown renderer. This profile uses original, linkable cards that wrap on narrow screens. [Profile Signal Kit](https://github.com/saroo98/profile-signal-kit)
- Each recent update links directly to its source. This profile applies the same pattern to individual contributions. [Simon Willison’s profile](https://github.com/simonw/simonw)

## Why these projects appear

| Project | Public evidence and editorial decision |
| --- | --- |
| Plait | Owner-authored Rust runtime work on rankless collectives. [Versioned groups](https://github.com/devillove084/Plait/pull/2), [CUDA AllReduce replay](https://github.com/devillove084/Plait/commit/5d458d71c1018d538edfd93bc9bb5928e07b6c50), and a [public design report](https://github.com/devillove084/Plait/blob/main/docs/PlaitDesign.pdf) support core placement. |
| Ferrule | Owner-authored LLM inference runtime. The [project README](https://github.com/devillove084/Ferrule) documents paged KV and expert residency. The October [FP8 weight-cache change](https://github.com/devillove084/Ferrule/commit/e0f347d527689a3425f3fd2f2e6095f00789d55b) modifies CUDA runtime code and tests. |
| RTP-LLM | [TorchSpec target backend](https://github.com/alibaba/rtp-llm/pull/1312) and [capture profiling and prefill budgeting](https://github.com/alibaba/rtp-llm/pull/1526) merged in October. [Asynchronous hidden-state export](https://github.com/alibaba/rtp-llm/pull/1662) and [Kimi capture](https://github.com/alibaba/rtp-llm/pull/1660) were open at the audit. |
| AState | The merged [transport backend change](https://github.com/inclusionAI/AState/pull/3) added UTrans selection to the C++/RDMA paths and changed CMake configuration. A separate [Docker build change](https://github.com/inclusionAI/AState/pull/1) also merged in December 2025. |
| Apache Paimon Rust | [Base file I/O](https://github.com/apache/paimon-rust/pull/51) and [index-format read and write](https://github.com/apache/paimon-rust/pull/63) merged in 2024. The later [bitmap](https://github.com/apache/paimon-rust/pull/77) and [Bloom filter](https://github.com/apache/paimon-rust/pull/78) proposals closed without merge. |
| Apache OpenDAL and cxx-async | The merged [C++ binding build change](https://github.com/apache/opendal/pull/6460) and [C++20 compatibility fix](https://github.com/pcwalton/cxx-async/pull/20) date to August 2025. The earlier [Folly build integration](https://github.com/pcwalton/cxx-async/pull/10) also merged. |
| CUDA Operator Lab | Public CUDA exercises with staged roadmaps and correctness cases. It is shown as a learning project. [Exercise and roadmap commit](https://github.com/devillove084/cuda-operator-lab/commit/df335fbea66aabcb9fe719240f1c4917e3991913) |

The November [clice compilation cache PR](https://github.com/clice-io/clice/pull/1107) and the July [cuda-rust FP and CUDA Graph proposal](https://github.com/NVIDIA/cuda-rust/pull/346) both closed without merge. They contribute to the analysis at a lower weight. The [Fusion-LilexMapleMono release history](https://github.com/devillove084/Fusion-LilexMapleMono/releases) verifies release activity outside the infrastructure focus. Public fork activity in vLLM and other repositories is a lead for checking author-attributed changes. It does not establish upstream contributions.

Older upstream work includes a [Databend reentrant shutdown PR](https://github.com/databendlabs/databend/pull/5798) and [OpenRaft shutdown work](https://github.com/databendlabs/openraft/pull/377). [TemplateDB](https://github.com/devillove084/TemplateDB), [TemplateStateMachine](https://github.com/devillove084/TemplateStateMachine), and [TemplateStorageEngine](https://github.com/devillove084/TemplateStorageEngine) are older personal projects. The baseline diff sample shows Rust, Python, C++, and CUDA as the main implementation languages.
