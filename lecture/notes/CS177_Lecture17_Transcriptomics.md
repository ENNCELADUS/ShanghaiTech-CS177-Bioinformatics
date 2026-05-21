# CS177 Lecture 17: Transcriptomics / 转录组学

## One-pass summary / 一遍速览
- Transcriptomics / 转录组学围绕 gene expression / 基因表达的意义、测量与分析；本讲从 mRNA high-throughput measurement 讲到 bulk RNA-seq、single-cell RNA-seq、autoencoder denoising 和 spatial transcriptomics。
- DNA 使用 G/A/T/C，RNA 使用 G/A/U/C，其中 $U$ 是 uracil；gene expression 可在多个阶段被调控，但 primary control 通常在 transcription level。
- High-throughput RNA abundance study 常改变 individuals、strains、cell types、environmental conditions、disease states 等，测量 thousands of genes/exons/transcribed sequences 的 RNA quantities。
- 研究 mRNA 的技术包括 cDNA libraries、microarrays 和 RNA-seq；low-throughput methods 如 Northern blots/PCR 虽慢，但可作为 validation gold standards。
- Microarray 用 complementary probes 和 hybridization 测 gene transcripts，依赖已知 gene sequences；RNA-seq 同样量化 transcript levels，但可测 essentially all transcripts、dynamic range 更广，并识别 novel transcripts、isoforms 和 alternative splicing events。
- Generic RNA-seq protocol: sample RNA -> fragmentation -> RNA fragments -> reverse transcription + amplification -> cDNA fragments -> sequencing machine -> reads。
- RNA-seq data analysis 任务包括 assembly、quantification 和 differential expression；quantification 基本步骤是 align reads、count reads per transcript、convert counts to relative expression levels。
- RNA-seq workflow 包括 experimental design/RNA acquisition/data acquisition、mapping、summarization、normalization、differential expression testing、interpretation/systems biology、validation。
- Alternative splicing 在几乎所有 human genes 中发生，用于产生 mRNA/protein isoforms；它调控 gene function，aberrant splicing 是 human diseases 的重要原因。
- Bulk RNA-seq 会把 tissue 中不同 cell types 的 expression 平均掉，mask cellular heterogeneity；scRNA-seq 的动机是揭示 single-cell/subpopulation expression variability。
- scRNA-seq workflow: sequence reads -> generate count matrix -> QC/filter cells -> clustering/integration -> marker identification -> trajectory analysis、DE of cell types or genes、custom analyses。
- scRNA-seq count matrix 通常是 genes $\times$ cells，$m$ genes 约 10K 且有 dropout，$n$ cells 约 10K 或更多；主要挑战包括 batch effects、dropout events、curse of dimensionality 和 cell identity assignment。
- DCA (deep count autoencoder) 用 ZINB (zero-inflated negative binomial) loss denoise scRNA-seq count data；输出参数包括 denoised mean $\mu$、dispersion $\theta$、dropout $\pi$。
- scVI 是 VAE framework，可做 batch correction、visualization、clustering、differential expression，并显式建模 library size 和 batch effects。
- Spatial transcriptomics 量化大量 genes 的 mRNA expression，同时保留 tissues/cells 的 spatial context；image-based methods 分辨率高但 genes 少，sequencing-based methods genes 多但 spatial resolution 有限。

## Core concepts / 核心概念
### DNA, RNA, and gene expression / DNA、RNA 与基因表达
- 定义 Definition: Gene expression 是 genetic information 被转录/翻译并产生功能产物的过程；本讲聚焦 transcription 和 RNA abundance measurement。
- 解释 Explanation: DNA 的 bases 是 G/A/T/C；RNA 的 bases 是 G/A/U/C，其中 $U$ = uracil。Gene expression 可在多个阶段调控，但一般 primary control 位于 transcription。
- 符号/公式 Symbols / formulas: DNA: $G,A,T,C$；RNA: $G,A,U,C$。
- 例子 Example: 讲义提到 Crick and Watson 在 1953 年发现 DNA double helix；Crick further helped elucidate genetic code and proposed tRNA。
- 易混/考点 Common confusion / test cue: Transcriptomics 测的是 RNA/transcription 层面的表达，不等同于直接测 protein abundance。

![DNA and RNA basics](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p004.png>)

![Regulation of gene expression](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p005.png>)

### High-throughput RNA abundance measurement / 高通量 RNA 丰度测量
- 定义 Definition: High-throughput RNA abundance measurement 是同时测量 thousands of genes/exons/transcribed sequences 的 RNA quantities。
- 解释 Explanation: Common study 中可变因素包括 individuals、strains、cell types、environmental conditions、disease states 等。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 条件 A 与条件 B 下可有 biological replicates，并分别从样本生成 cDNA 进行高通量表达测量。
- 易混/考点 Common confusion / test cue: High-throughput 技术输出大量 genes 的表达数据，但 low-throughput Northern blots/PCR 仍可作为 trusted gold standards 做 validation。

![High-throughput RNA abundance study](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p006.png>)

![Gene expression measured with high-throughput technologies](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p008.png>)

### mRNA measurement technologies / mRNA 测量技术
- 定义 Definition: mRNA study 的三类技术包括 complementary DNA (cDNA) libraries、microarrays 和 RNA-seq。
- 解释 Explanation: Microarrays 依赖 probes 与 target transcripts 的 complementary hybridization；RNA-seq 直接通过 sequencing reads 量化 transcript levels。
- 符号/公式 Symbols / formulas: Probe = DNA sequence complementary to a certain gene。
- 例子 Example: Affymetrix platform 是 microarray example；Northern blots/PCR 是 low-throughput but gold-standard validation techniques。
- 易混/考点 Common confusion / test cue: Microarray requires knowledge of gene sequences；RNA-seq 可识别 novel transcripts and transcript isoforms。

![mRNA study technologies](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p007.png>)

### Microarrays / 微阵列
- 定义 Definition: Microarray 用固定在芯片 spot 上的 probes 检测特定 gene 的 transcripts。
- 解释 Explanation: Each spot has probes for a certain gene；probe 与 transcript 互补杂交；spot light intensity/color 代表样本中该 gene transcript 数量。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 对某个 gene 的 probe spot 越亮，表示该 sample 中对应 transcripts 越多。
- 易混/考点 Common confusion / test cue: Microarray 只能测预先选在 array surface 上的 targets；RNA-seq 可测 essentially all transcripts。

![Microarray transcription measurement](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p009.png>)

### RNA-seq / RNA 测序
- 定义 Definition: RNA-seq quantifies RNA transcript levels using sequencing reads。
- 解释 Explanation: 它完成与 microarrays 相同的目标，但更 revolutionary，因为可测 essentially all RNA transcripts、dynamic range broader、能识别 novel transcripts/isoforms，并能 quantify alternative splicing events。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 如果一个 transcript isoform 没有被 microarray probe 预先设计覆盖，RNA-seq 仍可能通过 reads 支持其识别。
- 易混/考点 Common confusion / test cue: RNA-seq 不是只做 expression count；也可用于 transcript assembly、isoform discovery 和 alternative splicing quantification。

![RNA-seq advantages over microarrays](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p010.png>)

### Generic RNA-seq protocol / 通用 RNA-seq 实验流程
- 定义 Definition: Generic RNA-seq protocol 将 sample RNA 转化为 sequencing reads。
- 解释 Explanation: 流程为 sample RNA 经 fragmentation 成 RNA fragments，再 reverse transcription + amplification 成 cDNA fragments，最后由 sequencing machine 产生 reads。
- 符号/公式 Symbols / formulas: RNA $\rightarrow$ RNA fragments $\rightarrow$ cDNA fragments $\rightarrow$ reads。
- 例子 Example: Slide 中 reads 例子包括 `CCTTCNCACTTCGTTTCCCAC` 等短序列片段。
- 易混/考点 Common confusion / test cue: RNA-seq reads 通常不是完整 transcript；后续 analysis 需要 mapping、summarization、normalization 等步骤。

![Generic RNA-seq protocol](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p011.png>)

### RNA-seq analysis workflow / RNA-seq 数据分析流程
- 定义 Definition: RNA-seq data analysis workflow 从 experimental design 到 validation，将 reads 转为 biological interpretation。
- 解释 Explanation: 主要步骤包括 experimental design/RNA acquisition/data acquisition、mapping、summarization、normalization、differential expression testing、interpretation/systems biology、validation。
- 符号/公式 Symbols / formulas: Differential expression testing 可使用 Poisson test 或 negative binomial test；normalization 包括 between sample normalization 和 within sample normalization。
- 例子 Example: Mapping 使用 BWA/Bowtie/SOAP2 或 PerM/SHRiMP/BFAST/ELAND；splice junction 可 map to junction library from annotation 或 de novo junction library，相关软件 SplitSeek/Tophat。
- 易混/考点 Common confusion / test cue: Mapping 之后得到 reads aligned to reference genome；summarization 才形成 table of counts；DE testing 输出 differentially expressed genes list。

![RNA-seq analysis workflow part 1](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p012.png>)

![RNA-seq analysis workflow part 2](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p013.png>)

### RNA-seq analysis tasks / RNA-seq 分析任务
- 定义 Definition: RNA-seq analysis tasks 包括 assembly、quantification 和 differential expression。
- 解释 Explanation: Assembly 从 reads 重建 full-length transcript sequences；quantification 估计 transcripts relative abundances，即 gene expression level；differential expression 判断两个样本间哪些 transcripts abundances different。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Quantification 给定 RNA-seq reads and transcript sequences，输出 relative transcript abundances。
- 易混/考点 Common confusion / test cue: Assembly 是重建 transcript sequence；quantification 是估计 abundance；differential expression 是比较两个样本之间 abundance differences。

![Tasks with RNA-seq data analysis](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p014.png>)

### Quantification algorithms / 表达量定量算法
- 定义 Definition: RNA-seq quantification algorithms 将 reads 转换为 relative expression levels。
- 解释 Explanation: 基本步骤是 align reads against reference transcript sequences，count reads aligning to each transcript，再 convert read counts into relative expression levels。
- 符号/公式 Symbols / formulas: Read counts $\rightarrow$ relative expression levels。
- 例子 Example: 给定 transcript reference set 后，一个 transcript 上 aligned reads 越多，其 estimated abundance 往往越高，随后还需 normalization。
- 易混/考点 Common confusion / test cue: Raw count 不是最终 expression level；还要转换和归一化。

![Basic quantification steps](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p015.png>)

### Alternative splicing / 可变剪接
- 定义 Definition: Alternative splicing 指同一 gene 可通过不同剪接方式产生不同 mRNA and protein isoforms。
- 解释 Explanation: 讲义强调 almost all human genes undergo alternative splicing；它对 regulation of gene function 重要，aberrant splicing 是 major cause of human diseases。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: RNA-seq 可 quantify alternative splicing events，这是相对 microarray 的重要优势之一。
- 易混/考点 Common confusion / test cue: Alternative splicing 改变的是 transcript/isoform 结构，不只是总 gene-level expression 的高低。

![Alternative splicing diagram](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p016.png>)

![Alternative splicing prevalence and importance](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p017.png>)

### Downstream analyses / RNA-seq 下游分析
- 定义 Definition: Downstream analyses 是在 expression matrix/counts 基础上做维度缩减、差异表达、聚类、分类等解释性分析。
- 解释 Explanation: PCA 可 reduce dimensionality、feature selection、identify groups、visualization、identify outliers；clustering 可形成 genes 或 samples 的 dendrogram。
- 符号/公式 Symbols / formulas: PCA = principal component analysis。
- 例子 Example: Slide 展示基于 Euclidean distances between genes(row) or samples(column) 的 hierarchical clustering dendrograms。
- 易混/考点 Common confusion / test cue: PCA/cluster/classification 是下游分析，不是测序实验本身。

![RNA-seq downstream analyses](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p018.png>)

### Bulk RNA-seq heterogeneity issue / Bulk RNA-seq 的异质性问题
- 定义 Definition: Bulk RNA-seq heterogeneity issue 指 bulk sample 中不同 cell types/subpopulations 的 expression profiles 被平均，导致 cellular heterogeneity 被 mask。
- 解释 Explanation: Single-cell analysis 分离单个细胞，可看到 each cell type has distinct expression profile，并揭示 subpopulation expression variability；bulk analysis 只得到 average gene expression。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 同一 tissue 内有多种颜色的 cell types；single-cell branch 可分群，bulk branch 只给一个平均表达柱状图。
- 易混/考点 Common confusion / test cue: scRNA-seq 的核心 motivation 是解决 bulk average 掩盖 cellular heterogeneity 的问题。

![Heterogeneity issue in bulk RNA-seq](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p020.png>)

### scRNA-seq scale and experiment / 单细胞 RNA-seq 规模与实验
- 定义 Definition: scRNA-seq measures transcriptomes at single-cell resolution，技术规模在过去十年随新 protocols/methods 快速扩大。
- 解释 Explanation: 讲义指出 scRNA-seq methods and protocols 仍是 active area of research，key technologies allowed jumps in scales。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 10x Genomics single-cell gene expression 是讲义给出的 scRNA-seq experiment example。
- 易混/考点 Common confusion / test cue: scRNA-seq 的 cell number scale 随技术进步增加；大规模数据带来 batch effects、dropout、dimension 等计算挑战。

![Scales of scRNA-seq experiments](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p021.png>)

![Example of scRNA-seq experiment](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p022.png>)

### scRNA-seq analysis workflow / scRNA-seq 数据分析流程
- 定义 Definition: scRNA-seq workflow 将 sequencing reads 转成 count matrix，并进行 QC、integration、clustering、marker identification 和下游分析。
- 解释 Explanation: 图中流程为 sequence reads -> generate count matrix -> QC/filter cells using quality metrics -> clustering of filtered counts；integration 可接入 clustering；marker identification 后可做 trajectory analysis、DE of cell types or genes between sample groups、custom analyses。
- 符号/公式 Symbols / formulas: DE = differential expression。
- 例子 Example: Marker identification 之后可比较 sample groups 中 cell types 或 genes 的 differential expression。
- 易混/考点 Common confusion / test cue: QC/filter cells 发生在 clustering 前；integration 用于合并/校正数据再参与 clustering。

![Toy data example for scRNA-seq QC](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p023.png>)

![Workflow of scRNA-seq data analysis](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p024.png>)

### scRNA-seq count matrix / scRNA-seq 计数矩阵
- 定义 Definition: scRNA-seq count matrix 以 genes 为行、cells 为列记录 expression counts。
- 解释 Explanation: 单个数据集中，$m$ 是 genes 数量，scale of 10K，并伴随 dropout；$n$ 是 cells 数量，scale of 10K or more，dynamic range；$n$ 会随更多数据、研究和技术改进增加。
- 符号/公式 Symbols / formulas: Matrix shape: genes $G_1,\ldots,G_m$ by cells $C_1,\ldots,C_n$。
- 例子 Example: Toy matrix 中 $G_1$ 在 $C_1,C_2,C_3$ 的 counts 为 2、5、0；$G_m$ 在某些 cells 为 0，在 $C_n$ 可为 3000。
- 易混/考点 Common confusion / test cue: 0 count 不一定表示真实无表达；scRNA-seq 中可能是 dropout。

![scRNA-seq count matrix](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p025.png>)

### Batch effects / 批次效应
- 定义 Definition: Batch effects 指不同 batches 中 gene expression 系统性不同，而这种差异来自实验/技术因素而非 biology。
- 解释 Explanation: 大型 scRNA-seq experiments 往往分批生成，可能在不同时间、不同操作者、多个 labs、不同 cell dissociation/handling protocols、library-preparation technologies、sequencing platforms 下完成。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 两批数据因 library-preparation technologies 不同而系统性偏移，可能 mask underlying biology 或 introduce spurious structure。
- 易混/考点 Common confusion / test cue: Batch removal may not necessarily help；需要 careful interactive sanity check。

![Batch effects in scRNA-seq](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p026.png>)

### Dropout events / Dropout 事件
- 定义 Definition: Dropout events 是 scRNA-seq 中 spurious zero expression values。
- 解释 Explanation: 它们来自 small numbers of RNA molecules in single cell 和 stochastic nature of transcriptional process；technical limitations 导致的 dropouts 会 confound downstream analysis。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 某 gene 在某 cell 中本有表达，但测序/捕获失败导致 count matrix 中出现 0。
- 易混/考点 Common confusion / test cue: 这里的 dropout 是 scRNA-seq 的 false zero，不是 deep learning 中防止 overfitting 的 dropout regularization。

![Dropout events definition](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p027.png>)

![Dropout events confound downstream analysis](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p028.png>)

### Curse of dimensionality and dimension reduction / 维度灾难与降维
- 定义 Definition: Curse of dimensionality 指 high-dimensional space 中 data points 变 sparse，distance measures 失效，nearest neighbor 概念不清。
- 解释 Explanation: scRNA-seq gene expression space 维度很高；增加数据可缓解但受技术限制，更可行方案是 dimensionality reduction。
- 符号/公式 Symbols / formulas: Distance example: Euclidean distance。
- 例子 Example: 在高维表达矩阵中直接用 Euclidean distance 找 nearest neighbor 可能不可靠，因此使用 PCA/UMAP/t-SNE 等降维方法。
- 易混/考点 Common confusion / test cue: 降维是为了缓解高维稀疏和距离失效，不只是为了画图好看。

![Curse of dimensionality in scRNA-seq](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p029.png>)

![Dimension reduction methods](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p030.png>)

### Clustering and cell identity assignment / 聚类与细胞身份注释
- 定义 Definition: Clustering groups cells by expression similarity；cell identity assignment uses marker genes and prior knowledge to label clusters。
- 解释 Explanation: Marker gene analysis for each cluster；interactively assign identity based on prior knowledge。Marker gene criteria include average expression difference between clusters and percentage of cells with positive expression。
- 符号/公式 Symbols / formulas: KNN = K-nearest neighbor graph。
- 例子 Example: 用 KNN graph 聚类后，为每个 cluster 找 marker genes，再根据已知 marker 判断 cell identity。
- 易混/考点 Common confusion / test cue: Cluster label 不是模型自动保证的 biological identity；通常需要 marker genes 和 domain/prior knowledge。

![Clustering and cell identity assignment](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p031.png>)

### Seurat / 常用 scRNA-seq 工具
- 定义 Definition: Seurat 是讲义列出的 popular scRNA-seq analysis tool。
- 解释 Explanation: 本页主要作为工具示例，引用 Butler et al. 2018 和 Hao et al. 2021。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Seurat 可对应前面 workflow 中 QC、integration、clustering、marker identification 等 scRNA-seq 分析任务。
- 易混/考点 Common confusion / test cue: Seurat 是工具名；不要把它和某个特定统计模型混淆。

![Seurat tool example](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p032.png>)

### Autoencoder for scRNA-seq / 用于 scRNA-seq 的自编码器
- 定义 Definition: Autoencoder 是一种 deep learning method，在 scRNA-seq 中常用于 data processing and analysis，尤其是 denoising。
- 解释 Explanation: Recap slide 展示 autoencoder 将 input 通过 encoder 映射到 latent/bottleneck representation，再经 decoder 重建 output。
- 符号/公式 Symbols / formulas: Encoder $\rightarrow$ bottleneck/latent layer $\rightarrow$ decoder。
- 例子 Example: DCA 是 autoencoder-based method for denoising scRNA-seq datasets。
- 易混/考点 Common confusion / test cue: Autoencoder 的关键不是简单压缩，而是学习能恢复/去噪数据的 representation。

![Recap of autoencoder](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p034.png>)

### DCA / Deep count autoencoder
- 定义 Definition: DCA is an autoencoder-based method for denoising scRNA-seq datasets。
- 解释 Explanation: DCA 使用 ZINB (zero-inflated negative binomial) loss function；blue nodes 表示 negative binomial distribution mean $\mu$，是 denoised data 的主要输出；green nodes 表示 dispersion $\theta$；red nodes 表示 dropout $\pi$。
- 符号/公式 Symbols / formulas: $\mu$ = denoised mean；$\theta$ = dispersion；$\pi$ = dropout probability/component。
- 例子 Example: 输入 count matrix 后，DCA 经过 encoder/bottleneck/decoder 输出 denoised expression heatmap。
- 易混/考点 Common confusion / test cue: DCA 的输出不是单一重建矩阵；它显式输出 ZINB 参数 $\mu,\theta,\pi$。

![DCA architecture and ZINB parameters](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p035.png>)

### DCA noise model and ZINB / DCA 噪声模型与 ZINB
- 定义 Definition: ZINB distribution models highly sparse and overdispersed count data in scRNA-seq。
- 解释 Explanation: ZINB mixture has two components: point mass at zero for excess zero values, and negative binomial component for count distribution。
- 符号/公式 Symbols / formulas:
  $$NB(x;\mu,\theta)=\frac{\Gamma(x+\theta)}{\Gamma(\theta)}\left(\frac{\theta}{\theta+\mu}\right)^\theta\left(\frac{\mu}{\theta+\mu}\right)^x$$
  $$ZINB(x;\pi,\mu,\theta)=\pi\delta_0(x)+(1-\pi)NB(x;\mu,\theta)$$
- 例子 Example: Excess zeros 来自 dropout；overdispersed counts 用 negative binomial component 表示。
- 易混/考点 Common confusion / test cue: ZINB = zero-inflated part + NB count part；只用 MSE loss 可能无法适配 high dropout noise。

![DCA ZINB noise model](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p036.png>)

### Geometric view of DCA denoising / DCA 去噪几何视角
- 定义 Definition: DCA denoising maps measurement-corrupted data points back onto the data manifold。
- 解释 Explanation: Red arrows 表示 corruption process including dropout events 将 data points $x_j$ 推离 data manifold；green arrows 表示 autoencoder 学会把 corrupted points $\tilde{x}_j$ 映射回 manifold。
- 符号/公式 Symbols / formulas: $x_j$ = original/data point；$\tilde{x}_j$ = measurement-corrupted data point。
- 例子 Example: scRNA-seq dropout 造成表达矩阵中 false zeros，DCA 尝试把这些噪声点拉回合理表达流形。
- 易混/考点 Common confusion / test cue: Denoising 不是任意平滑；讲义强调要根据 scRNA-seq noise model 选择合适 loss。

![Geometric view of DCA denoising](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p037.png>)

### Count-based loss function / 计数型损失函数
- 定义 Definition: Count-based loss function 是针对 scRNA-seq count noise 特性的损失函数。
- 解释 Explanation: Slide 问题是 high dropout noise simulated data 中是否需要 count-based loss 识别 cell types；MSE-based autoencoder was unable to recover cell types；authors claimed specialized count loss is necessary。
- 符号/公式 Symbols / formulas: MSE = mean squared error；ZINB loss 是 count-based loss example。
- 例子 Example: DCA 使用 ZINB loss 适配 sparse/overdispersed count data，而不是简单 MSE。
- 易混/考点 Common confusion / test cue: Tip: adapt a typical loss function to appropriate noise models for scRNA-seq data。

![Count-based loss function is necessary](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p038.png>)

### DCA benefit / DCA 的一个收益
- 定义 Definition: DCA denoising can increase protein and RNA co-expression。
- 解释 Explanation: 讲义把 increased protein and RNA co-expression 作为使用 DCA 的一个 benefit。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: DCA denoised expression 可使 RNA expression 与 protein signal 更一致。
- 易混/考点 Common confusion / test cue: 该页只给出一个具体 benefit，不代表 DCA 解决所有 scRNA-seq 问题。

![DCA increases protein and RNA co-expression](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p039.png>)

### VAE and scVI / 变分自编码器与 scVI
- 定义 Definition: scVI is a flexible VAE framework for single-cell transcriptomics。
- 解释 Explanation: scVI 可用于 batch correction、visualization、clustering、differential expression；它是 probabilistic approach for normalization and multi-task analysis，提供 posterior estimates for distributional parameters，并 explicitly model library size and batch effects。
- 符号/公式 Symbols / formulas: VAE = variational autoencoder。
- 例子 Example: 同一 scRNA-seq dataset 可用 scVI 同时做 batch correction 和 clustering/DE 相关分析。
- 易混/考点 Common confusion / test cue: scVI 与 DCA 都属于 autoencoder/deep generative modeling 方向，但 scVI 强调 probabilistic framework 和 multi-task analysis。

![VAE and scVI framework](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p040.png>)

### Spatial transcriptomics / 空间转录组学
- 定义 Definition: Spatial transcriptomics attempts to quantify mRNA expression of large numbers of genes within the spatial context of tissues and cells。
- 解释 Explanation: 它不仅提供 transcriptomics data，还保留 cells in tissue 的 positional context。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Spatial transcriptomics 可在 tissue map 上标出不同位置的 gene expression patterns。
- 易混/考点 Common confusion / test cue: Spatial transcriptomics 与 scRNA-seq 的关键差别是保留 spatial location context。

![What is spatial transcriptomics](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p044.png>)

![Brief history of spatial transcriptomics](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p045.png>)

### Three RNA sequencing techniques / 三类 RNA 测序技术对比
- 定义 Definition: Bulk RNA-seq、single-cell RNA-seq 和 spatial transcriptomics 是讲义比较的三类 RNA sequencing techniques。
- 解释 Explanation: Bulk RNA-seq measures average gene expression from tissue mRNAs；single-cell RNA-seq enables access to transcriptomes of thousands of single cells；spatial transcriptomics provides transcriptomics data and positional context。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 在 tissue heterogeneity 问题中，bulk 给平均表达，single-cell 给细胞级表达，spatial 还给组织位置。
- 易混/考点 Common confusion / test cue: Single-cell 有 cell identity resolution，但不一定保留原始 tissue spatial context；spatial transcriptomics 保留 positional context。

![Three RNA sequencing techniques](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p046.png>)

### Spatial transcriptomics methods / 空间转录组学方法类型
- 定义 Definition: Spatial transcriptomics methods 可分为 image-based methods 和 sequencing-based methods。
- 解释 Explanation: Image-based methods profile a few genes at high spatial resolution (single molecular level) and high sensitivity；sequencing-based methods profile many genes with limited spatial resolution。
- 符号/公式 Symbols / formulas: Image-based resolution example: $<100$ nm；sequencing-based resolution example: $>10\mu m$。
- 例子 Example: Image-based examples: MERSCOPE (based on MERFISH, $<100$ nm, hundreds genes), Xenium；sequencing-based examples: Visium (10x Genomics, $55\mu m$, 18000 genes), GeoMX。
- 易混/考点 Common confusion / test cue: Image-based = high spatial resolution but fewer genes；sequencing-based = many genes but lower spatial resolution。

![Two types of spatial transcriptomics methods](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p047.png>)

### Spatial transcriptomics applications and graph modeling / 空间转录组应用与图建模
- 定义 Definition: Spatial transcriptomics applications include spatial clustering and cell type identification using spatial locations and expression profiles。
- 解释 Explanation: Graph modeling 中 each node corresponds to a spatial location；two nodes are connected if they have proximate locations or similar expression profiles。
- 符号/公式 Symbols / formulas: Graph node = spatial location；edge = proximity or expression-profile similarity。
- 例子 Example: Cell type identification 被表示为 spatial clustering problem，可将 tissue spots/locations 建成 graph 后分析。
- 易混/考点 Common confusion / test cue: 空间分析不仅看表达相似，还看位置邻近关系。

![Applications of spatial transcriptomics](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p048.png>)

![Cell type identification with graph modeling](<assets/CS177_Lecture17_Transcriptomics/CS177_Lecture17_Transcriptomics-p049.png>)
