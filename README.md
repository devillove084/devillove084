<h1>
  <img src="./assets/huanbing.svg" width="720" alt="Huanbing. LLM inference and systems infrastructure.">
</h1>

I build infrastructure for LLM inference, with an emphasis on how models execute and how accelerators exchange state. My open-source work spans serving runtimes, collective communication, and the storage and transport paths those systems depend on.

[Notes](https://devillove084.xyz/) · [Email](mailto:luhuanbing084@gmail.com)

## Current focus

<!-- PROFILE:CURRENT_FOCUS:START -->

[Accelerator collectives and serving topology](https://github.com/devillove084/Plait/pull/2) · [LLM inference runtimes](https://github.com/alibaba/rtp-llm/pull/1526) · [Training data and runtime integration](https://github.com/alibaba/rtp-llm/pull/1312)

<!-- PROFILE:CURRENT_FOCUS:END -->

## Selected projects

<p>
  <a href="https://github.com/devillove084/Plait"><img src="./assets/work-plait.svg" width="350" alt="Plait, a personal project. Versioned accelerator groups and rankless collectives."></a>
  <a href="https://github.com/devillove084/Ferrule"><img src="./assets/work-ferrule.svg" width="350" alt="Ferrule, a personal project. Rust inference with paged KV state and expert residency."></a>
</p>

**Plait** · I implemented versioned group reconfiguration and local CUDA AllReduce replay in the Rust runtime. [Serving groups](https://github.com/devillove084/Plait/pull/2) · [CUDA replay](https://github.com/devillove084/Plait/commit/5d458d71c1018d538edfd93bc9bb5928e07b6c50) · [Design report](https://github.com/devillove084/Plait/blob/main/docs/PlaitDesign.pdf)

**Ferrule** · I added a decoded FP8 weight cache so the CUDA linear path can reuse prepared weights. [FP8 cache commit](https://github.com/devillove084/Ferrule/commit/e0f347d527689a3425f3fd2f2e6095f00789d55b) · [Runtime design](https://github.com/devillove084/Ferrule#why-ferrule)

## Open-source contributions

<!-- PROFILE:RECENT_CONTRIBUTIONS:START -->

- **RTP-LLM** · Added hidden-state capture profiling and fixed token budgeting for prefill-only batches. [Merged PR #1526](https://github.com/alibaba/rtp-llm/pull/1526)
- **RTP-LLM** · Implemented the TorchSpec target backend for exporting prefill hidden states through the serving runtime. [Merged PR #1312](https://github.com/alibaba/rtp-llm/pull/1312)
- **AState** · Added UTrans as an RDMA transport backend, with a CMake option for selecting the backend. [Merged PR #3](https://github.com/inclusionAI/AState/pull/3)
- **RTP-LLM** · Proposed opt-in asynchronous hidden-state export alongside generation, with request-scoped cancellation. [Open PR #1662](https://github.com/alibaba/rtp-llm/pull/1662)

<!-- PROFILE:RECENT_CONTRIBUTIONS:END -->

<details>
<summary>Earlier upstream work</summary>

- Apache Paimon Rust · [Base file I/O](https://github.com/apache/paimon-rust/pull/51) and [the file-index format](https://github.com/apache/paimon-rust/pull/63)
- Apache OpenDAL · [C++ binding build improvements](https://github.com/apache/opendal/pull/6460)
- cxx-async · [C++20 coroutine interoperability fixes](https://github.com/pcwalton/cxx-async/pull/20)

</details>

## Recently active

<!-- PROFILE:ACTIVE_PROJECTS:START -->

- **[Plait](https://github.com/devillove084/Plait)** · Personal project · [Code, Dec 2026](https://github.com/devillove084/Plait/commit/fabd83ac97e8326d861c0d7707e17697743e991c)
- **[RTP-LLM](https://github.com/alibaba/rtp-llm)** · Upstream contribution · [Open PR, Nov 2026](https://github.com/alibaba/rtp-llm/pull/1662)
- **[Ferrule](https://github.com/devillove084/Ferrule)** · Personal project · [Code, Oct 2026](https://github.com/devillove084/Ferrule/commit/e0f347d527689a3425f3fd2f2e6095f00789d55b)

<!-- PROFILE:ACTIVE_PROJECTS:END -->

## Technical interests

Accelerator placement and reconfiguration, KV-cache and expert residency, and moving model state across the boundary between serving and training. I use [CUDA Operator Lab](https://github.com/devillove084/cuda-operator-lab) to organize hands-on kernel and operator exercises.

## Activity overview

<!-- PROFILE:ACTIVITY_OVERVIEW:START -->

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/activity-dark.svg">
  <img src="./assets/activity-light.svg" alt="Monthly public activity. Jul, 3 code repositories, 0 merged PRs. Aug, 4 code repositories, 0 merged PRs. Sep, 1 code repository, 0 merged PRs. Oct, 2 code repositories, 2 merged PRs. Nov, 2 code repositories, 2 merged PRs. Dec, 1 code repository, 0 merged PRs." width="720">
</picture>

<sub>Six calendar months of public work. Repositories are counted from sampled diffs and merged PRs. The current month is in progress.</sub>

<!-- PROFILE:ACTIVITY_OVERVIEW:END -->

[How this profile updates](./docs/profile.md)
