# CS177 Lecture 14: AlphaFold / AlphaFold 蛋白结构预测

## One-pass summary / 一遍速览
- Protein 3D structure 决定蛋白功能；Anfinsen 等人在 1950s 通过 ribonuclease denaturation/refolding 证明 primary amino acid sequence 决定 three-dimensional structure。
- 蛋白结构可通过实验测定（X-ray crystallography, NMR, cryo-EM）或计算预测（homology modeling, fold recognition/threading, ab initio/template-free modeling）。
- CASP (Critical Assessment of protein Structure Prediction) 是蛋白结构预测评估平台；GDT_TS 用多个距离 cutoff 下的 residues percentage 评价预测质量。
- AlphaFold2 (AF2) 在 CASP14 中取得碾压性表现；讲义强调 GDT score > 90/100 可认为与真实结构差别不大。
- AF2 的核心架构有 3 个模块：Feature Embedder 处理 sequence/MSA/templates；Evoformer 挖掘 co-evolution；Structure Module 生成 3D coordinates。
- AF2 利用 MSA 和 templates 构建 MSA representation、pair representation、single representation，并通过 recycling 迭代改进预测。
- Evoformer 是 48 blocks 的 evolutionary Transformer，使用 row/column attention、outer product mean、triangle update 和 triangle self-attention 更新 MSA/pair representations。
- Structure Module 把 Evoformer 的 abstract representation 映射为 concrete 3D atom coordinates，包含 IPA (Invariant Point Attention) 和 backbone frames。
- AF2 的 confidence estimates 包括 per-residue confidence (pLDDT) 和 pairwise confidence (Predicted Aligned Error, PAE)，用于 ranking predictions。
- AF3 扩展到 biomolecular structures，不只 proteins；用 Pairformer 替代 Evoformer，用 diffusion module 直接在 raw atom coordinates 上生成结构。
- AF3 的 diffusion 是 conditional diffusion：加噪再去噪，condition 来自 pair & single sequence representations；small noise 强调 local stereochemistry，high noise 强调 large-scale structure。
- AF3 与 AF2 的关键差异包括 molecule scope、structure representation、MSA handling、architecture simplification、activation function、dataset/distillation 改动；但 AF3 仍有 chirality、clash、conformation coverage 等 limitations。

## Core concepts / 核心概念
### Protein structure background / 蛋白结构背景
- 定义 Definition: Protein 3D structure 是蛋白功能能力的结构基础。
- 解释 Explanation: 讲义强调 3D structure determines capacity to function；研究结构可帮助理解 disease-causing mutations、ligand-binding sites、gene functions 等问题。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Christian B. Anfinsen 等人 denatured ribonuclease 后观察到 rapid refolding，说明 primary amino acid sequence determines three-dimensional structure。
- 易混/考点 Common confusion / test cue: 这是 AlphaFold 的科学背景：如果 sequence 能决定 structure，那么从 sequence 做 computational prediction 具有理论动机。

![Protein structure overview and Anfinsen background](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p003.png>)

### Protein structural levels / 蛋白结构层级
- 定义 Definition: Protein structure 可分为 primary、secondary、tertiary、quaternary levels。
- 解释 Explanation: Primary structure 是 amino acid sequence；secondary structure 包括 alpha helix、random coil、extended strand；tertiary structure 是单链三维折叠；quaternary structure 是多个 subunits 的组合。
- 符号/公式 Symbols / formulas: Secondary structure program consensus 中 $h$ 表示 alpha helix，$c$ 表示 random coil，$e$ 表示 extended strand。
- 例子 Example: 讲义用 hemoglobin 的 four subunits 与 four noncovalently attached heme groups 展示 quaternary structure，其中一个 beta globin chain 被 highlight。
- 易混/考点 Common confusion / test cue: Tertiary structure 和 quaternary structure 的区别在于是否涉及多个 subunits。

![Primary and secondary protein structure](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p004.png>)

![Tertiary and quaternary protein structure](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p005.png>)

### Protein folding determination / 蛋白折叠测定与预测
- 定义 Definition: Protein folding 可通过 experimental determination 或 computational prediction 研究。
- 解释 Explanation: 实验方法包括 X-ray crystallography、NMR、cryo-EM；计算方法包括 homology modeling/comparative modeling、fold recognition/threading、ab initio/template-free modeling。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: AlphaFold 属于 computational prediction 脉络中深度学习推动的结构预测方法。
- 易混/考点 Common confusion / test cue: Homology modeling 依赖相似模板；ab initio/template-free modeling 不依赖模板。

![Experimental and computational protein folding methods](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p006.png>)

### Sequence-structure/function gap / 序列-结构/功能缺口
- 定义 Definition: Sequence-structure/function gap 指已知 protein sequences 与已知 structures/functions 之间不断扩大的差距。
- 解释 Explanation: 讲义用该 gap 引出 computational prediction 的需求。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 当 sequence 数据快速增长而结构测定较慢时，需要 AF2 这类方法进行高通量结构预测。
- 易混/考点 Common confusion / test cue: AlphaFold 的动机不是替代所有实验，而是缓解结构测定跟不上 sequence 数据增长的问题。

![Sequence-structure/function gap motivates computational prediction](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p009.png>)

### CASP / 蛋白结构预测评估
- 定义 Definition: CASP 是 Critical Assessment of protein Structure Prediction。
- 解释 Explanation: 它是评估 protein structure prediction 方法的标准社区挑战/平台。
- 符号/公式 Symbols / formulas: 讲义给出 CASP 网站 `predictioncenter.org`。
- 例子 Example: AlphaFold 系列的重要里程碑均通过 CASP 展示：CASP12 开始出现 revolution，CASP13 AlphaFold version 1 排名第一，CASP14 AF2 取得碾压性成绩。
- 易混/考点 Common confusion / test cue: CASP 是评估环境，不是模型本身；AF1、AF2 的“突破”是在 CASP 中被展示和比较的。

![CASP assessment background](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p010.png>)

### GDT_TS evaluation / GDT_TS 评估指标
- 定义 Definition: GDT_TS 是 GlobalDistanceTest TotalScore，用于评价结构预测与真实结构的接近程度。
- 解释 Explanation: 它统计不同距离 cutoff 下，预测中有多少 residues 落在阈值内。
- 符号/公式 Symbols / formulas:
  $$GDT\_TS=\frac{GDT\_P1+GDT\_P2+GDT\_P4+GDT\_P8}{4}$$
  其中 $GDT\_Pn$ 表示 distance cutoff $\le n$ Å 下的 residues percentage。
- 例子 Example: 讲义在 AF2 CASP14 页面说明 GDT score 大于 90（满分 100）可认为和真实结构差别不大。
- 易混/考点 Common confusion / test cue: GDT_TS 不是单个 RMSD；它是多个 cutoff 的 average score。

![GDT_TS formula and residue cutoff evaluation](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p011.png>)

### AlphaFold milestones / AlphaFold 里程碑
- 定义 Definition: AlphaFold 是 DeepMind 用深度学习进行 protein structure prediction 的系列模型。
- 解释 Explanation: 讲义展示从 CASP12、CASP13 AlphaFold version 1 到 CASP14 AlphaFold2 的突破。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: AF2 在 CASP14 中大幅提高 all-atom protein structure prediction 的 confidence 和 coverage；绿色为真实结构，蓝色为预测结构。
- 易混/考点 Common confusion / test cue: AF2 的意义不只是分数提升，讲义还强调 accurate prediction 带来 high-quality biological hypotheses 和 AI-driven biology era。

![AlphaFold2 CASP14 prediction examples](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p015.png>)

![AF2 accuracy near experimental measurement](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p016.png>)

![AF2 performs well for difficult proteins](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p017.png>)

### AlphaFold2 paper and resources / AF2 论文与资源
- 定义 Definition: AF2 的主要论文是 Jumper et al. Nature 2021, “Highly accurate protein structure prediction with AlphaFold”。
- 解释 Explanation: 讲义称该论文 comprehensive description of AlphaFold2，并有 60 pages supplementary materials 和 32 algorithms。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: DeepMind 同时 open sourced code：`github.com/deepmind/alphafold`，并提供 Colab：`dpmd.ai/alphafold-colab`。
- 易混/考点 Common confusion / test cue: Senior et al. Nature 2020 对应 AlphaFold 1；Jumper et al. Nature 2021 对应 AlphaFold 2。

### Determining structure from evolution / 从进化确定结构
- 定义 Definition: Determining structure from evolution 是 AF2 利用 related sequences 中共进化信号预测结构的直觉。
- 解释 Explanation: 同源蛋白序列中的 correlated changes 可提示 residues 在三维结构中的关系。
- 符号/公式 Symbols / formulas: 讲义这部分是 intuition slides，没有给定量公式。
- 例子 Example: AF2 将 MSA 作为输入特征之一，用 Evoformer 挖掘 homologous protein sequences 的 co-evolutionary signals。
- 易混/考点 Common confusion / test cue: MSA 不是简单附加数据，而是 AF2 co-evolution signal 的主要来源之一。

![Determining structure from evolution intuition](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p019.png>)

### AlphaFold2 architecture / AF2 模型结构
- 定义 Definition: AF2 architecture 可分为 Feature Embedder、Evoformer、Structure Module 三个模块。
- 解释 Explanation: Feature Embedder 处理 input protein sequence、MSA 和 structure templates；Evoformer 是 co-evolution protein language model / Evolutionary Transformer；Structure Module 本质上是 3D equivariant Transformer。
- 符号/公式 Symbols / formulas: 图中显示 Evoformer 有 48 blocks，Structure module 有 8 blocks，recycling three times。
- 例子 Example: 输入 sequence 经过 genetic database search 形成 MSA，经过 structure database search 形成 templates；输出是带 high/low confidence 标注的 3D structure。
- 易混/考点 Common confusion / test cue: AF2 不只是 “Transformer”；它结合 MSA/templates、Evoformer、3D equivariant structure generation、recycling、self-distillation、IPA。

![AlphaFold2 three-module architecture](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p021.png>)

![AF2 inputs Evoformer structure module outputs and recycling](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p046.png>)

### AF2 inputs and representations / AF2 输入与表示
- 定义 Definition: AF2 输入包括 MSA 和 templates，并构建 MSA representation、pair representation、single representation。
- 解释 Explanation: MSA representation 形状在图中标为 $(s,r,c)$；pair representation 标为 $(r,r,c)$；single representation 标为 $(r,c)$。
- 符号/公式 Symbols / formulas: $s$ 表示 MSA sequences 维度，$r$ 表示 residues 维度，$c$ 表示 channels/features 维度（从图中 representation labels 推断）。
- 例子 Example: Pairing、genetic database search、structure database search 分别为 MSA 与 templates 提供输入特征。
- 易混/考点 Common confusion / test cue: Pair representation 是 residue-residue 层面的表示，不是 MSA rows；single representation 是 residue-level 表示。

![AF2 input features](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p022.png>)

### Evoformer / 进化 Transformer
- 定义 Definition: Evoformer 是 AF2 中处理 MSA representation 和 pair representation 的 co-evolution protein language model。
- 解释 Explanation: 48 个 Evoformer blocks 更新 MSA representation 和 pair representation；模块包括 row-wise gated self-attention with pair bias、column-wise gated self-attention、transition、outer product mean、triangle updates、triangle self-attention。
- 符号/公式 Symbols / formulas: 图中 pair representation 对应 graph 中 residue pairs/edges；triangle mechanisms 用第三个 residue/node $k$ 更新 $i,j$ pair 的关系。
- 例子 Example: Triangle multiplicative update 有 outgoing edges 和 incoming edges；triangle self-attention 有 starting node 和 ending node 两种。
- 易混/考点 Common confusion / test cue: Evoformer 同时处理 MSA 与 pair 两条信息流；triangle interaction 是 pair representation 的核心结构推理机制。

![Evoformer 48-block architecture and triangle operations](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p031.png>)

### Triangle interaction and graph inference / 三角交互与图推理
- 定义 Definition: Triangle interaction 用 residue triplets 的关系更新 pair representation，体现 structure graph inference。
- 解释 Explanation: 如果 residue pairs 看作 graph edges，则 $i,j,k$ 三点之间的三角关系可帮助推断 residues 间空间约束。
- 符号/公式 Symbols / formulas: 讲义图示没有给公式；考点是 outgoing edges、incoming edges、starting node、ending node 的图结构视角。
- 例子 Example: Evoformer 图中 $ij,ik,jk,ki,kj$ 等 pair entries 被标出，用于说明 pair matrix 与 graph edges 的对应。
- 易混/考点 Common confusion / test cue: Triangle interaction 不是普通 sequence attention；它是在 pair/residue graph 上推理。

![Triangle interaction mechanisms](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p029.png>)

![Graph inference view of pair representation](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p030.png>)

### Structure Module / 结构生成模块
- 定义 Definition: Structure Module 将 Evoformer stack 产生的 protein structure abstract representation 映射为 concrete 3D atom coordinates。
- 解释 Explanation: 图中显示 Structure Module 有 8 blocks shared weights，包含 IPA module、relative rotations/translations prediction、backbone frames 和 side-chain/atom position prediction。
- 符号/公式 Symbols / formulas: Backbone frames 在图中表示为 rotation $(r,3 \times 3)$ 和 translation $(r,3)$；初始全部在 origin，称为 “black hole initialization”。
- 例子 Example: Pair representation 和 single representation 输入 IPA module，输出更新后的 single representation 与 backbone frames，再 predict $\chi$ angles and compute all atom positions。
- 易混/考点 Common confusion / test cue: Structure Module 不只是输出 backbone；它最终 compute all atom positions。

![Structure Module maps abstract representation to atom coordinates](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p033.png>)

### Invariant Point Attention (IPA) / 不变点注意力
- 定义 Definition: IPA 是 Structure Module 中的 Invariant Point Attention module。
- 解释 Explanation: 讲义把 IPA 放在 3D equivariant structure generation 中，用来结合 single representation、pair representation 与 backbone frame 信息。
- 符号/公式 Symbols / formulas: 讲义图页主要是结构示意，没有给显式公式。
- 例子 Example: IPA 后接 relative rotations/translations prediction，并更新 backbone frames。
- 易混/考点 Common confusion / test cue: IPA 与普通 attention 的差别在于它服务于 3D geometry / equivariant structure generation。

![Invariant Point Attention module](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p034.png>)

### Local frames / 局部坐标框架
- 定义 Definition: Local frames 是 AF2 在 amino acid/residue 层面表示三维结构的局部刚体框架。
- 解释 Explanation: 讲义在 Structure Module 后展示 local frames，用于说明从 abstract coordinates/frames 到 protein geometry 的表示方式。
- 符号/公式 Symbols / formulas: 图中与 backbone frames $(r,3 \times 3)$ and $(r,3)$ 对应。
- 例子 Example: 每个 residue 的 frame 可表示局部旋转和平移，再计算 atom positions。
- 易混/考点 Common confusion / test cue: 后面 AF3 对比中明确指出 AF2 used rigid body frames for amino acids，而 AF3 models independent atoms with global coordinates。

![Local frames in structure representation](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p036.png>)

### Confidence estimates / 置信度估计
- 定义 Definition: Confidence estimates 是 AF2 对自身预测可靠性的输出。
- 解释 Explanation: AlphaFold 通过 training set 上的 simple supervision 学习预测 confidence，并用这些 confidence ranking predictions。
- 符号/公式 Symbols / formulas: 两类 confidence：per-residue confidence $(pLDDT)$；pairwise confidence / Predicted Aligned Error $(PAE)$。
- 例子 Example: 图中 pLDDT 对应每个 residue 的置信曲线，PAE 对应 pairwise error heatmap。
- 易混/考点 Common confusion / test cue: pLDDT 是 per-residue；PAE 是 pairwise，不要混淆。

![AF2 pLDDT and PAE confidence estimates](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p037.png>)

### AlphaFold Protein Structure Database (AFDB) / AlphaFold 蛋白结构数据库
- 定义 Definition: AFDB 是 AlphaFold Protein Structure Database。
- 解释 Explanation: 讲义把 AFDB 作为 AF2 结构预测落地的重要结果展示。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 后续 challenges 中提到 extend the AlphaFold database to cover UniRef。
- 易混/考点 Common confusion / test cue: AFDB 是预测结构资源，不是 AF2 模型架构组件。

![AlphaFold Protein Structure Database](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p039.png>)

### Challenges of AF2 / AF2 挑战
- 定义 Definition: AF2 challenges 是 AF2 在结构预测更广泛应用中的待扩展方向。
- 解释 Explanation: 讲义列出 multimer accuracy、human structural interaction map、nucleic acid/mRNA 和 ligand interactions、conformational diversity、structural metaproteome、UniRef coverage、data tools、mutational effects 等问题。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Prediction of mutational effects 包括 changes in structure and stability，以及 binding affinity。
- 易混/考点 Common confusion / test cue: AF2 很强，但不等于解决所有 biomolecular structure prediction；尤其不是天然覆盖核酸、配体、构象多样性和突变效应。

![Some challenges of AF2](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p040.png>)

### Protein language model competitors / AF2 的 pLM 竞争者
- 定义 Definition: Protein language model (pLM) competitors 指用单序列预训练蛋白语言模型替代或减少 MSA 依赖的结构预测模型。
- 解释 Explanation: AF2 使用 MSA 和 Evoformer 挖掘 co-evolution signal，但搜索 homologous sequences 耗时，且基于 MSA 的模型对 sequence mutations 不敏感。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 单序列 pLM 模型包括 OmegaFold、HelixFold-single、ESMFold；Meta 的 ESMFold 用 ESM-2 代替 MSA，其余结构与 AF2 一致。
- 易混/考点 Common confusion / test cue: ESMFold 下游任务利用预训练 pLM ESM-2 的表达能力；这不是 AF2 原架构，而是后 AF2 时代的替代方向。

![Protein language model competitors after AF2](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p041.png>)

### Diffusion in computational biology / 计算生物学中的扩散模型
- 定义 Definition: Diffusion models 是后 AlphaFold2 时代用于结构设计/生成的重要 generative method。
- 解释 Explanation: 讲义指出研究者从 structure prediction 走向 structure design/generation，diffusion model 是良好的赋能手段。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 2022-2023 年 diffusion 在 computational biology 爆发，主要集中于 small molecule generation、molecular docking、protein generation/protein sequence design。
- 易混/考点 Common confusion / test cue: Diffusion 在这里不仅服务预测，也服务生成/设计任务。

![Diffusion in computational biology after AF2](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p042.png>)

### AlphaFold3 scope / AF3 的预测范围
- 定义 Definition: AlphaFold3 predicts biomolecular structures，不只 proteins。
- 解释 Explanation: AF3 可处理更广泛 molecular types，并用于 ligand docking 等任务。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: PoseBusters Version 1 benchmark set (August 2023 release, 428 targets) 页面展示 AF3 ligand docking 比较结果。
- 易混/考点 Common confusion / test cue: AF3 与 AF2 的第一大差异是 scope 扩展到 general molecules、ligands、modified residues 等。

![AlphaFold3 predicts biomolecular structures](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p044.png>)

![AF3 on ligand docking benchmark](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p045.png>)

### AlphaFold3 architecture / AF3 架构
- 定义 Definition: AF3 architecture 用 Pairformer 替代 Evoformer，并使用 diffusion module 直接处理 raw atom coordinates。
- 解释 Explanation: 输入包括 sequences、ligands、covalent bonds；经过 template search、genetic search、conformer generation、input embedder、template module、MSA module、Pairformer、diffusion module、confidence module。
- 符号/公式 Symbols / formulas: 图中颜色标注：yellow=input data，blue=abstract network activations，green=output data；Pairformer 48 blocks，diffusion module 为 $(3+24+3)$ blocks，confidence module 4 blocks。
- 例子 Example: AF3 MSA processing 使用 pair weighted averaging，no column-wise attention。
- 易混/考点 Common confusion / test cue: AF3 仍使用 Transformer，但简化了 AF2 的一些部分，且依赖 Diffusion model。

![AlphaFold3 architecture for inference](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p047.png>)

### Pairformer vs Evoformer / Pairformer 与 Evoformer 对比
- 定义 Definition: Pairformer 是 AF3 中替代 Evoformer 的模块。
- 解释 Explanation: Pairformer operates on pair representation and single representation；相比 Evoformer，AF3 removed MSA representation and column-wise attention。
- 符号/公式 Symbols / formulas: 讲义图中标出 Pairformer (AF3) “No Column-attention”，对比 Evoformer (AF2)。
- 例子 Example: AF3 replaced Evoformer stack with Pairformer stack。
- 易混/考点 Common confusion / test cue: “No column-wise attention” 是 AF3 相对 AF2 的关键结构差异之一。

![Pairformer versus Evoformer no column attention](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p049.png>)

### Diffusion model in AF3 / AF3 中的扩散模型
- 定义 Definition: AF3 使用 conditional diffusion model 生成结构。
- 解释 Explanation: Diffusion process 先 adding noise to the data，再 denoising to retrieve original data；conditional diffusion model 根据给定 conditions 生成 data。
- 符号/公式 Symbols / formulas: AF3 中 condition 是 sequence representation，即 pair & single representations；讲义没有给扩散方程。
- 例子 Example: Diffusion module 直接在 raw atom coordinates 上操作；AF3 adds Gaussian noise to atom coordinates and removes it using MSE loss。
- 易混/考点 Common confusion / test cue: Diffusion module 的 multi-scale learning：small noise emphasizes local stereochemistry；high noise emphasizes large-scale structure；generative process produces a distribution of answers。

![Diffusion model process used in AF3](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p052.png>)

### AF3 limitations / AF3 局限
- 定义 Definition: AF3 limitations 是 AF3 预测中仍可能出现的结构或采样问题。
- 解释 Explanation: 讲义列出 incorrect chirality、clash/overlapping atoms、limited conformation coverage、hallucination/cross-distillation 相关问题。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Incorrect chirality 示例 PDB 7CTM；clash/overlapping atoms 示例 PDB 7PEU；E3 ubiquitin ligases 中 AF3 对 apo/holo structures 的 10 samples 展示 limited conformation coverage。
- 易混/考点 Common confusion / test cue: AF3 可生成结构分布，但仍可能覆盖不到真实构象；generative 不等于自动物理正确。

![AF3 limitations incorrect chirality and clashes](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p053.png>)

![AF3 limited conformation coverage](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p054.png>)

![Hallucination and cross-distillation](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p055.png>)

### AF3 vs AF2 differences / AF3 与 AF2 差异
- 定义 Definition: AF3 differs from AF2 in capability, representation, efficiency, generative head, architecture, MSA handling, activation, and datasets。
- 解释 Explanation: AF3 models general molecules not just proteins；allows specifying ligands and modified residues；groups atoms into tokens for efficient computation；uses minimal spatial inductive bias。
- 符号/公式 Symbols / formulas: AF3 adds Gaussian noise to atom coordinates and removes it using MSE loss；AF3 only applies bond loss for bonded ligands and glycans。
- 例子 Example: Structure representation: AF2 used rigid body frames for amino acids；AF3 models independent atoms with global coordinates。
- 易混/考点 Common confusion / test cue: Architecture changes: introduced Pairformer, removed MSA representation and column-wise attention, replaced Evoformer stack with Pairformer stack；MSA handling uses dense presentation of unpaired MSA sequences, allowing more MSA sequences per-chain；activation changed ReLU to SwiGLU；datasets include new distillation sets and removed pLDDT/protein length restrictions for monomer distillation set.

![AF3 differs from AF2 in capabilities and structure representation](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p056.png>)

![AF3 differs from AF2 in architecture MSA handling and datasets](<assets/CS177_Lecture14_AlphaFold/CS177_Lecture14_AlphaFold-p057.png>)

### Recap discussion points / 总结讨论点
- 定义 Definition: AlphaFold series 是 AI for Science 的成功案例。
- 解释 Explanation: 讲义总结 AF2 主要基于 Transformer；AF3 仍使用 Transformer，但简化 AF2 部分组件，如用 Pairformer 替代 Evoformer，并依赖 Diffusion model。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 课堂讨论问题包括 Why is AlphaFold so successful? limitations of AF2/AF3? pitfalls of generative AI like diffusion? scientific knowledge 是否仍然重要？
- 易混/考点 Common confusion / test cue: 讲义最后不是把 physics/chemistry 排除在 AI 外，而是明确提出 scientific knowledge 在 protein science 中是否仍重要作为讨论问题。
