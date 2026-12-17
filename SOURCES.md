# 来源、改编和使用条件

本库把可复用的工作方法整理成独立技能目录。部分目录保留了经过筛选的参考文件和脚本，部分重新写成适合公开使用的操作说明。没有打包客户端、插件、登录配置、模型、个人记录或会议材料。目录名称相同不表示与其他发行版完全一致。

## 如何区分

- **通用工作流**　日常工作、业务复盘、内容、收工验收、重复失败、活动回顾等以本仓库说明和示例为准。除下列第三方内容外，本库原创部分使用 [MIT](LICENSE) 许可。
- **独立整理的使用说明**　Orca、桌面工具、飞书、抖音、剪映、Linear、Hypit、Hindsight 等入口需要对应工具或用户提供的素材。使用说明不授予第三方服务的权限，未附厂商运行环境。微信条目只处理用户提供的脱敏样例，不提供聊天采集、数据库读取或账号连接。
- **方法练习**　人物视角条目按“问题、判断、反例、验证”重新编写，供讨论与学习，不引用未核实的说法，也没有人物或平台授权背书。所有商标和产品名称属于各自权利人。

## 第三方来源和许可

下表列出借鉴项目与保留许可的位置。原始项目可能继续变化。各目录中的原始声明优先适用于相应部分。外部链接指向其他维护者的资源，使用其代码和素材前请单独审阅。

| 技能 | 来源与范围 | 许可和变更说明 |
|---|---|---|
| gsap-* | [GSAP Skills](https://github.com/greensock/gsap-skills) 的八个指南 | 各目录保留 [MIT 示例](skills/gsap-core/LICENSE)，调整中文触发、可访问性及使用边界。不含 GSAP 运行库 |
| grill-me | [Matt Pocock 的技能集合](https://github.com/mattpocock/skills) | [MIT](skills/grill-me/LICENSE)，整理中文逐轮访谈流程 |
| frontend-design | [Anthropic 技能集](https://github.com/anthropics/skills/tree/main/skills/frontend-design) 的前端方向 | 保留本地版本 [Apache 2.0](skills/frontend-design/LICENSE.txt)，中文使用约定有修订 |
| playwright | [OpenAI Playwright](https://github.com/openai/skills/tree/main/skills/.curated/playwright) 与 [Microsoft CLI](https://github.com/microsoft/playwright-cli) | [Apache 2.0](skills/playwright/LICENSE.txt) 和 [署名](skills/playwright/NOTICE.txt)。调整中文入口、Windows 包装、依赖说明，移除图标依赖 |
| caveman | 参考 [Caveman](https://github.com/JuliusBrussee/caveman) 的简洁表达思路 | [原许可](skills/caveman/LICENSE)，这里改为单次任务的中文短进度，不含常驻模式 |
| design-taste-frontend | [Taste Skill](https://github.com/Leonxlnx/taste-skill) | [MIT](LICENSES/design-taste-frontend.txt)。改写为界面落地清单，未附外部资产库 |
| huashu-nuwa、人物视角及 X 内容练习 | [女娲](https://github.com/alchaincyf/nuwa-skill) | [MIT](LICENSES/huashu-nuwa.txt)。重写为单独使用的中文练习，不搬运原始语料 |
| last30days | [Last 30 Days](https://github.com/mvanhorn/last30days-skill) | [MIT](LICENSES/last30days.txt)。改用人工可复核的资料整理流程，未附采集器 |
| ppt-master | [PPT Master](https://github.com/hugohe3/ppt-master) | [MIT](LICENSES/ppt-master.txt)。本版提供制作和验收方法，不附上游模板与引擎 |
| douyin-video-analyzer | [短视频分析](https://github.com/BigQ749/douyin-video-analyzer-skill) | [MIT](LICENSES/douyin-video-analyzer-skill.txt)。仅保留获准素材的结构分析方法 |
| 项目交接 | 参考 [Table Skills](https://github.com/duoduoler-ops/Table-skills) 的交接思路 | 本库实现项目记录、版本与所有权核对，示例采用虚构项目 |

## 脚本会接触什么

| 入口 | 可选依赖与边界 |
|---|---|
| work-review、event-recap、retry-guard、bot-token-budget | Python 标准库。回执和素材示例只读指定 JSON，预检读标准输入。重复失败辅助函数由调用者提供已授权的只读函数 |
| windows-handoff、mac-handoff | Python 与可选 Git。保存或交出会写指定项目的状态文件和本机状态。先在新测试目录查看帮助，避免把本机状态加入版本库 |
| github-product-scout | 本地整理使用 Python。生成 PDF 另需 ReportLab 与合适的字体。只有明确选择下载才会请求外部仓库，输出保存在指定目录 |
| portrait-poster | 可选 Pillow，用于本地成图文件检查。图像制作需要另有相应能力 |
| playwright | 需要 Node.js 和可用浏览器。包装脚本可通过 npx 下载并执行外部 CLI，先核对来源、版本和网络权限。推荐在隔离测试配置里使用 |
| personal-growth | 附两份离线 HTML 练习，直接本地打开，不包含个人历史 |

请先阅读 [安全说明](SECURITY.md)。找不到出处或授权有争议时，可提出仅含技能名和公开出处的修订建议。
