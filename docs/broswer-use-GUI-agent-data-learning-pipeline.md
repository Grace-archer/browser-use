# 基于 browser-use 构建 GUI Agent 数据资产闭环学习文档

## 1. 文档目标

本文档用于指导一个面向学习、科研和求职展示的 GUI Agentic RL 项目：

> 使用 browser-use 采集强模型 GUI 操作轨迹，再通过 verifier、replay、清洗和评估，把这些轨迹变成可以用于 SFT / DPO / RL 训练 7B 小模型的数据资产。

这个项目的核心不是简单调用 browser-use 完成网页任务，而是围绕 GUI Agent 后训练构建一个完整的数据闭环：

```text
可复现 GUI 任务环境
    ↓
browser-use + 强模型 API 作为 Teacher Agent
    ↓
采集 observation-action-result 轨迹
    ↓
程序化 verifier / reward 判断
    ↓
replay 校验与数据清洗
    ↓
构建 SFT / DPO / RL 数据集
    ↓
训练和评估 7B Student GUI Agent
```

最终目标是将 browser-use 从一个“执行工具”升级为一个“数据生产与评估基础设施”。

---

## 2. 项目定位

### 2.1 不建议的定位

不建议把项目定位成：

> 我使用 browser-use 调用大模型完成了一些浏览器任务。

这个定位价值较弱，因为它主要展示的是已有框架和强模型 API 的能力，而不是你自己的系统能力。

### 2.2 推荐的定位

推荐将项目定位为：

> 基于 browser-use 构建 Web GUI Agent 数据采集、清洗、评估与小模型后训练系统，使用强模型 API 生成多步浏览器操作轨迹，通过程序化 verifier 和 replay checker 清洗数据，并对 7B 小模型进行 SFT / DPO / RL 后训练。

这个定位覆盖了 Agent 工程中最关键的能力：

- 可复现环境设计
- Agent 轨迹采集
- reward / verifier 设计
- 数据清洗与 replay
- 评估集构造
- Teacher-Student 蒸馏
- 7B 小模型后训练
- Agentic RL 实验闭环

---

## 3. 为什么第一阶段选择 browser-use

browser-use 的优势在于它已经封装了浏览器 Agent 的基本执行能力，包括页面观察、动作生成、点击、输入、滚动和多步任务执行。

对于当前阶段，它适合作为：

- Teacher Agent 执行框架
- 浏览器 GUI 操作执行器
- 轨迹采集入口
- 后续 7B Student Agent 的动作执行壳

但它不应该成为项目的全部。项目真正有价值的部分应该是你在 browser-use 之上补齐的四个模块：

1. 可复现任务环境
2. 轨迹记录系统
3. verifier / reward 系统
4. replay / 数据清洗 / 评估系统

---

## 4. 整体系统架构

建议将系统拆成七层：

```text
任务环境层 Task Environment
    ↓
Agent 执行层 Agent Runtime
    ↓
动作执行层 Action Executor
    ↓
轨迹记录层 Trajectory Recorder
    ↓
验证奖励层 Verifier / Reward
    ↓
数据处理层 Cleaning / Replay / Dataset Builder
    ↓
训练评估层 SFT / DPO / RL / Evaluation
```

### 4.1 任务环境层

负责提供一组可复现 Web GUI 任务。

第一阶段建议不要直接使用真实互联网网页，而是构建或选择可控的 Web GUI sandbox，例如：

- 表单填写系统
- 模拟设置页
- 模拟电商搜索页
- 模拟文件管理器
- 模拟后台管理系统
- 多步骤流程页面

每个任务都必须具备：

- reset 能力
- 初始状态固定
- 任务目标明确
- 最大步数限制
- 程序化 verifier
- 任务难度标签

### 4.2 Agent 执行层

第一阶段使用：

```text
browser-use + 强模型 API
```

作为 Teacher Agent。

后续训练 7B 模型后，可以替换为：

```text
browser-use + 7B Student Model
```

这样可以在同一个环境和评估集上比较：

- API Teacher Agent
- 原始 7B 模型
- SFT 后 7B 模型
- DPO 后 7B 模型
- RL 后 7B 模型

### 4.3 动作执行层

第一阶段动作空间不要复杂，建议只支持以下动作：

```text
click(target)
type(text)
press(key)
scroll(direction)
wait()
finish(answer)
```

尽量避免一开始就依赖纯坐标点击。优先使用语义 target、DOM target 或可解释的元素描述。

动作空间越稳定，后续 replay 和训练越容易。

### 4.4 轨迹记录层

每一步都应记录：

- 当前任务 ID
- 当前 step index
- observation
- 页面 URL
- 页面元素摘要
- 模型原始输出
- 解析后的 action
- action 执行结果
- 当前截图路径或状态 hash
- 是否发生异常
- 当前 reward
- 是否 done

轨迹记录层是整个项目的数据基础。

### 4.5 验证奖励层

每个任务都要有程序化 verifier，尽量不要依赖 LLM judge 作为主 reward。

示例：

| 任务类型 | verifier 判断方式 |
|---|---|
| 表单填写 | 检查提交结果或后端状态 |
| 设置修改 | 检查配置值是否等于目标值 |
| 搜索选择 | 检查目标 item 是否被选中 |
| 文件管理 | 检查指定文件或文件夹是否存在 |
| 多步流程 | 检查最终页面状态和中间业务状态 |

第一版 reward 可以很简单：

```text
成功完成任务：+1.0
未完成任务：0
无效动作：-0.05
超过最大步数：-0.2
错误提交：-0.5
危险动作或越权动作：-1.0
```

核心原则：

> reward 必须可信，复杂度可以后置。

### 4.6 数据处理层

数据处理层负责把原始轨迹变成训练数据。

主要包括：

- schema validator
- action validator
- replay checker
- reward checker
- 去重
- 质量打分
- SFT 数据构造
- DPO pair 构造
- RL rollout 数据整理

### 4.7 训练评估层

训练顺序建议为：

```text
Base 7B
  ↓
SFT
  ↓
DPO
  ↓
小规模 GRPO / PPO / RFT
```

不要一开始直接做 RL。RL 必须建立在稳定环境、可靠 reward、干净轨迹和隔离评估集之上。

---

## 5. 第一阶段最小闭环

第一阶段不要追求大规模，而是先跑通完整闭环。

推荐目标：

```text
3 个 Web GUI 任务
每个任务运行 20 次
共采集约 60 条原始轨迹
清洗出 10-30 条高质量轨迹
建立一个最小 eval set
```

### 5.1 建议选择的 3 个任务

#### 任务 1：表单填写任务

目标示例：

> 在用户资料页填写姓名、邮箱和城市，并点击提交。

验证方式：

- 检查提交后的页面状态
- 检查保存后的字段值
- 检查 success toast 或后端状态

#### 任务 2：设置开关任务

目标示例：

> 打开设置页面，将“邮件通知”切换为开启状态。

验证方式：

- 检查 toggle 状态是否为 true
- 检查配置对象中的 notification_enabled 是否为 true

#### 任务 3：搜索选择任务

目标示例：

> 在搜索框中搜索指定商品，并选择正确的商品卡片。

验证方式：

- 检查搜索关键词
- 检查被选中 item 的 ID
- 检查最终详情页是否对应目标 item

---

## 6. 轨迹数据 Schema

建议将原始轨迹统一保存为 JSONL，每一行是一条 episode。

### 6.1 Episode 级字段

```json
{
  "episode_id": "form_001_run_0001",
  "task_id": "form_001",
  "task_type": "form_filling",
  "instruction": "填写姓名、邮箱和城市并提交表单",
  "env_id": "web_gui_sandbox_v1",
  "source_agent": "browser-use-api-teacher",
  "source_model": "api_teacher_model_name",
  "initial_state": {},
  "steps": [],
  "final_state": {},
  "success": true,
  "reward": 1.0,
  "step_count": 6,
  "max_steps": 15,
  "failure_reason": null,
  "replay_status": "not_checked",
  "quality_score": null,
  "created_at": "2026-07-13T00:00:00Z"
}
```

### 6.2 Step 级字段

```json
{
  "step_index": 0,
  "observation": {
    "url": "http://localhost:3000/profile",
    "text": "页面中包含姓名输入框、邮箱输入框、城市下拉框和提交按钮",
    "elements": []
  },
  "model_output": "点击姓名输入框",
  "action": {
    "type": "click",
    "target": "姓名输入框",
    "text": null,
    "key": null
  },
  "execution_result": {
    "status": "success",
    "message": "姓名输入框获得焦点"
  },
  "reward": 0.0,
  "done": false,
  "error": null
}
```

### 6.3 为什么要自定义 Schema

不要完全绑定 browser-use 的内部日志格式。

原因是：

- 后续可能迁移到 OSWorld 或其他 GUI 环境
- 后续可能替换 teacher model
- 后续需要训练 SFT / DPO / RL，不同训练方式需要不同数据视图
- 自定义 Schema 更容易做 replay、清洗和评估

建议将 browser-use 原始日志作为 raw log 保存，同时转换成自己的标准 trajectory schema。

---

## 7. Verifier 设计原则

### 7.1 Verifier 的职责

verifier 只回答一个问题：

> 任务是否真的完成？

它不应该被模型输出的自然语言影响，而应该根据环境状态判断。

### 7.2 不推荐的 verifier

不推荐第一版使用：

```text
让 LLM 判断任务是否完成
```

因为 LLM judge 容易受到模型回答影响，也可能误判 GUI 状态。

### 7.3 推荐的 verifier

推荐使用程序化规则：

```text
读取页面状态 / DOM / 后端状态 / 本地状态
判断目标条件是否满足
```

示例：

```text
任务：将昵称修改为 Alice
verifier：读取 profile.name，判断是否等于 Alice
```

```text
任务：开启邮件通知
verifier：读取 settings.email_notification，判断是否为 true
```

```text
任务：选择商品 iPhone 15
verifier：读取 selected_product_id，判断是否等于目标商品 ID
```

### 7.4 Reward 不要太早复杂化

第一阶段 reward 可以只分三档：

```text
成功：1.0
失败：0.0
非法或危险操作：-1.0
```

等环境稳定后，再加入：

- 步数惩罚
- 无效动作惩罚
- 重复动作惩罚
- 错误提交惩罚
- 中间状态奖励

---

## 8. Replay 设计原则

Replay 是 GUI Agent 数据清洗中最重要的一步。

### 8.1 Replay 的目的

Replay 用来判断轨迹是否真实、稳定、可复现。

流程：

```text
reset 任务环境
  ↓
读取原始轨迹
  ↓
按 step 顺序重新执行 action
  ↓
检查每一步是否可执行
  ↓
检查最终 verifier 是否通过
  ↓
标记 replay_pass / replay_fail
```

### 8.2 Replay 需要检查什么

至少检查：

- 目标元素是否存在
- action 是否可执行
- 页面状态是否符合预期
- 中间是否出现异常
- 最终 verifier 是否通过
- replay 步数是否和原始轨迹一致或近似一致

### 8.3 Replay 失败不一定直接删除

Replay 失败的数据可以分为几类：

| 类型 | 处理方式 |
|---|---|
| 元素不存在 | 标记为不可复现，通常不进 SFT |
| 页面加载超时 | 可重试或降低质量分 |
| action 格式错误 | 修复解析器或丢弃 |
| 最终 verifier 失败 | 可作为 DPO rejected 数据 |
| 中途异常但可恢复 | 可作为失败恢复训练数据 |

---

## 9. 数据清洗 Pipeline

原始轨迹不能直接用于训练。推荐清洗流程如下：

```text
raw trajectories
  ↓
schema validation
  ↓
action validation
  ↓
verifier consistency check
  ↓
replay check
  ↓
deduplication
  ↓
quality scoring
  ↓
dataset split
  ↓
SFT / DPO / RL dataset building
```

### 9.1 Schema Validation

检查字段是否完整：

- episode_id
- task_id
- instruction
- steps
- observation
- action
- execution_result
- success
- reward

缺失关键字段的数据进入 quarantine，不直接训练。

### 9.2 Action Validation

检查 action 是否合法：

- action type 是否属于允许集合
- target 是否存在
- type 动作是否包含 text
- press 动作是否包含 key
- finish 是否符合终止条件

### 9.3 Verifier Consistency Check

检查模型声明和 verifier 是否一致：

| 情况 | 处理 |
|---|---|
| 模型说完成，verifier 成功 | 高质量候选 |
| 模型说完成，verifier 失败 | 标记提前 finish |
| 模型未完成，verifier 成功 | 可保留但需分析 |
| 模型失败，verifier 失败 | 可作为 rejected / RL 失败样本 |

### 9.4 Deduplication

至少做两层去重：

- 完全相同 instruction + action sequence 去重
- 同一任务下高度相似轨迹降采样

避免数据集中充满重复路径，导致小模型只记模板。

### 9.5 Quality Scoring

可以为每条轨迹打一个质量分：

```text
quality_score = success_score
              + replay_score
              + action_validity_score
              + efficiency_score
              + safety_score
```

第一版可以简单设计：

| 条件 | 分数 |
|---|---|
| verifier 成功 | +40 |
| replay 成功 | +30 |
| 无非法 action | +10 |
| 步数低于阈值 | +10 |
| 无重复无效动作 | +10 |

得分高的数据进入 SFT，得分低但有对比价值的数据进入 DPO rejected 或失败分析集。

---

## 10. 训练数据构造

### 10.1 SFT 数据

SFT 只使用高质量成功轨迹。

推荐筛选条件：

```text
success = true
replay_status = pass
quality_score >= threshold
step_count <= max_reasonable_steps
```

SFT 的学习目标是：

> 让 7B 模型学会 observation → action 的基本 GUI 操作格式。

### 10.2 DPO 数据

DPO 需要构造 chosen / rejected pair。

常见 pair 类型：

```text
成功轨迹 > 失败轨迹
短成功轨迹 > 长成功轨迹
replay 成功轨迹 > replay 失败轨迹
正确 finish > 提前 finish
有效 action > 无效 action
失败恢复成功 > 失败后继续乱点
```

DPO 的学习目标是：

> 让 7B 模型偏好更正确、更短、更稳定、更可复现的 GUI 操作策略。

### 10.3 RL 数据

RL 不依赖固定离线轨迹，而是让模型在环境中 rollout。

第一版只建议在最稳定的任务上做小规模实验：

- 任务数量：10-20 个
- 每个任务 rollout 多次
- reward 来自 verifier
- 不使用 LLM judge 作为主 reward

RL 的学习目标是：

> 让模型通过环境反馈进一步提升任务完成率和失败恢复能力。

---

## 11. 评估集设计

评估集必须与训练集隔离。

不要简单随机切分轨迹，而应按任务模板、场景和布局切分。

### 11.1 第一版评估集规模

建议第一版 eval set：

| 难度 | 数量 |
|---|---|
| Easy | 8 |
| Medium | 8 |
| Hard | 4 |

共 20 个任务。

### 11.2 评估指标

建议至少记录：

- task success rate
- average step count
- invalid action rate
- repeated action rate
- early finish rate
- timeout rate
- replay success rate
- failure recovery rate

这些指标比单纯 accuracy 更能体现 GUI Agent 能力。

### 11.3 Baseline 对比

最终至少比较：

```text
API Teacher Agent
Base 7B Agent
SFT 7B Agent
DPO 7B Agent
RL 7B Agent
```

即使 7B Student 远弱于 API Teacher，只要经过 SFT / DPO 后相比 Base 7B 有明显提升，就是有效结果。

---

## 12. 第一周具体行动计划

### Day 1：跑通 browser-use

目标：理解 browser-use 的执行流程。

需要观察：

- 如何传入任务 instruction
- 如何调用 LLM
- 如何获取页面 observation
- 如何输出 action
- 如何执行 click / type / scroll
- 是否有 step log
- 是否能插入自定义 recorder

产出：

- browser-use 可以跑通一个示例任务
- 记录一条最原始的执行日志

### Day 2：设计 3 个最小 Web GUI 任务

任务建议：

1. 表单填写
2. 设置开关
3. 搜索选择

每个任务写清楚：

- instruction
- 初始状态
- 成功条件
- 最大步数
- verifier 规则
- 失败类型

产出：

- 3 个任务规格说明
- 每个任务可 reset

### Day 3：接入 verifier

目标：每个任务都可以自动判断成功或失败。

产出：

- 3 个程序化 verifier
- 每个 verifier 可以独立运行
- 不依赖 LLM judge

### Day 4：实现 trajectory recorder

目标：browser-use 每执行一步，都能保存成标准 step。

需要记录：

- observation
- model_output
- parsed action
- execution_result
- reward
- done
- error

产出：

- 原始轨迹 JSONL
- 标准轨迹 JSONL

### Day 5：批量采集 teacher 轨迹

目标：每个任务运行 20 次。

产出：

```text
3 个任务 × 20 次 = 60 条 raw trajectories
```

需要统计：

- 成功率
- 平均步数
- 失败原因
- 无效动作数
- 提前 finish 数

### Day 6：实现第一版清洗器

目标：把 raw trajectories 清洗成 candidate dataset。

清洗规则：

- schema 完整
- action 合法
- verifier 成功
- 步数合理
- 无明显重复无效动作

产出：

- high_quality_sft.jsonl
- rejected_or_failed.jsonl
- cleaning_report.md

### Day 7：做 replay 与小评估集

目标：验证轨迹可复现，并建立最小 eval set。

产出：

- replay_pass 数据
- replay_fail 数据
- 20 个 eval task 设计草案
- 第一周总结报告

---

## 13. 里程碑设计

### Milestone 1：最小数据闭环

完成标准：

- browser-use 能跑自定义任务
- 3 个任务有 verifier
- 采集 60 条轨迹
- 清洗出 10-30 条高质量轨迹
- 可以输出数据报告

### Milestone 2：小规模 benchmark

完成标准：

- 10 个训练任务
- 20 个 eval 任务
- 200-500 条 teacher 轨迹
- replay checker 可用
- 输出 teacher baseline

### Milestone 3：SFT 7B

完成标准：

- 构建 SFT 数据集
- 训练 LoRA / QLoRA 7B 模型
- 比较 Base 7B 与 SFT 7B
- 分析成功率、步数和失败类型

### Milestone 4：DPO / Preference Training

完成标准：

- 构造 chosen / rejected pair
- 训练 DPO 版本 7B
- 与 SFT 版本比较
- 观察是否减少提前 finish、无效动作和冗余动作

### Milestone 5：小规模 RL

完成标准：

- 选择最稳定的 10-20 个任务
- 使用 verifier reward 做 rollout
- 比较 SFT / DPO / RL 模型
- 输出完整实验报告

---

## 14. 求职展示角度

简历或面试中不建议只说：

> 使用 browser-use 做 GUI Agent。

更好的表达是：

> 基于 browser-use 构建 Web GUI Agent 数据采集与评估框架，使用强模型 API 生成多步 GUI 操作轨迹，通过程序化 verifier、replay checker 和质量打分清洗数据，并构造 SFT / DPO / RL 数据集，对 7B 小模型进行后训练，在自建 Web GUI benchmark 上提升任务成功率并降低无效动作率。

面试中可以重点讲四个问题：

1. 为什么不能直接用 API 轨迹训练？
2. 为什么 reward 必须依赖 verifier？
3. 为什么 replay 是 GUI Agent 数据清洗的关键？
4. 为什么先 SFT / DPO，再做 RL？

如果能把这四个问题讲清楚，说明你真正理解 Agentic RL 的工程难点。

---

## 15. 最重要的原则

### 原则 1：先环境，后模型

没有稳定环境，训练结果不可解释。

### 原则 2：先 verifier，后 reward shaping

没有可靠 verifier，复杂 reward 只会制造噪声。

### 原则 3：先 replay，后 SFT

不能 replay 的轨迹不应该作为高质量模仿数据。

### 原则 4：先 SFT / DPO，后 RL

RL 会放大环境和 reward 的问题，不应该作为第一步。

### 原则 5：先小闭环，后大规模

第一阶段只需要 3 个任务、60 条轨迹和一个最小清洗器。跑通闭环比追求规模更重要。

---

## 16. 推荐的第一步

你现在最应该做的第一件事是：

> 跑通 browser-use，并确认是否可以插入自定义 trajectory recorder。

如果可以插入 recorder，下一步就是做 3 个自定义 Web GUI 任务和对应 verifier。

如果不能方便插入 recorder，就需要在 browser-use 的执行循环外层包装一层 episode runner，把每一步 observation、action、result 和 verifier 结果记录下来。

第一周的关键验收不是模型效果，而是：

```text
browser-use + API teacher
  ↓
自定义 GUI 任务
  ↓
轨迹记录
  ↓
verifier 判断
  ↓
清洗和 replay
```

只要这个闭环跑通，后续训练 7B 模型就是自然扩展。
