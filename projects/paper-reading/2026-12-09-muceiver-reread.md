# μCeiver-Fi重点复读：从好看的输出回到能支持结论的实验

本篇为复读，首次记录见[11月9日](2026-11-09.md)。本次重新阅读作者版PDF第1–13页正文，实际查看第10页图10–12、第12页图17–19。没有运行作者代码或复现实验。新增重点为实验的递进关系、消融归因；11月9日的句式衔接与窗口稳定性训练不重复计入。

论文：Xin Li、Yinghui He、Jun Luo，**μCeiver-Fi: Exploiting Spectrum Resources of Multi-Link Receiver for Fine-Granularity Wi-Fi Sensing**，MobiCom 2025，pp.1045–1059，[DOI](https://doi.org/10.1145/3680207.3765263)。[作者全文](https://madfrogl.github.io/files/MobiCom25_%CE%BCCeiver_Fi.pdf) · [作者目录](https://madfrogl.github.io/publications/) · [代码入口](https://github.com/DeepWiSe888/muCeiver-Fi)。代码入口已核实，本次未检查实现。

## 研究卡片

| 项目 | 正文依据与本次理解 |
|---|---|
| 问题 | 单个窄带Wi-Fi信道难以分辨相邻反射，跳频采集又占用时间并引入偏移，§2.1–2.2，PDF pp.2–3。 |
| 缺口 | 多链路同时采样仍有芯片偏移；只校准LoS的距离和角度会留下相位自由度，§2.3，p.4。 |
| 观察 | 短窗口的理想CSI具有稳定结构，偏移可分阶段处理；作者随后以跨频相互重建约束学习表示，§3.1–3.2，pp.5–7。 |
| 方法 | 低秩处理、LoS约束搜索、样本重排后的残差处理，再做频率条件映射与谱标签姿态推断。原型用两块共享天线的AX210模拟多链路接收，§4，p.8。 |
| 证据 | 12人、两房间、40余小时数据；一个人一个房间一组距离的数据训练，其余测试。§5.2报告关键点误差中位数约3 cm、90分位约12 cm；§5.3.6另用双摆检查距离分辨率，pp.9–12。 |
| 边界 | p.2明确生成频段不等于恢复全部未测信道；p.3脚注聚焦静态/准静态；p.13将单块802.11be网卡实测与更复杂遮挡列为后续工作。呼吸提取另调用MoRe-Fi，不能写成无需下游算法。 |

## 重点一：每个实验回答上一段留下的具体问题

选择这个重点，是因为§5并未只连续展示性能数字。它先让读者看见姿态差异，再用统计检查差异是否普遍，最后安排双摆实验检验中间的物理解释。

1. **§5开头（p.9）先规定证据顺序。** 先看视觉与整体结果，再看泛化与参数，最后做模块对照。这给后续引图提供了具体任务。
2. **§5.1先给可辨认的失败。** 图10按动作分列、真值与方法分行，读者沿同一列比较头、手臂和腿。正文把扭曲的位置写出来，解释读者应看哪里。
3. **§5.2从个例转到分布。** 图11(a)用CDF区分常见误差与尾部误差；图11(b)检验更严格阈值下的姿态质量；图12再回到各关键点，检查统计趋势是否与图10对应。这里的衔接是“可见现象—分布—位置”，不是三次重复“效果好”。
4. **§5.3.5出现一个新问题。** 图17(b)里增加信道间隔，姿态mAP变化很小。这可能表示任务已足够好，也可能表示系统根本没有获得额外分辨能力；仅凭mAP不能区分这两种解释。
5. **§5.3.6用不同对象回答它。** 作者直接说明姿态估计不便精确量化距离分辨率，改用两个摆锤。图18(a)显示该设置下分辨间隔由约15 cm变为13 cm。这个实验为物理分辨能力提供独立于姿态网络输出的证据。

最有用的写作经验是：**换实验对象需要保留问题，让新实验提供原指标缺少的证据。** 在电芯组网论文里，整批收齐时间可以回答交付目标，无法单独定位收益来自空口、接收搬运还是补发等待；接下来的内部计时应回答这个具体归因问题。原PHY、数据与补发设置保留，只测量或改变待检验环节。

### 原创改稿练习A

以下差例与改稿均由助手自拟，使用论文已报告的事实，非作者原句或用户稿。

差例：*The method produces accurate poses, proving that it reconstructs the full wideband channel. Increasing the frequency gap does not change mAP, so extra bandwidth is unnecessary.*

诊断：把任务精度当作完整信道恢复的证明；把一个任务的平台区间扩写成所有感知任务的结论；遗漏了作者用于区分解释的双摆实验。

完整改稿：

> Increasing the channel spacing has little effect on pose-estimation mAP in the tested configuration. To determine whether this flat trend also reflects a limit in spatial discrimination, the study separately measures range resolution with two pendulums. With the 5 GHz channel bandwidth fixed at 80 MHz, the resolvable separation improves from approximately 15 cm to 13 cm as the channel spacing increases. The two experiments therefore measure different aspects of the system: the pose task shows little additional benefit, while the pendulum test reveals finer spatial discrimination. These results support effective sensing-bandwidth expansion over the tested settings; they do not establish recovery of every unobserved frequency component.

修改理由：段首保留实际观察，第二句提出仍未回答的问题，第三句给出对应实验条件与数据，随后分别解释两个指标，最后使主张与测量对象一致。用于任务指标与物理指标之间的过渡，不能照搬双摆结果到UWB收包或其它环境。

## 重点二：消融名称必须对应实际替换的模块

选择这个重点，是因为图19的简短图例容易让读者把联合替换理解成单模块移除。§5.4（p.12）说，去掉本文偏移处理时，重构模块也换成HiSAC版本。这组结果比较的是两条前端处理流程。约23 cm中位误差、74 cm的90分位误差和约0.3 mAP，不能全部归因于单独一个校准步骤。

同段解释还有两条因素：残余偏移破坏对齐；HiSAC原有四或五信道条件与此处两信道不同。写作中应该把“实验观察到流程退化”和“作者给出的机制解释”分别陈述。若要区分两个模块的独立作用，需要接口兼容的额外对照；为了让对照能运行而修改接口时，应记录修改本身。

### 原创改稿练习B

差例：*Removing calibration increases the median error to 23 cm, proving that calibration alone accounts for the entire gain.*

完整改稿：

> We next examine the contribution of the CSI-processing pipeline. In this comparison, both interference disentanglement and bandwidth reconstruction are replaced with their HiSAC counterparts. The modified pipeline yields a median localization error of approximately 23 cm and a 90th-percentile error of approximately 74 cm. This joint replacement establishes the benefit of the proposed pipeline under the tested two-channel configuration. Separating the contributions of calibration and reconstruction requires additional comparisons that preserve a valid interface between the two stages.

修改理由：将主语改为实际比较对象，明确同时替换的两项处理，把两项统计值放在同一配置下解释。最后指出独立归因需要什么证据。适用于系统模块相互依赖的消融；不能为了“单变量”形式而制造不可运行的基线。

## 实际版面与原创图文练习

已查看的p.10把六种动作排成列、真值及三个方法排成行，图10横跨双栏；图11、12的统计图放在其上方。双栏是会议模板，矩阵比较、动作顺序和统一身体方向属于作者设计。p.12的图19同时画误差CDF和AP阈值比较，图例写作“w/o disent.”；联合替换的信息仍需要从正文补足。

原创布局建议：为一张系统消融图安排三列“完整流程／两个前端模块同时替换／谱标签改为坐标标签”。图上方用一行模块表明确每列保留和替换什么，下方绘制相同样本集合的CDF；图中不预填效果。这样读者能从图内辨认比较对象，避免用图例缩写承担正文中的配置说明。

原创引图句：*Figure X compares the complete pipeline with two explicitly defined replacements to show which conclusions each comparison can support.*

原创图注：*Localization-error distributions for the complete pipeline, a joint calibration-and-reconstruction replacement, and a coordinate-label replacement. The configuration row identifies all components changed in each comparison.*

原创解释句：*The joint replacement measures a pipeline-level effect; the coordinate-label comparison addresses the output representation while retaining the preceding CSI-processing stages.*

## 可检索案例

| 维度 | 适用章节 | 触发问题 | 具体改法 | 来源 | 边界 |
|---|---|---|---|---|---|
| 实验设计、篇章衔接 | Evaluation | 任务精度不再变化，却据此断言物理能力已到极限 | 明确两种竞争解释，换独立物理对象测原指标看不出的量，再分别解释两种结果 | μCeiver-Fi §5.3.5–5.3.6，PDF p.12，图17–18 | 双摆提供测试条件下的分辨证据，不证明完整未知频谱恢复 |
| 公平性与可信度、图文配合 | Ablation | 图例写移除一个模块，实际同时替换了多个模块 | 列出所有变化，将结果归于联合流程，独立模块结论另配兼容对照 | μCeiver-Fi §5.4，PDF p.12，图19 | 接口适配也计入变化；不把无效模块组合当强基线 |

本次训练尚未迁移到用户稿件。研究候选见[当日总记录](2026-12-09.md)，本复读不额外构造“换成组网”的新点子。
