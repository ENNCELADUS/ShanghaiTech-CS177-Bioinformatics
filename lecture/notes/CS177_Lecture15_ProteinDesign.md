# CS177 Lecture 15: AI for Protein Design / AI 蛋白设计

## One-pass summary / 一遍速览
- Protein design / 蛋白设计可看作 protein structure prediction / 蛋白结构预测的 inverse process：不是从 sequence 预测 structure，而是为目标 structure/function 生成 sequence 或 structure+sequence。
- 讲义区分三类任务：structure prediction（sequence known, structure unknown）、fixed-backbone design（sequence unknown, structure known）、de novo design（sequence unknown, structure unknown）。
- De novo protein design 的 central dogma 是先定义 function objective，再找/定义可承载该功能的 structure/topology，最后确定能维持该功能结构的 amino acid identities / sequence。
- General protein design process 是 backbone generation -> sequence design -> computational filtering -> experimental characterisation；示例 pipeline 中 ProteinMPNN 做 sequence design，AlphaFold2/RoseTTAFold/ESMFold/OmegaFold 做 filtering。
- Function design 方法包括 free hallucination、constrained hallucination 和 inpainting；区别在于是否加入 desired motif / partial sequence / partial structure 等约束。
- Evaluation 包括 in silico metrics（designability, self-consistency, novelty, coverage, diversity, efficiency）和 experimental validation（X-ray crystallography, Cryo-EM, functional studies）。
- Protein language model-based methods / 蛋白语言模型方法把 amino acid sequence 当作 token sequence；auto-regressive LM 用 chain rule 学习 $p(x)$，CTRL/ProGen 用 control tag/code 做 controllable generation。
- ProGen 的关键想法是把 protein family/function 等 control tags 与 sequence 一起训练/微调；生成后还要用 log-likelihood、discriminator score、max identity 等 quality/diversity scores 选择可合成候选。
- ProGen1/ProGen2 的弱点集中在 family-specific fine-tuning 数据依赖、control tag 标注成本、无法无微调生成含特定 structural/functional domains 的序列，以及相对顶级 LLM 规模仍不足。
- Diffusion model-based methods / 扩散模型方法在 post-AlphaFold2 时代用于从结构预测走向结构设计/生成；DDPM 从 Gaussian noise 到 protein structure 的 reverse generative process 适合 3D 结构生成。
- RFdiffusion 把 RoseTTAFold 结构预测器嵌入 denoising diffusion，每个 diffusion timestep 是 sampler；可通过 conditioning 生成带 functional motifs、symmetry、binding target 等 desired properties 的设计。
- ProteinMPNN 是 fixed-backbone sequence design 模型：输入 protein backbone coordinates，经过 backbone encoder 和 sequence decoder，输出 protein sequence；它常和 RFdiffusion 等 structure design model 组成 pipeline。

## Core concepts / 核心概念
### Protein design as inverse prediction / 蛋白设计作为结构预测的反问题
- 定义 Definition: Protein design 是根据目标结构或功能生成蛋白结构/序列；讲义总结为 protein structure prediction 的 inverse process。
- 解释 Explanation: Structure prediction 是 sequence known, structure unknown；fixed-backbone design 是 sequence unknown, structure known；de novo design 是 sequence unknown, structure unknown。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Fixed-backbone design 的 input 是 known backbone structure，output 是 designed sequence；de novo design 的 input 是 architecture definition，output 是 designed backbone and designed sequence。
- 易混/考点 Common confusion / test cue: 不要把 design 和 prediction 混为一谈；prediction 常从 sequence 到 structure，design 常从 desired structure/function 到 sequence 或 structure+sequence。

![Protein design task types](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p004.png>)

### Central dogma of de novo protein design / 从头蛋白设计中心流程
- 定义 Definition: De novo protein design 的 central dogma 是 function -> structure -> sequence 的设计链条。
- 解释 Explanation: 先定义要 optimize 的 objectives，通常体现为空间上的 amino acid arrangements；再寻找或定义能承载这些功能 residues 的 topology；最后解析能维持 designed functional protein 的 amino acid identities。
- 符号/公式 Symbols / formulas: Function $\rightarrow$ Structure $\leftrightarrow$ Sequence。
- 例子 Example: 讲义图中从功能相关小分子/残基 arrangement 出发，进入 scaffold/topology，再进入完整含 side chains 的 designed protein。
- 易混/考点 Common confusion / test cue: 这里的“central dogma”不是分子生物学的 DNA->RNA->protein，而是 de novo design 的 function/structure/sequence 设计逻辑。

![Central dogma of de novo protein design](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p005.png>)

### General protein design process / 通用蛋白设计流程
- 定义 Definition: General protein design process 是从 backbone generation 到 sequence design，再到 computational filtering 和 experimental characterisation 的 pipeline。
- 解释 Explanation: Backbone generation 生成骨架；sequence design 给骨架分配氨基酸；computational filtering 用结构预测/打分筛选；experimental characterisation 做实验验证。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 讲义流程中 sequence design 可用 ProteinMPNN；computational filtering 可用 AlphaFold2、RoseTTAFold、ESMFold、OmegaFold；experimental characterisation 可用 96-384 well purification，约 1 week。
- 易混/考点 Common confusion / test cue: ProteinMPNN 在这个流程中主要承担 sequence design，而不是最终实验验证。

![General protein design pipeline](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p006.png>)

### Protein function design methods / 蛋白功能设计方法
- 定义 Definition: 讲义列出 free hallucination、constrained hallucination 和 inpainting 三种 function design 思路。
- 解释 Explanation: Free hallucination 从 sequence 经 neural network 预测 structure，并用 hallucination loss 迭代更新；constrained hallucination 在 loss 中加入 motif/problem-specific 约束；inpainting 从 partial sequence/partial structure 补全 completed sequence/structure。
- 符号/公式 Symbols / formulas: Loss function 可包含 hallucination、motif、problem-specific terms。
- 例子 Example: Constrained hallucination 图中 desired motif 被作为约束，引导 final design 保留目标功能片段。
- 易混/考点 Common confusion / test cue: Inpainting 不是从零生成完整蛋白，而是补全已有 partial sequence 或 partial structure。

![Free hallucination constrained hallucination and inpainting](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p007.png>)

### Evaluation metrics / 蛋白设计评价指标
- 定义 Definition: Evaluation 用 in silico metrics 和 experimental validation 评价 generated/designed proteins。
- 解释 Explanation: In silico metrics 关注可设计性、一致性、新颖性、覆盖度、多样性和效率；实验验证直接检查结构或功能是否成立。
- 符号/公式 Symbols / formulas:
  - Designability: 可 fold into target protein structure 的 amino acid sequences 总数。
  - Self-consistency: 用 sequence design model 生成 sequences，再用 structure prediction model 预测结构，比较 predicted structure 与 original protein structure 的 agreement。
  - Novelty: generated samples 与 reference set 的差异程度，例如 generated 与 training set/PDB chain 的 maximum TM-score，或用 FoldSeek 比较。
  - Coverage: model sample full topological space of proteins 的能力。
  - Diversity: generated proteins 内部多样性，用于避免 mode collapse。
  - Efficiency: 用最少 computational resources 达成 desired structure/function 的能力，如 inference time 和 memory usage。
- 例子 Example: Self-consistency 可用 ProteinMPNN 生成 sequences，再输入 AlphaFold2，测量预测结构与原结构的一致程度。
- 易混/考点 Common confusion / test cue: Novelty 看“和已有参考有多不同”；diversity 看“生成集合内部是否多样”；coverage 看“能否覆盖蛋白拓扑空间”。

![Evaluation metrics and experimental validation](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p008.png>)

### Protein language models / 蛋白语言模型
- 定义 Definition: Protein language models 把 protein sequence 视作 token sequence，并学习 future or missing tokens 的概率。
- 解释 Explanation: 讲义复习 LM 的目标是预测 future/missing tokens；auto-regressive LM 逐 token 生成，GPT-2 是文本中的类比示例。
- 符号/公式 Symbols / formulas: $x=(x_1,\ldots,x_n)$ 表示序列；$x_i$ 是第 $i$ 个 token/amino acid。
- 例子 Example: Auto-regressive protein LM 可类比 GPT-2：前面 tokens 给出后，模型预测下一个 amino acid。
- 易混/考点 Common confusion / test cue: 这里的 token 在蛋白任务中通常对应 amino acid，而不是自然语言单词；讲义只用 GPT-2 作为 auto-regression 类比。

![Autoregressive language model example](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p011.png>)

### CTRL and controllable generation / CTRL 与可控生成
- 定义 Definition: CTRL (Conditional Transformer Language) 是 Transformer-based conditional language model，conditioned on a control code $c$。
- 解释 Explanation: 普通 LM 学 $p(x)$；CTRL 学 $p(x|c)$，用 control code/tag 引导生成方向。
- 符号/公式 Symbols / formulas:
  $$p(x)=\prod_{i=1}^{n}p(x_i|x_{<i})$$
  $$\mathcal{L}(D)=-\sum_{k=1}^{|D|}\log p_\theta(x_i^k|x_{<i}^k)$$
  $$p(x|c)=\prod_{i=1}^{n}p(x_i|x_{<i},c)$$
  $$\mathcal{L}(D)=-\sum_{k=1}^{|D|}\log p_\theta(x_i^k|x_{<i}^k,c^k)$$
- 例子 Example: 文本 CTRL 中 control tag 可以是 Politics 或 Sports；蛋白生成中 control tag 可以引导生成某类 protein sequence。
- 易混/考点 Common confusion / test cue: Control tag/code 是条件变量 $c$；没有 $c$ 时是普通 LM 的 $p(x)$，有 $c$ 时是 conditional LM 的 $p(x|c)$。

![CTRL formulas and conditional language modeling](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p012.png>)

### ProGen / 基于 control tag 的蛋白语言模型
- 定义 Definition: ProGen 是用 protein language model 生成 functional protein sequences 的方法。
- 解释 Explanation: 它把 control tag 与 amino acid sequence 放在同一生成框架里；训练目标仍是 next amino acid prediction 和 negative log-likelihood minimization。
- 符号/公式 Symbols / formulas: 讲义图示中 template 为 $<c_1><c_2>\ldots<c_N>a_1a_2a_3a_4a_5\ldots$。
- 例子 Example: Control tag 可以是 Immunoglobulin 或 Phage Lysozyme；模型输出 generated protein sequence，例如图中展示的 phage lysozyme 相关序列片段。
- 易混/考点 Common confusion / test cue: ProGen 的 controllability 来自 control tags；这些 tag 需要在 training/fine-tuning sample 中和 sequences 一起提供。

![ProGen control tags and transformer decoder](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p013.png>)

![ProGen training and fine-tuning data format](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p014.png>)

### ProGen generation and candidate selection / ProGen 生成与候选筛选
- 定义 Definition: ProGen generation pipeline 是 fine-tune -> generate artificial sequences -> optional filtering and quality ranking -> synthesis and characterization。
- 解释 Explanation: 讲义示例中先用 raw sequence dataset for protein family $f$ 微调 ProGen，再用 family control tags 生成 artificial protein sequences，之后按 quality/diversity scores 选择合成候选。
- 符号/公式 Symbols / formulas: 筛选表包含 LL score、Discriminator score、Max ID；图例中绿色为 high disc score 选中，蓝色为 high LL score 选中，红色为因 $>80\%$ similar to previously selected sequence 而跳过。
- 例子 Example: Fine-tuned ProGen 用 lysozyme control tags 生成 one million artificial protein sequences，再用 log-likelihood score、adversarial discriminator score、max identity to natural proteins 分组/筛选。
- 易混/考点 Common confusion / test cue: 生成不是终点；候选还需要 quality/diversity scoring，并最终 synthesis/characterization。

![ProGen generating and selecting proteins for synthesis](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p015.png>)

### ProGen outputs and weaknesses / ProGen 输出与局限
- 定义 Definition: ProGen/ProGen2 是 protein language model-based protein design 方法，但讲义列出其可控性和规模方面的限制。
- 解释 Explanation: 讲义展示 generated proteins can be diverse and express well，也展示 artificial proteins are similar to natural proteins in structures；但 ProGen family-specific 效果依赖 fine-tuning dataset，ProGen2 仍难无微调生成含特定 structural/functional domains 的序列。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: ProGen1 的 family-specific model 受对应 fine-tuning dataset 的 quantity and quality 影响；ProGen2 与 current top LLMs 相比，model size 和 dataset size still not large enough。
- 易混/考点 Common confusion / test cue: “Generated proteins look diverse/express well”不等于任意 desired domain/function 都能直接生成；讲义把 controllability 仍列为挑战。

![Generated proteins are diverse and express well](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p016.png>)

![Artificial proteins are similar to natural proteins in structures](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p017.png>)

### ESM3 / 带 chain-of-thought 展示的蛋白语言模型
- 定义 Definition: ESM3 是讲义列出的 protein language model-based protein design 例子。
- 解释 Explanation: 讲义标题说明 ESM3 generates a new fluorescent protein with a chain of thought。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 讲义引用 Thomas Hayes et al. “Simulating 500 million years of evolution with a language model”, Science 2025。
- 易混/考点 Common confusion / test cue: 本页只给出 ESM3 的高层示例，不展开架构细节；复习时不要自行补充讲义外机制。

![ESM3 fluorescent protein generation example](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p021.png>)

### Diffusion in computational biology / 计算生物学中的扩散模型
- 定义 Definition: Diffusion 是 post-AlphaFold2 era 中从 structure prediction 走向 structure design/generation 的生成式手段。
- 解释 Explanation: 讲义指出 2022-2023 年 diffusion 在 computational biology 开始爆发，主要集中于 small molecule generation、molecular docking、protein generation/protein sequence design。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Lecture 15 后半部分从 general generative models 过渡到 DDPMs，再到 RFdiffusion。
- 易混/考点 Common confusion / test cue: AlphaFold2 主要是 structure prediction 落地；diffusion 在本讲中用于强调 structure design/generation。

![Diffusion in computational biology](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p024.png>)

### DDPM / Denoising Diffusion Probabilistic Models
- 定义 Definition: DDPM 用 forward noising process 把数据逐步加噪，用 reverse generative process 从噪声逐步恢复样本。
- 解释 Explanation: 讲义图中从 protein structure $X_0$ 经过 forward noising 到 Gaussian noise $X_T$；生成时从 $X_T$ 反向到 $X_0$。
- 符号/公式 Symbols / formulas: $X_0$ 表示 protein structure；$X_t$ 表示第 $t$ 步状态；$X_T$ 表示 Gaussian noise；$\mathcal{N}(0,1)$ 表示 Gaussian noise；$p_\theta(x_{t-1}|x_t)$ 是 learned reverse transition，$q(x_t|x_{t-1})$ 是 forward transition，讲义标注 $q(x_{t-1}|x_t)$ is unknown。
- 例子 Example: 单步 reverse process 从 $X_t$ 到 $X_{t-1}$，不断接近原始 protein structure。
- 易混/考点 Common confusion / test cue: Forward 是 noising，reverse 是 generative；不要把两条方向箭头记反。

![DDPM variational lower bound and transitions](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p025.png>)

![DDPM for protein design forward and reverse process](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p026.png>)

### RFdiffusion development path / RFdiffusion 发展脉络
- 定义 Definition: RFdiffusion 是 David Baker 团队的 diffusion-based protein design model。
- 解释 Explanation: 讲义把它放在 RoseTTAFold 演化脉络中：RoseTTAFold (RF) 从 sequence 预测 structure；ProteinMPNN 与 RFjoint 从 structure 预测 sequence；RFdiffusion 将两类功能结合，实现用 diffusion 同时生成 structure 和 sequence 的能力。
- 符号/公式 Symbols / formulas: RF = RoseTTAFold。
- 例子 Example: 讲义提到 RFdiffusion 在 CASP15 主赛道中取得全球第 9 名，并展示基于给定 protein binding domain 的 binder protein 随机生成。
- 易混/考点 Common confusion / test cue: RFdiffusion 不是单纯的 RF，也不是单纯的 sequence design；它结合 RF 框架和 diffusion 生成能力。

![RoseTTAFold development path to RFdiffusion](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p028.png>)

![RFdiffusion CASP15 and binder generation](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p030.png>)

### Main idea of RFdiffusion / RFdiffusion 核心思想
- 定义 Definition: RFdiffusion 用 RoseTTAFold 作为 denoising process 的结构预测组件，让 diffusion 更好地生成蛋白结构/序列。
- 解释 Explanation: 每一个 diffusion timestep 被称为 sampler，共 200 steps；sampler 由 RoseTTAFold 和 denoising diffusion model 构成；生成过程中 timestep 降低时，denoiser 输出的噪声坐标越来越接近生成坐标。
- 符号/公式 Symbols / formulas: $X_t$ 是 diffused coordinates；$\hat{X}_0$ 是 RF 预测的 denoised/generated coordinate estimate；单步中可见 $X_t \rightarrow \hat{X}_0 \rightarrow X_{t-1}$。
- 例子 Example: Self-conditioning forward 演示中 RF 用 masked input sequence、diffused coordinates 和 previous/self-conditioned estimate 逐步生成更接近目标的 coordinates；反向则是随机结构生成过程。
- 易混/考点 Common confusion / test cue: RFdiffusion 的 key insight 是把 structure predictor 放进 denoising；不是只用普通图像 DDPM 直接生成蛋白。

![Main idea of RFdiffusion](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p031.png>)

![RoseTTAFold vs RFdiffusion single step](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p034.png>)

### Conditioning in RFdiffusion / RFdiffusion 条件生成
- 定义 Definition: Conditioning 指在 denoising/generative process 中加入 desired properties 信息来 steer generation。
- 解释 Explanation: RFdiffusion 可利用 functional motifs、symmetry、binding target 等条件，生成符合目标性质的 designs。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 讲义列出 desired properties examples: functional motifs, symmetry, binding target。
- 易混/考点 Common confusion / test cue: Conditioning 是本讲反复强调的难点：生成 desirable properties 很关键，但仍 challenging。

![RFdiffusion conditioning and recycling explanation](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p032.png>)

### Why DDPMs for protein design / 为什么 DDPM 适合蛋白设计
- 定义 Definition: DDPMs 具有适合 protein design 的生成特性。
- 解释 Explanation: 讲义列出三点优势：highly diverse outputs、conditioning generation at each step、explicitly 3D structure modeling via SE(3)-equivariant DDPMs。
- 符号/公式 Symbols / formulas: SE(3)-equivariant DDPMs 表示对 3D 结构建模时考虑 SE(3) 等变性。
- 例子 Example: RFdiffusion 用强 protein structure prediction framework 作为 denoiser，弥补 previous DDPMs-related methods 的有限 success。
- 易混/考点 Common confusion / test cue: 早期 DDPM 相关方法局限在 denoising networks 难以生成 realistic protein backbones，且缺少 experimental validation；因此需要强结构预测框架作 denoiser。

![Why choose DDPMs for protein design](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p033.png>)

### ProteinMPNN / 固定骨架序列设计
- 定义 Definition: ProteinMPNN 是 robust deep learning-based protein sequence design model，用 protein backbone coordinates 设计 protein sequence。
- 解释 Explanation: 模型输入 backbone coordinates 和几何特征，经 backbone encoder 更新 nodes/edges，再由 sequence decoder 按 decoding order 输出 amino acid probabilities 并采样 sequence。
- 符号/公式 Symbols / formulas: 输入包含 backbone atoms/geometry，如 $N$、$C_\alpha$、$C$、$O$、$C_\beta$ distances；输出是 protein sequence。
- 例子 Example: 讲义图中 ProteinMPNN 对 Chain A/Chain B 的 backbone 图建模，并支持 iterative decoding、random decoding order、fixed amino acids/context、tied across chains 等场景。
- 易混/考点 Common confusion / test cue: ProteinMPNN 是 sequence design model；在 pipeline 中可与 RFdiffusion 这类 structure design model 配合使用。

![ProteinMPNN architecture](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p035.png>)

### Chroma and ProteinDT / 其他 AI 蛋白设计模型
- 定义 Definition: Chroma 和 ProteinDT 是讲义列出的 other AI models for protein design。
- 解释 Explanation: Chroma 可直接 sample novel protein structures and sequences，并可通过条件将 generation steering 到 desired properties/functions；ProteinDT 是 multi-modal framework，用 textual descriptions guide protein design。
- 符号/公式 Symbols / formulas: Chroma 被讲义描述为 protein design as Bayesian inference under external constraints；ProteinDT 三步为 aligning text and protein sequence representations、generating protein representations from text、decoding representations into protein sequences。
- 例子 Example: Chroma 图中 noisy structure $x_t$ 经过 random graph neural network、confidence-weighted predicted inter-residue geometries 和 equivariant geometry solver 得到 predicted denoised structure $\hat{x}_\theta(x_t,t)$；conditioners 可包括 symmetry、substructure、shape、semantics。
- 易混/考点 Common confusion / test cue: ProteinDT 的控制信号来自 textual descriptions；Chroma 的讲义重点是 conditioned generative process 和 external constraints。

![Chroma and ProteinDT overview](<assets/CS177_Lecture15_ProteinDesign/CS177_Lecture15_ProteinDesign-p036.png>)

### Recap discussion cues / 复习与讨论考点
- 定义 Definition: Recap discussion cues 是讲义结尾直接提示的高频复习问题。
- 解释 Explanation: 本讲总结 AI protein design 包括 inverse prediction、evaluation、protein LMs、diffusion models、RFdiffusion/ProteinMPNN pipeline，以及 desirable-property conditioning 的重要性与难度。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 讨论题包括 “Can AlphaFold 3 be used for de novo protein design? Why or why not?” 和 “How to describe desired protein functions more precisely to more effectively guide the generative AI models?”
- 易混/考点 Common confusion / test cue: 回答讨论题时应围绕本讲主题：prediction vs design、generation vs conditioning、sequence design vs structure design pipeline，不要跳出讲义补外部机制。
