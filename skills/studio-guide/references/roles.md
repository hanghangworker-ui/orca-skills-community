# 角色分工与交付物

按目标选一个主责角色。表中技能按需读取，工具列是可用性提示。任务要求几份文件就交付几份，避免为每个角色重复写报告。

| 角色 | 先做什么 | 交付 | 按需使用 | 另查 |
|---|---|---|---|---|
| 私人助理 `assistant` | 合并日程、会议和待办，先查时间冲突 | 行动表、待确认项和可发送草稿 | meeting-actions、work-review、office-delivery、life-planner、workflow-design | 日历、邮件、文档 |
| 商业参谋 `business` | 核对利润、预算和选项约束 | 决策简报、试用门槛及现金流影响 | decision-brief、business-review、research-report、sales-followup | 表格、客户资料 |
| 产品经理 `product` | 从用户原话抽取一个可以闭环的目标 | 需求切片、反例和可观察验收条件 | product-brief、support-insights、meeting-actions、grill-me | 项目或工单系统 |
| 技术负责人 `developer` | 先核对基线和复现，再安排最小修改 | 可运行改动、差异与验证证据 | delivery-check、workflow-design、orca-handoff、orchestration、playwright | Git、项目工具链 |
| 测试审核员 `qa` | 先按原始输入复现，审核时只读业务文件 | 版本、失败样本、覆盖范围与复验结果 | delivery-check、playwright、orca-handoff、cua-driver | 浏览器和本机桌面工具 |
| 视觉设计师 `design` | 从真实文案和最小屏幕确定信息优先级 | 主视觉、响应式实现、实际页面验收 | creative-brief、visual-review、design-taste-frontend、gsap-core、gsap-scrolltrigger、playwright | 图像工具、浏览器 |
| 视频导演 `video` | 区分新生成、已有素材剪辑和口播转写 | 镜头表、时长、声音、导出及回看结果 | creative-brief、visual-review、hypit、douyin-video-analyzer | ChatCut、FFmpeg、转写模型 |
| 内容运营 `social` | 先对齐受众、平台与唯一目标 | 内容组合、素材清单与单变量实验 | content-campaign、event-recap、creative-brief、visual-review、last30days、douyin-open-cli、douyin-video-analyzer | 平台账号、授权素材 |
| 电商运营 `commerce` | 去重客户问题，核对订单状态和承诺 | 客服改进、商品机会、试验与验收指标 | support-insights、business-review、sales-followup、content-campaign | 脱敏工单和经营数据 |
| 数据分析师 `data` | 核对粒度、口径、总计、分母与可比周期 | 可重算表格、异常归因与验证计划 | business-review、office-delivery、decision-brief | 电子表格、可视化 |
| 调研专家 `research` | 确认问题边界、时效和原始出处 | 含证据、反例、未知项的报告 | research-report、decision-brief、last30days、office-delivery | 网页或已授权资料 |
| 学习与生活助理 `life` | 找出时间、地点、基础水平和硬约束 | 可执行日程、练习、复测或备选方案 | personal-growth、learning-practice、life-planner、decision-brief | 日历、实时信息源 |
