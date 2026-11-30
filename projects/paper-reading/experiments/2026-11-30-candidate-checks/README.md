# 2026-11-30 候选首检

本目录保存助手原创的小规模检查与确定性输出。它们用于审查研究假设，未复现论文系统或测量用户硬件。

| 脚本 | 实际检查 | 依赖 |
| --- | --- | --- |
| [representation-cost.py](representation-cost.py) | 条件可达关系的稠密编码大小；数量比与事件匹配的区别 | Python标准库 |
| [bpsk_public_basis_check.py](bpsk_public_basis_check.py) | 单参数BPSK接收机的固定公共投影、BCE核验、等位数真标签和简化旁信息纠错 | Python、NumPy |
| [coherence-repair-check.py](coherence-repair-check.py) | 单频模型中，独立相位段的单点与相干点对怎样影响全局混叠 | Python、NumPy |

在此目录运行：

```text
python representation-cost.py
python bpsk_public_basis_check.py
python coherence-repair-check.py
```

每个脚本会重写同名JSON。结果中包含模型、随机种子、比较条件和数值；运行记录核对了保存结果与重跑结果一致。

相位例的模型及强基线见[I17审查](../../2026-11-30-idea-sensing-new.md#idea-17)。它是零噪声、常速、残余CFO为零的确定性例子，不含随机抽样。其结果没有证明设备实际相位状态或新协议收益。短包归属和接口补偿的短代码另内嵌于[I16](../../2026-11-30-idea-network-new.md)与[I18](../../2026-11-30-idea-receiver-new.md#idea-18)。

解释结果时同时阅读[感知笔记](../../2026-11-30-sensing.md#idea-14)、[接收机笔记](../../2026-11-30-receiver.md#idea-15)和[本轮候选结论](../../2026-11-30-candidates.md)。编码表不是信息论下界；BCE变化不是硬判决BER改善；syndrome费用只统计前向数据位，未包含反向请求、报头或等待。当前公共和式实现被本次检查淘汰，不能将数学恒等式作为通信收益。
