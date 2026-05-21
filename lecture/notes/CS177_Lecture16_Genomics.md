# CS177 Lecture 16: Genomics / 基因组学

## One-pass summary / 一遍速览
- Genome / 基因组是一个 organism 的 complete set of DNA；human genome 约有 3 billion DNA base pairs，每个体细胞几乎都有完整拷贝。
- Genomics / 基因组学研究 genome 的 structure、function、evolution、mapping 和 editing；functional genomics 进一步研究 genes 与 intergenic regions 如何参与 biological processes。
- DNA sequencing 是“read DNA”的技术；讲义覆盖 Sanger、NGS、PacBio、Nanopore，并重点比较 Illumina short-read NGS 与 third-generation sequencing (TGS, long-read sequencing)。
- Illumina sequencing 的短 read length 约 150 bases，优势是 fast、low cost per base、large throughput、高 accuracy、无需 gel electrophoresis，且适合 resequencing。
- TGS/long-read sequencing 直接 sequencing single DNA molecule，不打断/扩增 DNA；代表技术是 PacBio SMRT 与 Oxford nanopore；优势是 long reads、single-molecule real-time、可检测 DNA modifications，挑战是 high error rates。
- Genomics data resources 包括 ENCODE、CCLE/DepMap、ICGC/TCGA Pan-Cancer、COSMIC、Human Cell Atlas 和 metagenomics 相关资源。
- Major genomics data format 包括 FASTA、sequencing raw reads/FASTQ、mapping file/SAM/BAM、BED format、network、matrix format。
- GWAS / genome-wide association study 用 SNP markers 识别 disease loci；核心是逐个 SNP 测试 genotype 与 phenotype 的 association。
- GWAS 常涉及 500k-4m SNPs；需要 QC、logistic/linear regression、population substructure control、Q-Q/Manhattan plots、多重检验校正。
- Manhattan plot 用 SNP genomic locations 展示 GWAS findings，纵轴常用 $-\log_{10}(P\text{-value})$，高峰突出 signals of interest。
- Odds ratio (OR) 衡量 effect size / association strength；GWAS 常报告相对 low-risk allele/genotype 的 OR 和 p-value。
- DNA language models 把 genome 视作由 A/T/C/G 构成的 biological text；Nucleotide Transformer (NT) 是 BERT-like Transformer，用 MLM 任务在 massive genome data 上预训练。
- NT 可做 gene element recognition、variant effect prediction，并可与 specialized models 比较；Evo 2 被讲义列为 2025 state-of-the-art，强调 100M+ species、zero-shot prediction、longer context 和 multi-omics integration。
- DeepBind appendix 展示 deep learning in genomics：TFs bind specific DNA sequences；motif discovery 可用 aligned sequences/profile matrix；CNN 将 DNA sequence 表示为 2D matrix 并用 convolution 提取 invariant features。

## Core concepts / 核心概念
### Central dogma and DNA basics / 中心法则与 DNA 基础
- 定义 Definition: Modern biology 的 central dogma 描述细胞中遗传信息流；本讲用 DNA double helix、A:T、C:G 和 phosphate backbone 作 genomics 背景。
- 解释 Explanation: DNA 碱基配对关系是 A:T、C:G；DNA sequencing 和 genome analysis 都建立在读取这些 base letters 的基础上。
- 符号/公式 Symbols / formulas: $A:T$，$C:G$。
- 例子 Example: Human genome 可被看作由 A、T、C、G 组成的约 3 billion base pairs 文本。
- 易混/考点 Common confusion / test cue: 这里的 central dogma 是 genomics 背景；后续 DNA language model 把 genome 当 text，是这个 “letters” 视角的 AI 延伸。

![Central dogma and DNA double helix](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p004.png>)

### Genome and genomics / 基因组与基因组学
- 定义 Definition: Genome 是一个 organism 的 complete set of DNA；genomics 是研究 genomes 的 structure、function、evolution、mapping 和 editing 的 interdisciplinary field。
- 解释 Explanation: Human genome 约 3 billion DNA base pairs；讲义强调几乎每个体细胞都含有完整 human genome copy。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Human genome 中的 “letters” 指 DNA base pairs，可作为 sequencing 和 DNA language models 的输入对象。
- 易混/考点 Common confusion / test cue: Genome 是对象；genomics 是研究 genome 的学科。

![Genome and genomics definitions](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p005.png>)

### DNA sequencing technologies / DNA 测序技术
- 定义 Definition: DNA sequencing 是读取 DNA sequence 的技术集合。
- 解释 Explanation: 讲义列出 Sanger、NGS、PacBio、Nanopore；后续重点讲 NGS/Illumina 和 TGS/long-read sequencing。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Sanger、PacBio、NGS、Nanopore 是本讲要求能 name 的 sequencing technology examples。
- 易混/考点 Common confusion / test cue: PacBio 和 Nanopore 在本讲中作为 representative TGS technologies；NGS slide 上方说明信息较旧，before 2018。

![DNA sequencing technologies](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p007.png>)

### Illumina NGS / Illumina 二代测序
- 定义 Definition: Illumina sequencing 是 next-generation sequencing (NGS) 的代表性 short-read sequencing 技术。
- 解释 Explanation: Disadvantage 是 short read length，约 150 bases；advantages 是 very fast、low cost per base、large throughput up to 1 gigabase/experiment、适合 resequencing、无需 gel electrophoresis、high accuracy。
- 符号/公式 Symbols / formulas: Read length $\sim 150$ bases；throughput up to $1$ gigabase/experiment。
- 例子 Example: 由于 short reads，Illumina 适合 resequencing；all four bases are present at each cycle with sequential addition of dNTPs，因此 homopolymers can be accurately read。
- 易混/考点 Common confusion / test cue: Short read 是 Illumina 的 limitation，但也使其适合 resequencing；不要只记成缺点。

![Illumina NGS advantages and disadvantages](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p009.png>)

### Third-generation sequencing (TGS) / 三代长读长测序
- 定义 Definition: TGS is also known as long-read sequencing。
- 解释 Explanation: Second-generation sequencing (SGS) 将 DNA fragmented into tiny bits、amplified and sequenced；TGS 不打断或扩增 DNA，而是 direct sequencing single DNA molecule。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Representative TGS technologies 包括 PacBio SMRT (single molecule real-time) sequencing 和 Oxford nanopore sequencing。
- 易混/考点 Common confusion / test cue: TGS 的主要挑战是 high error rates，原因是 molecular machinery instability；优势是 longer reads、single molecule real-time sequencing、DNA modification detection、高速度和更好的 transcript detection/mRNA abundance estimation。

![TGS strengths challenges and technologies](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p011.png>)

![TGS technology comparison overview](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p012.png>)

### Sequencing cost and human genome completion / 测序成本与人类基因组完成
- 定义 Definition: DNA sequencing cost 在过去十年中下降速度超过 Moore's Law；human genome 从 draft 到 complete 约经历 20 年。
- 解释 Explanation: 讲义将 2001 human genome draft 与 2022 complete sequence of a human genome 对比，用来说明 genomics 技术和资源积累的历史进展。
- 符号/公式 Symbols / formulas: 关键年份：2001 draft；2022 complete sequence。
- 例子 Example: 2001 有 International Human Genome Consortium 与 Venter 等人的 human genome sequence 论文；2022 Science 发表 complete sequence。
- 易混/考点 Common confusion / test cue: “测完一个 human genome draft”和“complete sequence”不是同一件事；讲义强调两者相隔 20 年。

![Sequencing cost dropped faster than Moore's Law](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p013.png>)

![Human genome draft to complete sequence](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p015.png>)

### Major genomics data formats / 主要基因组数据格式
- 定义 Definition: Genomics analysis 使用多种格式表示 sequence、raw reads、mapping、interval、network 和 matrix 数据。
- 解释 Explanation: 讲义列出 FASTA、sequencing raw reads、mapping file、BED format、network、matrix format。
- 符号/公式 Symbols / formulas: FASTA 通常有 header line 和 sequence；FASTQ/raw reads 还带 quality line；mapping file 图中用 `samtools view` 展示 BAM/SAM-like alignment 信息；BED 表示 genomic intervals。
- 例子 Example: BED 示例行以 `chr1` 起始，后接 start/end 和 peak 信息；matrix format 示例用 gene ID 和 Reads_T1/Reads_C1 等列表示 quantification。
- 易混/考点 Common confusion / test cue: FASTA 存序列；raw reads/FASTQ 存测序读段和质量；mapping file 存 alignment；BED 存 genomic regions/peaks；matrix 存 quantified features。

![Major genomics data formats](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p016.png>)

### Functional genomics / 功能基因组学
- 定义 Definition: Functional genomics studies how genes and intergenic regions of the genome contribute to different biological processes。
- 解释 Explanation: 它把 genomics 数据连接到 biological processes；bioinformatics tools 会随着 biotech 发展而演化。
- 符号/公式 Symbols / formulas: 讲义列出工具演化方向：Sequence、Quantification、Interaction、Association and causality。
- 例子 Example: ENCODE 是 functional genomics 相关资源，讲义后续展示 model organisms 的 ENCODE。
- 易混/考点 Common confusion / test cue: Functional genomics 不只看 genes，也看 intergenic regions。

![Functional genomics and bioinformatics tools](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p017.png>)

### Genomics data resources / 基因组学数据资源
- 定义 Definition: Genomics data resources 是为 genomics/functional genomics/cancer genomics/cell atlas/metagenomics 提供数据和参考图谱的平台或项目。
- 解释 Explanation: 讲义列出 ENCODE on model organisms、CCLE on cancer cell lines、ICGC/TCGA Pan-Cancer Analysis of Whole Genomes、COSMIC、Human Cell Atlas、metagenomics resources。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Human Cell Atlas mission 是 create comprehensive reference maps of all human cells，作为理解 human health 和 diagnosing、monitoring、treating disease 的基础。
- 易混/考点 Common confusion / test cue: CCLE/DepMap 是 cancer cell lines；ICGC/TCGA 和 COSMIC 属于 cancer genomics；Human Cell Atlas 是 human cells reference maps；metagenomics 关注混合群落/环境样本中的 genomic data。

![Cancer genomics projects and COSMIC](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p020.png>)

![Human Cell Atlas mission](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p021.png>)

![Metagenomics resources](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p022.png>)

### QTL and GWAS / 数量性状位点与全基因组关联分析
- 定义 Definition: GWAS studies association between genetic variants such as SNPs and phenotypic variation such as height or disease phenotype。
- 解释 Explanation: QTL/GWAS 页面用 SNPs 与 phenotype variation 的 association 引出 GWAS；GWAS of human diseases 用 SNP markers identify disease loci。
- 符号/公式 Symbols / formulas: SNP = Single Nucleotide Polymorphism；alleles 示例包括 T/G。
- 例子 Example: 图中多个 DNA sequence 在若干位置有不同 base，标注 allele T 和 allele G，用于说明 genotype differences 与 phenotype variation 的关联。
- 易混/考点 Common confusion / test cue: SNP marker 不一定本身就是 causal variant；GWAS 检测的是 marker 与 phenotype/disease 的 association。

![QTL SNPs and phenotypic variation](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p024.png>)

### GWAS definition and study designs / GWAS 定义与研究设计
- 定义 Definition: GWAS is association analysis with a panel of polymorphic markers such as SNPs adequately spaced to capture most linkage disequilibrium (LD) information across the genome in the population under study。
- 解释 Explanation: Usually a GWAS involves 500k-4m SNPs；每个 SNP 都 test for association with disease phenotype。
- 符号/公式 Symbols / formulas: LD = linkage disequilibrium；typical SNP count = $500k$-$4m$。
- 例子 Example: Family-based design 在 proband 和 family 中 unaffected individuals 测 markers；population-based design 用 large number of unrelated cases and controls，通常每组 hundreds or thousands。
- 易混/考点 Common confusion / test cue: Larger sample sizes increase statistical power；common human diseases 可能涉及多个 genes，每个 gene 只贡献 small risk，因此识别原因困难。

![GWAS of human diseases and study designs](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p026.png>)

![Definition of GWAS and SNP testing](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p027.png>)

### Clinical translation and Manhattan plots / GWAS 临床转化与曼哈顿图
- 定义 Definition: Manhattan plots display GWAS findings with respect to genomic locations of SNPs and highlight signals of particular interest。
- 解释 Explanation: GWAS findings first identify susceptibility variants；可带来 novel biological insights -> clinical advances -> therapeutic targets/biomarkers/prevention，也可改善 individual aetiological processes measures -> personalized medicine -> diagnostics/prognostics/therapeutic optimization。
- 符号/公式 Symbols / formulas: Manhattan plot 的显著性常用 $-\log_{10}(P\text{-value})$ 表示。
- 例子 Example: 讲义展示 type 2 diabetes Manhattan plot，并标注 TCF7L2、CDKAL1、FTO 等 signal peaks。
- 易混/考点 Common confusion / test cue: Manhattan plot 横轴是 genome locations/chromosomes，纵轴是 association significance，不是 effect size 本身。

![Clinical translation from GWAS findings](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p028.png>)

![Manhattan plot for type 2 diabetes](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p029.png>)

### DNA language models / DNA 语言模型
- 定义 Definition: DNA language models treat the genome as a biological text made of A, T, C, G and apply Transformer/LLM technology to DNA data。
- 解释 Explanation: 讲义强调 “Reading the Book of Life with AI”：模型通过 predicting missing bases 等任务捕捉 gene structure、regulatory elements、evolutionary conservation。
- 符号/公式 Symbols / formulas: DNA alphabet = $\{A,T,C,G\}$。
- 例子 Example: Human genome 的 3 billion DNA base pairs 可被 viewed and processed as an incredibly long biological text。
- 易混/考点 Common confusion / test cue: DNA language model 的 language 是 biological sequence language，不是 natural language；但 architecture 可借用 Transformer。

![DNA language model overview](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p031.png>)

### Evolution of DNA language models / DNA 语言模型演化
- 定义 Definition: 讲义列出 DNABERT、Nucleotide Transformer 和 Evo 2 三个阶段。
- 解释 Explanation: DNABERT (2021) 是 first successfully applied BERT architecture to biological DNA sequences；Nucleotide Transformer (2024) 是 open-source scalable models on diverse large-scale genomic data；Evo 2 (2025) 是 state-of-the-art，trained on 100 million species。
- 符号/公式 Symbols / formulas: 年份：2021 DNABERT；2024 Nucleotide Transformer；2025 Evo 2。
- 例子 Example: Evo 2 被讲义描述为 massive model with unprecedented capabilities in biological sequence understanding。
- 易混/考点 Common confusion / test cue: 这页是历史脉络，不是说所有模型架构完全相同；DNABERT 强调 BERT pioneer，NT 强调 scalable foundation model，Evo 2 强调 scale and zero-shot capabilities。

![Evolution of DNA language models](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p032.png>)

### Nucleotide Transformer (NT) / 核苷酸 Transformer
- 定义 Definition: Nucleotide Transformer (NT) 是 BERT-like Transformer DNA foundation model。
- 解释 Explanation: Architecture & Training: Encoder is BERT-like Transformer；task is MLM (Masked Language Modeling)；data is massive genome data from human and other species。
- 符号/公式 Symbols / formulas: MLM = Masked Language Modeling；输入经过 tokenization、masking、features extraction、embeddings per token、language modelling，输出 probabilities of all tokens per token position。
- 例子 Example: Masked input 中某些 DNA token 被 `<MASK>` 替换，模型预测被 mask 的 bases/tokens。
- 易混/考点 Common confusion / test cue: NT 是 encoder/BERT-like，不是自回归 GPT-like 生成器；训练任务是 MLM。

![Nucleotide Transformer architecture and training](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p033.png>)

### NT representation and applications / NT 表征与应用
- 定义 Definition: NT pre-trained on massive gene sequence data learns key sequence features and forms representations for distinguishing different gene sequences。
- 解释 Explanation: A well-represented foundation model supports versatile downstream tasks；讲义列出 gene element recognition、variant effect prediction、comparable to specialized models。
- 符号/公式 Symbols / formulas: Variant effect prediction 示例给出 MST1R gene，PCC = 0.44 in zero-shot setting。
- 例子 Example: NT predicts splicing sites、promoters、enhancers across 18 benchmark tasks；enhancer prediction 可 matches or outperforms task-specific models like DeepSTARR。
- 易混/考点 Common confusion / test cue: “foundation model” 的价值在 representation transfer；NT 的 downstream tasks 不限于一个 gene 元件类型。

![What NT learns: sequence representations](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p034.png>)

![What NT can do: gene elements and variant effects](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p035.png>)

### Beyond NT / NT 之后的发展方向
- 定义 Definition: Beyond NT 指 Evo 2 和未来 DNA language model 的扩展方向。
- 解释 Explanation: Evo 2 的 state-of-the-art 特点是 unprecedented scale、100M+ species、zero-shot prediction；future directions 包括 longer context、multi-omics integration、personalized medicine。
- 符号/公式 Symbols / formulas: $100M+$ species。
- 例子 Example: Longer context 的目标是 process entire chromosomes or full-length genomes；multi-omics integration 融合 DNA、RNA、protein data；personalized medicine 用 precise genome interpretation for tailored disease prediction。
- 易混/考点 Common confusion / test cue: 讲义把 these directions framed as future research directions，不要把它们当作 NT 已完全解决的问题。

![Future beyond NT and Evo 2](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p036.png>)

### GWAS case-control design and analysis outline / GWAS 病例对照与分析流程
- 定义 Definition: Case-control design compares cases ascertained for phenotype of interest with controls not ascertained for the phenotype。
- 解释 Explanation: Cases are presumed to have high prevalence of susceptibility alleles；controls are presumed to have lower prevalence；misclassification bias such as latent diagnoses in controls causes loss of power, especially for common traits。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 高血压这类 common trait 如果 controls 中有 latent diagnosis 未被识别，会降低 power。
- 易混/考点 Common confusion / test cue: Analysis outline 包括 data cleaning/QC、逐 SNP association test、logistic/linear regression with additive models and covariates、p-value per SNP、population substructure control、Q-Q/Manhattan visualization、多重检验校正。

![GWAS case-control study design](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p040.png>)

![GWAS analysis outline](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p041.png>)

### Odds ratios in GWAS / GWAS 中的优势比
- 定义 Definition: Odds ratio (OR) is a measure of effect size or strength of association。
- 解释 Explanation: Odds = probability of event divided by probability of no event；OR compares odds under two conditions such as different genotypes at a SNP。
- 符号/公式 Symbols / formulas:
  $$Odds=\frac{P}{1-P}$$
  Example:
  $$OR=\frac{0.8/0.2}{0.2/0.8}=16$$
  Relative to average population risk 25%:
  $$OR=\frac{0.8/0.2}{0.25/0.75}=12$$
  Prevalence:
  $$P(D)=P(D|AA)P(AA)+P(D|Aa)P(Aa)+P(D|aa)P(aa)$$
- 例子 Example: 若 $P(D|\text{AT})=0.8$，$P(D|\text{TT})=0.2$，AT relative to TT 的 OR = 16。
- 易混/考点 Common confusion / test cue: GWAS often report ORs relative to low-risk allele/genotype；要把 OR 转成 meaningful risk estimate，还需要 disease prevalence 和 genotype frequencies。

![Odds ratios formula and example](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p042.png>)

![Odds ratios in GWAS and prevalence](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p043.png>)

### Multiple hypothesis testing in GWAS / GWAS 多重假设检验
- 定义 Definition: Multiple hypothesis testing issue 指 GWAS 同时测试大量 SNP 时，常规 $p<0.05$ 会产生大量 false positives。
- 解释 Explanation: 如果只做一个 test，$\alpha=0.05$ 表示 5% chance of false-positive by chance；但 GWAS 常做 1,000,000 tests，因此必须校正。
- 符号/公式 Symbols / formulas:
  $$P(\text{at least one significant result})=1-P(\text{no significant results})=1-(1-0.05)^{20}\approx0.64$$
  Bonferroni correction: significance cut-off = $\alpha/n$。
- 例子 Example: 20 hypotheses、$\alpha=0.05$ 时，即使 none actually significant，也有约 64% chance 观察到至少一个 “significant” result。
- 易混/考点 Common confusion / test cue: FDR 是 among all results claimed significant 的 expected false positive proportion；Q-value 是 test may be called significant 的 minimum FDR，可视作 FDR-adjusted p-value。

![Multiple hypothesis testing issue and correction](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p044.png>)

### PLINK / 全基因组关联分析软件
- 定义 Definition: PLINK 是 free, open-source software toolset for whole-genome association analysis。
- 解释 Explanation: 它用于 computationally efficient basic large-scale analyses，并提供 genetic data management and analysis 功能。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Features 包括 data management、summary statistics、population stratification、association analysis、linkage disequilibrium and haplotype analysis、shared segment analysis、copy number analysis。
- 易混/考点 Common confusion / test cue: PLINK 是工具，不是 GWAS 统计模型本身；它支持 GWAS 相关数据管理和分析。

![PLINK software case study](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p045.png>)

### TF binding and motif discovery / 转录因子结合与 motif 发现
- 定义 Definition: Transcription factors (TFs) bind specific DNA sequences to control gene expression。
- 解释 Explanation: Motif discovery 可通过对 promoters 做 local alignment、使用 expert knowledge、枚举 median string、从 upstream conserved blocks 开始等方法。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 讲义将 TF-DNA binding 引出 DeepBind case study；输入通常是 DNA sequences，目标是识别 binding preference/motifs。
- 易混/考点 Common confusion / test cue: Motif discovery 是 regulatory genomics 问题；不是简单的全基因组 SNP association。

![TFs bind specific DNA sequences](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p048.png>)

![Enrichment-based motif discovery methods](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p049.png>)

### Motif matrix / 起始位置与 motif 矩阵
- 定义 Definition: Motif matrix/profile matrix summarizes base probabilities at each motif position from aligned sequences。
- 解释 Explanation: Given aligned sequences, it is easy to compute a profile matrix；given a profile matrix, it is easy to find starting position probability。
- 符号/公式 Symbols / formulas: Rows are bases A/C/G/T；columns are sequence positions；cell value is probability/frequency at that position。
- 例子 Example: 讲义图中 positions 1-8 的 profile matrix 给出 A/C/G/T 在每个位置的概率；shared motif 的 starting position 可通过 maximization/expectation 思路寻找。
- 易混/考点 Common confusion / test cue: Motif matrix 不是单条 sequence；它是多条 aligned sequences 的 position-wise base distribution。

![Starting positions and motif matrix](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p050.png>)

### CNN representation of DNA / DNA 的 CNN 表示
- 定义 Definition: Deep convolutional neural network 可把 DNA sequence 表示为 2D matrix，再用 convolution 提取 invariant feature。
- 解释 Explanation: Appendix B 图示了 DNA one-hot/matrix representation、convolution filter、feature map 和 prediction 的流程。
- 符号/公式 Symbols / formulas: 2D matrix 通常按 bases A/C/G/T 和 sequence positions 表示；convolution extracts feature maps。
- 例子 Example: DeepBind pipeline 从 high-throughput experiments 得到 large-scale datasets，进行 massively parallel deep learning，训练 DeepBind models，用于 gene regulation、precision medicine 和 binding site detection。
- 易混/考点 Common confusion / test cue: CNN 学到的是局部 motif-like features；convolution 的核心作用是 extracting invariant feature，而不是逐 SNP association test。

![Representing DNA sequence as 2D matrix](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p052.png>)

![Convolution extracting invariant feature](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p053.png>)

![DeepBind overview of pipeline](<assets/CS177_Lecture16_Genomics/CS177_Lecture16_Genomics-p056.png>)
