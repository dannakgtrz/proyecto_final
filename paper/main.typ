// Artículo Springer LNCS — Proyecto Final.
// Compilar desde la raíz del repositorio:   typst compile paper/main.typ paper/main.pdf
// (o `npm run paper`). Las tablas de paper/generated/ y las figuras de paper/figures/ se
// regeneran con `python paper/tools/build_assets.py` a partir de los CSV reales.
//
// BORRADOR preparado durante la auditoría del 09/12/2026 a partir del código y de los
// resultados del repositorio. El autor debe revisar, reescribir con voz propia, completar
// los datos de autoría y verificar cada referencia antes de la entrega.

#import "lncs.typ": lncs

#let pending(body) = block(
  width: 100%, inset: 6pt, radius: 2pt, stroke: 0.6pt + rgb("#b00020"), fill: rgb("#fff4f4"),
  text(size: 8.5pt, fill: rgb("#b00020"))[*Pending (author):* #body],
)

#show: lncs.with(
  title: [Vectorized Linear Regression on WebGPU: A Native WGSL Gradient-Descent Pipeline and Its Performance Against TensorFlow],
  running-title: [Vectorized Linear Regression on WebGPU],
  authors: (
    (name: "[Author Name]", inst: 1),
  ),
  institutes: (
    [[Master's Program, Department, University, City, Country] \ #raw("[author@institution.edu]")],
  ),
  abstract: [
    Modern browsers expose general-purpose GPU computing through WebGPU and its shading language WGSL, opening the possibility of training machine-learning models on the client without native installations. This paper presents a from-scratch, library-free implementation of multivariate linear regression trained by full-batch gradient descent entirely inside WGSL compute shaders. The pipeline stores the design matrix in column-major order for coalesced access, computes residuals, gradients ($X^top (X theta - y)$), the per-epoch mean squared error, and the final $R^2$ on the GPU using shared-memory tree reductions, and keeps the epoch loop free of host round-trips. We evaluate it against TensorFlow.js (WebGPU, WebGL and CPU back-ends) and TensorFlow 2.21 in Python (oneDNN CPU) on identical, bit-reproducible synthetic datasets with $N in {10^3, 10^4, 10^5, 10^6}$ samples and $D in {2, 10, 50, 100}$ features, measuring initialization, transfer, training and read-back separately. On a laptop with an integrated Intel Iris Xe GPU, the native WGSL pipeline was faster in training time than TensorFlow.js WebGPU in 10 of 12 configurations (geometric-mean speed-up 3.36×, Holm-adjusted $p = 0.007$) and than WebGL in 11 of 11 (4.64×), while matching all implementations to within $10^(-8)$ in MSE. Against multithreaded TensorFlow CPU the result is balanced in training time (6 of 12 configurations) and unfavourable in end-to-end time because of host-to-device transfer costs, with an estimated training break-even near $N approx 5.8 times 10^4$ for $D = 2$. We release the code, data generators, raw measurements and an automated validation harness.
  ],
  keywords: ("WebGPU", "WGSL", "Linear regression", "Gradient descent", "GPU benchmarking", "TensorFlow.js"),
  bibliography-file: "refs.bib",
)

= Introduction

Linear regression is the canonical supervised-learning model and, solved iteratively by gradient descent, it exercises exactly the dense linear-algebra kernels — matrix–vector products, transposed products and reductions — that dominate the training of larger models @hastie2009esl @bottou2010. Its simplicity makes it a good probe of the *system* that executes it: when every implementation solves the same convex problem with the same update rule, differences in wall-clock time are attributable to the execution stack rather than to the algorithm.

GPU computing has historically required native toolchains such as CUDA @nickolls2008cuda @owens2008gpu. WebGPU @webgpu2024, now shipping in Chromium-based browsers, exposes compute pipelines, storage buffers and workgroup shared memory to JavaScript, programmed in the WebGPU Shading Language (WGSL) @wgsl2024. This makes it possible, in principle, to train models on the user's own GPU from a web page. High-level libraries such as TensorFlow.js @smilkov2019tfjs already offer WebGPU and WebGL back-ends, but they add layers of abstraction (tensor management, kernel selection, deferred uploads) whose cost is rarely quantified against a hand-written WGSL implementation.

This work makes the following contributions:

+ A native, dependency-free WebGPU/WGSL pipeline for multivariate linear regression trained by full-batch gradient descent, in which forward pass, gradient reduction, parameter update, loss history and final metrics ($"MSE"$, $R^2$) run on the GPU (Sect.~#link(<sec:arch>)[3]).
+ A phase-separated measurement protocol (initialization/compilation, host→device transfer, training, read-back) with cold-start isolation, applied identically to five implementations: native WGSL, TensorFlow.js (WebGPU, WebGL, CPU) and TensorFlow in Python (Sect.~#link(<sec:setup>)[4]).
+ An empirical comparison over 12 configurations up to $10^6 times 100$, including speed-up, scalability, numerical equivalence, warm-up cost, non-parametric significance tests and break-even analysis on an integrated GPU (Sect.~#link(<sec:results>)[5]).
+ An open, reproducible artefact: bit-identical data generators in TypeScript and Python, raw CSV measurements, real-data loaders, and an automated browser harness that validates the WGSL results against a float64 reference.

= Related Work

*GPU computing and parallel reductions.* General-purpose GPU programming was popularised by CUDA, whose execution model of thread blocks with fast on-chip shared memory maps directly onto WebGPU workgroups and `var<workgroup>` storage @nickolls2008cuda @kirk2016pmpp. Owens et al. survey the GPU computing landscape and its memory-bound nature @owens2008gpu. The tree-based shared-memory reduction used in our kernels follows the classic analysis by Harris @harris2007reduction, and the importance of tuning block sizes and memory traffic for dense linear algebra was demonstrated by Volkov and Demmel @volkov2008.

*Machine-learning frameworks.* TensorFlow @abadi2016tensorflow and PyTorch @paszke2019pytorch provide optimized CPU (e.g. oneDNN) and CUDA kernels behind dataflow or eager programming models. TensorFlow.js @smilkov2019tfjs brings a compatible API to JavaScript with CPU, WebGL and, more recently, WebGPU back-ends; its WebGL back-end encodes tensors as textures and fragment shaders, an approach that predates general compute in the browser.

*Web GPU compute.* The WebGPU and WGSL specifications @webgpu2024 @wgsl2024 define a portable abstraction over Vulkan, Metal and Direct3D 12 with explicit buffers, bind groups, compute pipelines and optional timestamp queries. Unlike WebGL, it supports storage buffers, workgroup memory and barriers, which are the primitives required for efficient reductions.

*Optimization and numerics.* Gradient descent dates back to Cauchy @cauchy1847; modern treatments and variants are surveyed in @ruder2016overview @bottou2010. Floating-point summation error and the benefit of centred and compensated formulations are analysed by Higham @higham2002accuracy and Kahan @kahan1965. Finally, we follow the recommendations of Hoefler and Belli @hoefler2015benchmarking on reporting medians, variability, warm-up and non-parametric statistics in performance studies.

#pending[Add 2–4 recent (2022–2026) peer-reviewed works on WebGPU/in-browser ML performance found through Google Scholar or the ACM/IEEE digital libraries, verifying authors and DOI. Do not cite works that have not been read.]

= Vectorized Linear Regression Architecture on WebGPU <sec:arch>

== Mathematical Formulation

Let $X in RR^(N times D)$ be the feature matrix, $y in RR^N$ the targets and $A = [bold(1), X]$ the design matrix with a bias column. The model is $hat(y) = A theta$ with $theta = (beta_0, beta_1, dots, beta_D)^top$, and the training loss is the mean squared error

$ "MSE"(theta) = 1/N norm(A theta - y)_2^2 = 1/N sum_(i=1)^N (hat(y)_i - y_i)^2 . $ <eq:mse>

Its gradient is $nabla "MSE" = (2 slash N) A^top (A theta - y)$, so full-batch gradient descent with step $eta$ performs

$ theta^((t+1)) = theta^((t)) - eta dot 2/N dot A^top (A theta^((t)) - y). $ <eq:update>

Equation @eq:update is the vectorized rule $theta := theta - (alpha slash m) X^top (X theta - y)$ of the usual cost $J = 1/(2m) norm(X theta - y)^2$ with $m = N$ and $alpha = 2 eta$; all implementations in this study use @eq:update with identical $eta$, zero initialisation and float32 arithmetic. Because the problem is a convex quadratic with Hessian $H = (2 slash N) A^top A$, @eq:update converges for $0 < eta < 2 slash lambda_max (H)$, at a rate governed by the condition number $kappa(H)$. After training, the GPU also computes $R^2 = 1 - "SSE" slash "SST"$, where $"SST" = sum (y_i - macron(y))^2$ is evaluated in centred form to avoid catastrophic cancellation in float32 @higham2002accuracy.

== Pipeline Overview

@fig:pipeline summarises the host/device data flow. The host (TypeScript) requests an adapter and a device, enabling the optional `timestamp-query` feature and raising `maxBufferSize`/`maxStorageBufferBindingSize` up to 512 MiB when the adapter allows it, with graceful fall-backs. All seven compute pipelines are compiled asynchronously (`createComputePipelineAsync`) and cached per device and workgroup size, so that shader compilation is isolated in the initialization phase.

#figure(
  ```
  Host (TypeScript)                            Device (WGSL compute)
  -------------------------------------------  ---------------------------------------------
  A  requestAdapter/requestDevice, compile     7 pipelines, 1 bind group (1 uniform + 7 storage)
  B  writeBuffer(params, X col-major, y, θ=0) ─▶  X[D·N], y[N], θ[D+1], e[N], partials, loss[E]
     await onSubmittedWorkDone()
  C  for each chunk of epochs: encode         ─▶  per epoch:
        3 passes × epochs, submit                1 forwardAndResiduals     e = Aθ − y
                                                 2 reduceGradientsAndLoss  Σe, Σe·x_j, Σe² (2-D grid)
                                                 3 updateWeightsAndRecord  θ ← θ − η(2/N)g ; loss[t]
     encode final evaluation, submit          ─▶  4–7 ȳ, SSE, SST, MSE, R² (tree reductions)
     await onSubmittedWorkDone()
  D  copy θ, loss[E], metrics, 32 residuals ◀─  staging buffers (MAP_READ) + mapAsync
  ```,
  caption: [Host/device data flow and the four measured phases (A: initialization, B: host→device transfer, C: GPU training and evaluation, D: device→host read-back).],
) <fig:pipeline>

== Buffers and Memory Layout

A single bind group holds one uniform buffer and seven storage buffers, within the WebGPU minimum limit of eight storage buffers per stage. The 32-byte uniform `Params` (16-byte aligned) carries $N$, $D$, the number of row blocks, the number of epochs and $eta$. The read-only storage buffers hold $X$ and $y$; read–write buffers hold $theta$, the residual vector $e = A theta - y$, the partial sums of the reductions, the per-epoch loss history and a 48-byte metrics/state structure that includes an epoch counter incremented on the GPU. $X$ is stored *column-major* ($X[j N + i]$), so that consecutive invocations in a workgroup read consecutive addresses of the same feature, yielding coalesced memory transactions in both the forward pass and the gradient reduction.

Only small buffers are read back: $theta$ ($D+1$ values), the loss history ($E$ values), the metrics structure and the first 32 residuals. The $N$-sized data never returns to the host.

== Compute Shaders and Workgroup Organisation

Each epoch is encoded as three compute passes; the implicit synchronisation between passes in the same command encoder replaces global barriers.

/ Pass 1 — `forwardAndResiduals`: launched on `rowBlocks` workgroups of $W$ invocations with a grid-stride loop over samples; each invocation computes $e_i = beta_0 + sum_j X_(i j) beta_j - y_i$ using fused multiply–add (`fma`).
/ Pass 2 — `reduceGradientsAndLoss`: a two-dimensional dispatch of $"rowBlocks" times (D+2)$ workgroups. The $y$ index of the workgroup selects the quantity to reduce: $sum_i e_i$ (bias gradient), $sum_i e_i X_(i j)$ for $j = 1..D$, or $sum_i e_i^2$ (current MSE). Each invocation accumulates a grid-stride partial sum, after which the workgroup performs a tree reduction in `var<workgroup>` memory with `workgroupBarrier()` ($log_2 W$ steps) and writes one partial per workgroup.
/ Pass 3 — `updateWeightsAndRecordLoss`: $D + 2$ workgroups, one per parameter plus one for the loss, consolidate the partials with a second tree reduction, apply @eq:update and append the MSE to the loss history.

The final evaluation adds four passes (`evalReduceY`, `evalComputeMeanY`, `evalReduceFinalStats`, `evalFinalizeMetrics`) that compute $macron(y)$, SSE, centred SST, MSE, $R^2$ and the mean residual on the GPU. The number of row blocks is $min(ceil(N slash W), 256)$, which keeps the second-level reduction within a single workgroup and bounds the partial-sum buffer to $256 (D+2)$ floats.

*Workgroup size and shared memory.* The workgroup size $W$ is declared as a WGSL pipeline-overridable constant (`override WORKGROUP_SIZE: u32 = 256u;`) that also sizes the shared arrays (`array<f32, WORKGROUP_SIZE>`). Each workgroup therefore uses $3 W dot 4$ bytes of shared memory (3 KiB for $W = 256$), well below the 16 KiB WebGPU minimum for `maxComputeWorkgroupStorageSize`. All measurements in Sect.~#link(<sec:results>)[5] use $W = 256$; the harness exposes $W in {32, 64, 128, 256}$ for the block-size study described in Sect.~#link(<sec:wg>)[5.5].

*Submission strategy.* Epochs are batched into command buffers of 5–50 epochs depending on $N dot D$, to amortise submission overhead while keeping each submission well below the operating-system GPU watchdog (TDR) limit. Validation and out-of-memory errors are captured with error scopes, and every buffer and query set is destroyed in a `finally` block.

== Correctness Verification

Correctness is verified at three levels: (i) synthetic problems with known coefficients, where the noiseless case recovers $theta$ with a maximum absolute error of $4.8 times 10^(-7)$; (ii) an independent float64 CPU implementation of @eq:update run on the same data, compared automatically for every workgroup size (Sect.~#link(<sec:results>)[5]); and (iii) cross-implementation agreement with TensorFlow.js and TensorFlow in Python on identical inputs.

= Experimental Setup and Evaluation <sec:setup>

== Hardware and Software

All timing experiments were run on a laptop with a 13th-gen Intel Core i5-1334U (10 cores, 12 threads), 16 GB of shared LPDDR memory and an integrated Intel Iris Xe GPU (`gen-12lp`, driver 32.0.101.7076) under Windows 11. Browser implementations ran in Google Chrome 158 (Dawn on Direct3D 12) with TensorFlow.js 4.22.0; the Python baseline used Python 3.12.10 and TensorFlow 2.21.0 with oneDNN on `/CPU:0`. No CUDA-capable GPU was available on this machine, and TensorFlow ≥ 2.11 offers no native GPU support on Windows; the Python baseline is therefore a *multithreaded CPU* baseline.

== Implementations Compared

The five implementations solve the same problem with the same algorithm: (1) *WebGPU (WGSL, ours)*; (2–4) *TensorFlow.js* with the `webgpu`, `webgl` and `cpu` back-ends, implementing @eq:update manually with `tf.matMul` inside `tf.tidy` (no optimizer object, zero tensor leaks verified per run); and (5) *TensorFlow Python*, implementing @eq:update inside a single `@tf.function` graph. All use float32, zero initialisation, $eta = 0.1$ and the same number of epochs.

== Datasets

*Synthetic data.* Features are drawn from $U(-sqrt(3), sqrt(3))$ (zero mean, unit variance) with a Mulberry32 generator; true coefficients are derived from the seed and Gaussian noise ($sigma = 0.1$) is produced by the Box–Muller transform @box1958. The generator is replicated in Python and produces bit-identical $X$, $y$ and $theta^*$ (verified element-wise), so every implementation trains on exactly the same bytes (seed 42). @tab:configs lists the 12 configurations, spanning $N = 10^3$ to $10^6$ and $D = 2$ to $100$.

#figure(
  include "generated/table_configs.typ",
  caption: [Experimental configurations (seed 42, $sigma = 0.1$, $eta = 0.1$). Reps. = measured repetitions after one warm-up run.],
) <tab:configs>

*Real data.* To complement the controlled benchmarks we include two public regression datasets: *Diabetes* (442 patients, 10 clinical variables) @efron2004lars, distributed with scikit-learn @pedregosa2011sklearn, and *California Housing* (1990 census, 20,433 districts after removing 207 rows with missing values, 8 numeric features, target in units of USD 100,000) @pace1997sparse. Features are standardised (z-score), and the float64 ordinary-least-squares solution computed with NumPy @harris2020numpy serves as the reference optimum. Both datasets are exported in the same column-major float32 layout consumed by all implementations.

== Measurement Protocol and Metrics

Each implementation reports separately: *initialization* (device/back-end set-up, shader compilation or graph tracing), *host→device transfer* (WebGPU: `writeBuffer` followed by `onSubmittedWorkDone()`), *training* (all epochs plus final evaluation, synchronised to the real end of GPU work), *read-back* (`mapAsync`) and *total*. In TensorFlow.js the upload is deferred to the first kernel and cannot be separated, so its transfer cost is included in training time; comparisons of totals are therefore labelled *partial*. When available, GPU `timestamp-query` intervals are also recorded; browsers quantise them (≈100 µs) for security.

Each configuration is executed once as a *warm-up* (cold compilation, excluded from statistics) followed by $n = 5$ ($N dot D lt.eq 10^6$) or $n = 3$ (larger) measured repetitions, executed sequentially per implementation. We report medians and interquartile ranges, keep Tukey outliers, and define the speed-up of WebGPU over implementation $B$ as $S = T_B slash T_"WebGPU"$ ($S > 1$ favours WebGPU). Differences across configurations are tested with the exact Wilcoxon signed-rank test on log-ratios of medians @wilcoxon1945, with Holm correction @holm1979; Mann–Whitney $U$ @mann1947 is used per configuration only when $n = 5$. Model quality is assessed by MSE, $R^2$, coefficient error against the true $theta^*$, and pairwise coefficient and prediction differences between implementations. The break-even point is the problem size at which the median ms/epoch of two implementations cross, estimated by log-linear interpolation between the two bracketing measured sizes; no extrapolation beyond the measured range is performed.

Two configurations were omitted *a priori* and are never imputed: TF.js CPU above $1.2 times 10^8$ operations ($N dot D dot E$), which would freeze the browser tab, and TF.js WebGL for $10^6 times 100$ (381 MiB exceeds a 256 MiB texture safety threshold).

= Results <sec:results>

== Numerical Equivalence and Convergence

@tab:quality shows that all configurations converge to the noise floor ($"MSE" approx sigma^2 = 0.01$, $R^2 > 0.998$). Across implementations the largest MSE discrepancy is $10^(-8)$ and the largest coefficient discrepancy with respect to WebGPU is $1.2 times 10^(-7)$, i.e. one float32 unit in the last place at the coefficients' magnitude. The automated harness additionally compared the WGSL results with a float64 CPU implementation of @eq:update for five configurations (up to $10^6 times 2$ and $10^5 times 50$) and four workgroup sizes: the maximum relative coefficient difference was $1.6 times 10^(-7)$, the maximum relative difference of the final MSE $1.0 times 10^(-6)$, and that of the whole loss history $1.3 times 10^(-6)$ (20/20 cases passed). @fig:convergence shows that the float32 GPU loss curve is indistinguishable from the float64 reference.

#figure(
  include "generated/table_quality.typ",
  caption: [Model quality of the WGSL implementation (median over repetitions) and maximum absolute discrepancies of the other four implementations with respect to it. $beta$: true coefficients.],
) <tab:quality>

#figure(
  image("figures/fig_convergence.png", width: 62%),
  caption: [Training MSE per epoch for $N = 10^5$ ($eta = 0.1$): WGSL float32 on the GPU (solid) vs. the float64 CPU reference (dotted). Generated by the automated harness; the loss trajectory is a numerical property and does not depend on GPU speed.],
) <fig:convergence>

On the real datasets ($eta = 0.2 < 2 slash lambda_max$, 1000 epochs) all browser implementations and TensorFlow Python reached the same loss: California Housing $"MSE" = 0.483806$ ($R^2 = 0.6369$), equal to the OLS optimum to six decimals, and Diabetes $"MSE" = 2859.72$ vs. the optimum $2859.70$ ($R^2 = 0.5177$). The slower approach to the optimum on Diabetes is consistent with its larger condition number ($kappa approx 470$ vs. $263$). These quality values were obtained with the correctness harness; timing on real data is reported in Sect.~#link(<sec:wg>)[5.5].

== Training Time and Speed-up

@fig:training and @tab:training report median training times. The native WGSL pipeline is the fastest browser implementation in 10 of 12 configurations; TF.js WebGPU is faster only for $10^4 times 100$ (115.8 vs. 123.5 ms) and $10^5 times 50$ (174.0 vs. 256.6 ms). @tab:speedup summarises the speed-ups: 3.36× (geometric mean) over TF.js WebGPU, 4.64× over WebGL and 19.9× over the single-threaded TF.js CPU back-end, all significant after Holm correction. Against TensorFlow Python on 12 CPU threads, training time is balanced (WebGPU faster in 6 of 12 configurations, geometric mean 0.85×, $p_"Holm" = 0.38$): the CPU wins for small problems, where fixed GPU submission latency dominates, and WebGPU wins for $N gt.eq 10^5$ with small $D$.

#figure(
  image("figures/fig_training_time.png", width: 100%),
  caption: [Median training time (log scale) per configuration. Missing bars are configurations omitted a priori (TF.js CPU for $N dot D dot E > 1.2 times 10^8$; TF.js WebGL for $10^6 times 100$).],
) <fig:training>

#figure(
  include "generated/table_training.typ",
  caption: [Median training time (ms) per implementation; "--" = omitted a priori.],
) <tab:training>

#figure(
  include "generated/table_speedup.typ",
  caption: [Speed-up $S = T_B slash T_"WebGPU"$ across $m$ configurations, Wilcoxon signed-rank tests on log-ratios with Holm correction, and rank-biserial effect size ($r_(r b) > 0$ favours WebGPU). "Total" for TF.js is a partial comparison (deferred upload).],
) <tab:speedup>

== Phase Breakdown, Transfer Cost and Warm-up

@tab:phases decomposes the WGSL runs. For small problems the end-to-end time is dominated by fixed costs: transfer (≈6–8 ms) and read-back (≈8 ms) are comparable to the training itself, largely due to queue synchronisation and inter-process communication in the browser rather than to bandwidth. For large problems the transfer grows with the size of $X$, reaching 250 ms for 191 MiB ($10^6 times 50$) and 1,279 ms for 381 MiB ($10^6 times 100$), which explains why TensorFlow Python, which needs no copy, is faster end-to-end in 10 of 12 configurations (geometric mean 0.59×). GPU timestamps track host-measured training time closely for large problems (e.g. 109.3 vs. 119.0 ms for $10^6 times 2$), while for $10^3 times 2$ only 2.2 of 8.3 ms are spent in kernels, the rest being submission and synchronisation overhead.

#figure(
  include "generated/table_phases.typ",
  caption: [Phase breakdown of the WGSL implementation (medians, ms): initialization, host→device transfer, training (host-synchronised), GPU timestamps, device→host read-back, total, and training ms per epoch.],
) <tab:phases>

Cold starts are expensive for every stack: the first WGSL run on $10^3 times 2$ took 171.8 ms (98.8 ms initialization, mostly shader compilation) versus a 23.8 ms median afterwards; the corresponding warm-up runs took 1,049.7 ms for TF.js WebGPU, 1,354.7 ms for WebGL (shape-specialised shader compilation) and 869.1 ms for TensorFlow Python (graph tracing). Because pipelines are cached per device, the WGSL implementation pays this cost once per session.

== Scalability and Break-even

@fig:scaling shows ms/epoch as a function of $N$ (left) and $D$ (right). For $D = 2$ the WGSL time per epoch grows sub-linearly up to $10^5$ samples (0.08 → 0.25 ms/epoch for a 100× larger problem) because the GPU is under-occupied, and approximately linearly beyond. The CPU baseline grows faster, and the two curves cross between $10^4$ and $10^5$ samples, with an interpolated training break-even at $N^* approx 5.8 times 10^4$ ($D = 2$). Along $D$, the WGSL pipeline is competitive up to $D = 50$, but the multithreaded CPU baseline is faster at $D = 100$ for $N = 10^4$ and $10^6$ (estimated crossings at $D approx 57$ and $D approx 68$ respectively). These break-even values are interpolations between two measured sizes and should be read as estimates.

#figure(
  grid(columns: 2, gutter: 4pt,
    image("figures/fig_scaling_n.png", width: 100%),
    image("figures/fig_scaling_d.png", width: 100%),
  ),
  caption: [Median training ms/epoch versus $N$ for $D = 2$ (left) and versus $D$ for $N = 10^4$, $E = 100$ (right).],
) <fig:scaling>

== Workgroup Size and Real-Data Timing <sec:wg>

The block-size study uses the same pipeline with $W in {32, 64, 128, 256}$ (pipeline-overridable constant), the same data and interleaved (round-robin) execution order to avoid thermal bias. Its correctness has been verified (all sizes produce results within $1.6 times 10^(-7)$ of the float64 reference), but the timing campaign on the test laptop is still pending.

#pending[Run `npm run bench:workgroup` and `npm run bench:real` (plus `python -m python.run_real_datasets --repetitions 10`) on the Intel Iris Xe laptop, then add (a) a table/figure of ms/epoch versus $W$ for the four configurations, discussing occupancy and the $3W dot 4$-byte shared-memory footprint, and (b) a table of real-data training times for the five implementations. Do not use the SwiftShader numbers from `results/automated/container_swiftshader/`, which only validate correctness.]

= Discussion

*Where the native pipeline wins.* Against TensorFlow.js on the same GPU and the same browser, the hand-written pipeline is consistently faster. Three design choices plausibly explain this: the whole epoch loop is encoded into a few command buffers with no host round-trip (TF.js dispatches several kernels per operation and manages tensor lifetimes per step); the gradient is computed by a single fused reduction pass rather than a generic transposed matrix product; and the loss and metrics are produced on the GPU, so only $O(D + E)$ values are read back. The advantage is largest for small and medium problems, where per-kernel overhead dominates.

*Where it does not.* A multithreaded, vectorised CPU library is a strong baseline on a laptop with an integrated GPU: the GPU shares memory bandwidth and thermal budget with the CPU, and the explicit copy of $X$ into a GPU buffer is pure overhead on a unified-memory system. Moreover, our gradient pass reads the residual vector once per parameter ($D + 2$ workgroup rows), so for $D = 100$ residual traffic is comparable to the traffic of $X$ itself; together with under-utilised parallelism along $D$ this is a likely cause of the degradation observed at $D = 100$, and of the anomalous ordering $10^5 times 50$ vs. $10^5 times 100$, which we could not explain conclusively with $n = 3$ repetitions. Tiling several features per workgroup and caching residuals in workgroup memory is a natural optimisation that we leave for future work.

*Threats to validity.* (i) External validity: all timings come from a single integrated GPU and browser; discrete GPUs with dedicated memory may shift break-even points substantially. (ii) Statistical validity: $n = 3$–5 repetitions per configuration limit per-configuration inference; we therefore rely on paired tests across configurations. (iii) Construct validity: TF.js transfer time cannot be isolated, so total-time comparisons with it are partial, and browser timers are quantised. (iv) The Python baseline is CPU-only because no CUDA device was available; a CUDA comparison would require different hardware.

#pending[Expand the discussion with the workgroup-size and real-data timings once measured, and state whether they confirm or contradict the hypotheses above.]

= Conclusions and Future Work

We implemented multivariate linear regression trained by full-batch gradient descent entirely in WGSL compute shaders, with no machine-learning library in the GPU path, and verified it numerically against float64 references and four independent implementations (MSE agreement within $10^(-8)$). On an integrated Intel Iris Xe GPU the native pipeline outperforms TensorFlow.js — 3.4× over its WebGPU back-end and 4.6× over WebGL in geometric mean training time — showing that explicit control of buffers, workgroups and command submission pays off in the browser. Against a multithreaded TensorFlow CPU baseline the GPU only breaks even in training time from roughly $6 times 10^4$ samples ($D = 2$) and loses end-to-end once host-to-device transfer is included, a reminder that GPU acceleration on unified-memory laptops must amortise transfer costs over many epochs.

Future work includes: completing the workgroup-size study on real hardware; feature-tiled gradient kernels that reuse residuals in shared memory; mini-batch and stochastic variants that avoid re-uploading data; experiments on discrete GPUs and a CUDA baseline; and extending the pipeline to logistic regression and small neural networks.

*Reproducibility.* Source code, data generators, raw CSV files, analysis scripts and the automated harness are available at #link("https://github.com/dannakgtrz/proyecto_final")[`github.com/dannakgtrz/proyecto_final`].
