# 2026-12-03：三个候选的最小机制检查

本目录对应[当日研读与科研点子](../../2026-12-03.md)。数据均由脚本构造，用于检查公式、反例及已有方法能否覆盖当前构造。没有读取用户硬件、运行无线收发或复现作者系统。Python 3可运行前两项，感知字典检查另需NumPy。

| 候选 | 脚本与结果 | 运行后应得到什么 | 结论范围 |
| --- | --- | --- | --- |
| I22，弱重复包的相位权重 | [脚本](wireless_phase_moments.py) · [JSON](wireless_phase_moments.json) | 5种已知相位矩，各枚举10001个权重；与标准线性合并闭式目标的最大差小于3.3×10⁻⁹ | 当前权重构造已由通用线性合并覆盖。误差分布由模型指定，没有解决真实弱包中怎样估计该分布的问题；有效比值不是实测LoRa SER。 |
| I24，迟到样本的仿射状态修复 | [脚本](systems_late_state.py) · [JSON](systems_late_state_results.json) | 16条长度16的序列，256项替换检查；聚合树及直接线性修复与完整重算差异0项，每次树替换4次摘要合并 | 验证固定位置仿射状态的精确关系；没有测FiBA原实现、MCU时间或非线性模型。建树及影响系数准备成本不含在4次内。 |
| I23，已知周期波形的系数可辨识 | [脚本](sensing_identifiability.py) · [JSON](sensing_identifiability_results.json) · [原创图](sensing_identifiability.svg) | 100 ms合成窗口中，例A的标签A没有独立边沿而联合字典秩为3；例B三种不同脉宽仍秩为2，存在完全相同的接收解释 | 周期、宽度与相位作为已知字典，未知量是固定复信道系数。没有模拟传感值变化、噪声、漂移或信道运动，不据此评价完整μTag或真实标签数据恢复率。 |

从仓库根目录运行：

```powershell
python projects/paper-reading/experiments/2026-12-03-candidate-audit/wireless_phase_moments.py
python projects/paper-reading/experiments/2026-12-03-candidate-audit/systems_late_state.py
python projects/paper-reading/experiments/2026-12-03-candidate-audit/sensing_identifiability.py
```

脚本会覆盖自身对应的结果JSON；感知脚本另重生成SVG。主助手已复跑三项、核对结果并查看SVG渲染。精确有理数关系使用断言；浮点值在相同模型下应保持所述误差尺度，末尾小数可能随数值库变化。

这三项检查用于尽早排除“普通加权”“普通摘要树”“不同码名必然可分”被误写成研究突破。它们没有证明三个完整研究问题均无价值；实际剩余困难、直接近邻和下一项最小实验分别见[I22](../../2026-12-03-wireless.md#idea-22)、[I23](../../2026-12-03-sensing.md#idea-23)、[I24](../../2026-12-03-systems.md#idea-24)。
