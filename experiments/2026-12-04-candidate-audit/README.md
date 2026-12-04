# 2026-12-04 候选机制的最小检查

这些脚本核查原创有限模型，不是论文复现、随机信道仿真或板卡实测。解释与直接近邻见[研究记录](../../projects/paper-reading/2026-12-04.md)。

在仓库根目录运行：

```text
python experiments/2026-12-04-candidate-audit/reference_handoff_audit.py
python experiments/2026-12-04-candidate-audit/gain_intervention_counterexample.py
python experiments/2026-12-04-candidate-audit/undersampled_gain_test.py
python experiments/2026-12-04-candidate-audit/sampling-witness-check.py
```

除相位交接脚本仅用标准库，其余需要NumPy。128点增益检查、采样检查与相位检查会更新同名JSON；512点增益检查将结果打印到终端。

| 检查 | 已验证 | 未验证 |
| --- | --- | --- |
| 参考交接 | 选定模型的参考跳变、包内漂移和无重叠歧义 | 主动调度优于固定周期交接、真实硬件相位稳定性 |
| 512点增益干预 | 固定增益两世界同观测；普通分档插值与消元可精确恢复 | 新算法优势与切换成本 |
| 128点增益干预 | 指定网格下双档增益排除另一解释；联合LS和OMP均可恢复 | 连续参数空间的全局唯一性、模拟带宽与噪声条件 |
| 采样时刻 | 同数量同末次时刻的样本可有不同字典秩 | 反馈驱动采样优于固定非均匀采样与FEC |

结果保留达到数值精度的误差，不把浮点零误差当作实际传感精度。
