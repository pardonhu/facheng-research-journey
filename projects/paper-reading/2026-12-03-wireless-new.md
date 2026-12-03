# 2026-12-03：ADMarker——把现场观察、解释和设计建议写成连续论证

本篇新增研读 ADMarker，重点服务于分布式感知和无线组网论文的实验写作。今天的 [B²LoRa 记录](2026-12-03-wireless.md)为复读，两者分别计数。

## 1. 来源、阅读范围与六卡

**ADMarker: A Multi-Modal Federated Learning System for Monitoring Digital Biomarkers of Alzheimer's Disease**，Xiaomin Ouyang、Xian Shuai、Yang Li 等，ACM MobiCom 2024，DOI [10.1145/3636534.3649370](https://doi.org/10.1145/3636534.3649370)。来源为[作者公开全文](https://yanzhenyu.com/assets/pdf/ADMarker-MobiCom24.pdf)、[会议正式议程](https://www.sigmobile.org/mobicom/2024/program.html)和[作者代码仓库](https://github.com/xmouyang/ADMarker)。新增前已在整个 `projects/paper-reading` 中核对 DOI、系统名和规范标题，无既有条目。

实际阅读作者 PDF pp.1–13 的正文，重点为 §4 的方法动机和三阶段学习、§6 的系统实现、§8 的实验。实际查看 PDF pp.10–12 的渲染页面及图9–16。pp.14–16 的参考文献未逐条研读。本文页码均为作者 PDF 顺序。仅查看公开仓库 README 与文件结构，未运行训练，也未下载参与者数据。

| 卡片 | 内容与原文位置 |
| --- | --- |
| 问题 | 在家庭中长期采集多种传感器数据，识别可解释的日常活动，再将活动统计用于下游分析。§3，pp.3–4。 |
| 缺口 | 各家数据分布不同、精细标签少、传感器会缺失，现场训练与通信还占用资源。§4.1，pp.5–6。 |
| 观察 | 表3将直接迁移、少量标签从头训练、利用无标签数据分别比较，暴露准确率与端侧训练开销的冲突。p.6。 |
| 方法 | 先预训练，再做无监督多模态联邦学习，最后利用粗粒度活动日志训练；同一模态的编码器分别聚合。§4.2–4.4，pp.6–8。 |
| 证据 | 图9–10报告系统成本与现场时序，图13–14分别检查学习阶段、群体、类别及标签条件。§8.2–8.3，pp.10–12。 |
| 边界 | 91人参与部署，准确率评估采用其中69人的有效数据；分布统计、活动识别、下游诊断使用不同对象及任务定义。§8.1，p.10。 |

本篇选两个重点：**从运行观察过渡到机制解释**，以及**比较条件怎样限制结论范围**。组网论文经常同时改变数据、处理和传输条件；这两项训练用于把“观察到了什么”“为什么这样解释”“下一步怎样验证”接起来。

## 2. 设计思路怎样从前面的结果长出来

§4.1–4.2 的衔接可作为方法动机的范例。作者先用一组具体的新参与者数据比较三条已有路线，再说明三阶段设计各自接住了哪项困难。可学的是这个句子间的对应关系：前一段提出一种现成选择，给出它在当前条件下留下的缺口；后一段新增一个处理阶段，说明该阶段负责消除哪个缺口。

迁移到组网写作时，假设作者拥有“固定轮询”“只靠重传”“先分组再收集”三个真实对照，方法概述就应逐一回答：轮询在哪个事件上浪费时间，重传能修复哪类损失，分组又增加了什么必要信息。若材料只有完整方案优于基线的总时间，能够写出的结论是整体效果，无法据此给每个模块分配收益。

ADMarker 的多模态处理也有一个具体结构：节点只对自己拥有的模态训练编码器，服务器按相同模态聚合。它给本领域写作的启发是，在说“兼容异构节点”之前，先列明每个节点实际上传什么、服务器在哪些参数间做运算、缺失部分怎样处理。“支持异构”应由接口和处理规则支撑。

## 3. 一整段系统实验如何完成论证

读 §8.2，PDF pp.10–11，图9之后接图10的完整段落，可以看到五个连续动作。

1. **承接前文的系统动态。** 段首回到部署中传感器中断和带宽变化，把实验职责限定为运行开销。
2. **定义读图对象。** 图10的一条曲线是整轮完成时间，另一条是节点平均下行带宽；正文明确整轮包含本地训练与通信。
3. **描述实际时序。** 作者先比较昼夜，再指向若干时刻的峰值。读者由总体趋势进入局部事件。
4. **给出机制解释。** 作者将部分峰值与用餐前后网络负载联系起来，原文使用概率性的解释语气。
5. **提出调度建议。** 最后从夜间较短的完成时间引出夜间运行学习的建议。

这段的可迁移之处是：图的横轴、计时范围和下一步设计建议连在一起。需要加强的部分也很具体：图10没有单独控制带宽，也没有在该段展示服务器等待、计算时间和丢线时段的对应轨迹。两条曲线的共变支持“通信条件可能参与解释”，其本身无法算出网络变化贡献了多少延迟。把建议转成论文结果，还需要在相同工作量下比较夜间与即时执行，并加入任务数据变旧的代价。

对于用户的组网实验，这可直接变成一段写作方法：先定义从哪次触发开始、到哪个接收端事件结束；再标出等待、发送、处理各阶段；出现尾部慢轮次时，把对应日志对齐后解释；最后只推荐已经对照过的策略。若尚未做对照，写出具体待检假设及其最小实验。

## 4. 一整段标签实验怎样避免把结果说满

§8.3.3，PDF p.12，在图13的总体效果后转向弱标签来源。开头交代比较目的，然后限定参与者群体，减少群体差异对比较的影响。图14(a)按人工标签多少分组，图14(b)按高频与低频活动分组；正文先解释粗标签覆盖的样本数量，再解释持续活动与短暂活动为什么受到不同影响。

这一段可以凝练成一个写作 insight：**一个来源更粗的训练信号表现更好时，先说明它覆盖了多少数据，以及哪些事件从中受益。** 更多弱标签与少量精标签的比较，回答的是当前采集成本下的使用效果；同样数量、同样样本的标签质量比较回答另一个问题。这里原文没有完成后者。

图14还提供了一项应当核对的文字细节：正文第二次讨论“足够的标注数据”时仍写 `# of labels<100`，图中右侧组标为 `#labels>100`。复述时采用图的明确分组，并记录这个图文符号差异，不凭正文重复符号倒置结论。该图的误差条在图注中未给出统计定义，笔记不把它们称为置信区间。

迁移到组网论文：若“稀疏反馈”方法在测试中优于“完整反馈”，先检查完整反馈是否因空中时间导致可观测轮次更少，再检查两者是否使用同一组节点与事件。可以写“在相同时间预算下，稀疏反馈支持了更多更新”，前提是确有对应计数；直接写“少信息比多信息更准确”会跳过实际机制。

## 5. 实际图页观察与原创改图方案

PDF p.10 的图9用堆叠柱分别展示计算、通信及学习阶段，图10把两个时变量放在同一时轴。PDF p.11 的图13将阶段、参与者群体和类别分布相邻安排；p.12 图14再细分标签条件。这样的图序让后图回答前图没有解释的差异。双栏和固定栏宽来自会议版式；选择哪些变量共用横轴、怎样分组以及子图先后属于作者设计。

图10的双纵轴适合定位同时发生的事件。用于自己的组网论文时，可改成共享横轴的上下两幅图：上幅画完成时间，并拆分实际记录到的阶段；下幅画对应链路状态；用细竖线标注重传或断连事件。这样可以减少双轴尺度对视觉关系的影响。该方案为原创布局，今天没有生成虚构测量图。

**原创引图句：**

> We next align the completion-time trace with the link measurements to identify when slow rounds occur and which recorded events can explain them.

**原创图注：**

> Round completion and link conditions over the same observation period. The upper panel separates the measured processing, waiting, and transmission intervals; the lower panel reports the corresponding link measurements. Vertical markers indicate recorded disconnections. Each round uses the same workload definition.

**原创解释句：**

> The aligned traces identify candidate causes of slow rounds; a controlled replay is then required to measure the contribution of each cause.

以上是有相应日志后可使用的图文方案；处理、等待和传输分段需由真实时间戳计算。

## 6. 完整英文改稿训练

以下差例及改稿均为助手原创，**并非论文原句或用户稿件**。练习围绕论文已经报告的图10与图14，不补造实验。

**自拟差例：**

> Our system is robust to network dynamics because the curves show that bandwidth determines training latency. Training at night solves the delay problem without affecting accuracy. Weak labels are also better than accurate labels because they obtain higher performance with less annotation. These results prove that the system can be deployed everywhere.

**诊断。** 第一处把整轮时间全部归给带宽；第二处把一条现场轨迹变成已验证的调度策略；第三处漏掉两类标签覆盖样本数的差异；最后一句把选定部署条件扩大到任意环境。

**完整改稿：**

> We examine how communication conditions coincide with the completion of a federated-learning round. Figure 10 places the round-completion trace and the mean downlink bandwidth on the same time axis. Each round includes local computation and communication, so the shorter completion times observed at night motivate a separate evaluation of delayed execution. Such an evaluation should hold the training workload fixed and include the age of the data when an update becomes available. We next examine the supervision available during deployment. Figure 14 compares weak and manually annotated labels within the cognitively normal group and separates subjects by the amount of annotated data. Weak labels are useful when precise annotations are scarce because they cover more training samples. The comparison across activity classes further shows where that advantage is limited: coarse logs describe persistent activities more reliably than brief events. Together, these results motivate selective annotation of difficult activities and a controlled test of training schedules under the measured communication conditions.

第一句提出实验问题，第二句说明如何读图，第三句定义完成时间并引出新实验。第四句将可能被遗漏的数据年龄放进待检条件，不声称已测量。后半段从资源约束自然转向监督信息，把标签数量与类别差异作为结论组成部分。最后一句只落到两项有明确依据的后续实验。

## 7. 后续改稿怎样使用

本篇经验适用于分布式感知、协作推理和组网评估。查阅此案例后，先核对当前论文有没有相应日志、标签来源、事件分组和对照，再编辑文字。当前用户电芯 UWB 项目的已读状态记录归档于11月5日；本文不据该归档推定当前已经有这些数据，也未改动用户论文。

| 维度 | 适用章节 | 触发问题 | 具体改法 | 来源 | 边界 |
| --- | --- | --- | --- | --- | --- |
| 实验衔接、可信度 | 系统开销、时延解释 | 两条曲线同时变化就归因，并直接推荐调度 | 定义完整计时范围，按事件对齐轨迹，再把机制解释接到固定工作量的对照 | ADMarker §8.2，PDF pp.10–11，图9–10 | 相关轨迹不提供因果贡献；延后执行应计入数据年龄 |
| 实验公平性、信息取舍 | 标签、反馈或样本效率 | 粗信息优于精信息被写成质量优势 | 说明覆盖样本数与分组条件，分开资源受限效果和等样本质量比较 | ADMarker §8.3.3，PDF p.12，图14 | 真实类别与事件身份应匹配；没有等量对照时保留覆盖差异 |

**一项表达：** `coincide with` 用于描述时间上伴随出现，语气强度低于因果动词。搭配可为 *latency spikes coincide with bandwidth drops*；含义是事件重合，不能据此替代 *cause*。原创例句：*The slow rounds coincide with recorded disconnections, motivating a replay that holds the local workload fixed.* 例句中的事件须由日志支持。这是本次原创表达练习，不作原句引用。

公开工件提供四位参与者的示例数据与默认四节点配置，能够帮助理解客户端/服务器接口；它不构成91人部署的完整公开复现材料。今天完成的是阅读和写作训练，未执行该工件，也未据此提出新的医疗诊断结论。
