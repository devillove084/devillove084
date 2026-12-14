<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/huanbing-dark.svg">
    <img src="./assets/huanbing.svg" width="720" alt="Huanbing. LLM inference systems and AI infrastructure.">
  </picture>
</h1>

<p align="center">
  I build infrastructure for LLM inference, with an emphasis on how models execute and how accelerators exchange state. My open-source work spans serving runtimes, collective communication, and the storage and transport paths those systems depend on.
</p>

<p align="center">
  <a href="#selected-projects"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/nav/projects-dark.svg">
    <img src="./assets/nav/projects.svg" width="78" height="24" alt="Projects">
  </picture></a>
  <a href="#current-focus"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/nav/focus-dark.svg">
    <img src="./assets/nav/focus.svg" width="62" height="24" alt="Focus">
  </picture></a>
  <a href="#activity-overview"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/nav/activity-dark.svg">
    <img src="./assets/nav/activity.svg" width="74" height="24" alt="Activity">
  </picture></a>
  <a href="https://devillove084.xyz/"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/nav/notes-dark.svg">
    <img src="./assets/nav/notes.svg" width="62" height="24" alt="Notes">
  </picture></a>
  <a href="mailto:luhuanbing084@gmail.com"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/nav/email-dark.svg">
    <img src="./assets/nav/email.svg" width="56" height="24" alt="Email">
  </picture></a>
</p>

## Selected projects

<p align="center">
  <a href="https://github.com/devillove084/Plait">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/work-plait-dark.svg">
      <img src="./assets/work-plait.svg" width="350" alt="Plait, a personal project. Versioned accelerator groups and rankless collectives.">
    </picture>
  </a>
  <a href="https://github.com/devillove084/Ferrule">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/work-ferrule-dark.svg">
      <img src="./assets/work-ferrule.svg" width="350" alt="Ferrule, a personal project. Rust inference with paged KV state and expert residency.">
    </picture>
  </a>
</p>

**Plait** · I implemented versioned group reconfiguration and local CUDA AllReduce replay in the Rust runtime. [CUDA replay](https://github.com/devillove084/Plait/commit/5d458d71c1018d538edfd93bc9bb5928e07b6c50) · [Design report](https://github.com/devillove084/Plait/blob/main/docs/PlaitDesign.pdf)

**Ferrule** · I added a decoded FP8 weight cache so the CUDA linear path can reuse prepared weights. [FP8 cache commit](https://github.com/devillove084/Ferrule/commit/e0f347d527689a3425f3fd2f2e6095f00789d55b) · [Runtime design](https://github.com/devillove084/Ferrule#why-ferrule)

## Current focus

<!-- PROFILE:CURRENT_FOCUS:START -->

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-dark.svg">
    <img src="./assets/focus.svg" alt="Current engineering focus. Accelerator collectives and serving topology from work in Plait, deepseek-ai/3FS. LLM inference runtimes from work in macrogrants/alibaba-rtp-llm, Ferrule. GPU kernels and execution from work in Ferrule." width="720">
  </picture>
</p>

<!-- PROFILE:CURRENT_FOCUS:END -->

### Recently active

<!-- PROFILE:ACTIVE_PROJECTS:START -->

- **[Plait](https://github.com/devillove084/Plait)** · Personal project · Dec 2026
- **[Ferrule](https://github.com/devillove084/Ferrule)** · Personal project · Oct 2026
- **[macrogrants/alibaba-rtp-llm](https://github.com/macrogrants/alibaba-rtp-llm)** · Upstream contribution · Dec 2026
- **[deepseek-ai/3FS](https://github.com/deepseek-ai/3FS)** · Upstream contribution · Dec 2026

<!-- PROFILE:ACTIVE_PROJECTS:END -->

## Technical interests

Accelerator placement and reconfiguration, KV-cache and expert residency, and moving model state across the boundary between serving and training. I use [CUDA Operator Lab](https://github.com/devillove084/cuda-operator-lab) to organize hands-on kernel and operator exercises.

## Activity overview

<!-- PROFILE:ACTIVITY_OVERVIEW:START -->

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/activity-dark.svg">
    <img src="./assets/activity-light.svg" alt="Monthly public activity. Jul, 3 code repositories, 0 merged PRs. Aug, 4 code repositories, 0 merged PRs. Sep, 1 code repository, 0 merged PRs. Oct, 2 code repositories, 0 merged PRs. Nov, 2 code repositories, 2 merged PRs. Dec, 3 code repositories, 0 merged PRs." width="350">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/languages-dark.svg">
    <img src="./assets/languages-light.svg" alt="Touched files in sampled public changes. Rust 965, Python 170, C++ 96, CUDA 88." width="350">
  </picture>
</p>

<sub>Activity covers six calendar months, including the current month in progress. Language counts are file touches from sampled public diffs.</sub>

<!-- PROFILE:ACTIVITY_OVERVIEW:END -->

[Public work and sources](./docs/research.md) · [How this profile updates](./docs/profile.md)
