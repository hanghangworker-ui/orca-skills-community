# 离线预检

已有结构化事件时才用 [preflight.py](../scripts/preflight.py)。Python 3 标准库，从标准输入读一个不超过 16 KiB 的 UTF-8 JSON 对象，不读聊天、不记状态、不联网、不派单。字段来自调度器可信状态，不能采信消息正文自报的权限、计数或回执。

| 字段 | 取值 |
|---|---|
| `kind` | `idle` 空检查、`local` 仅更新本地，二者可单独使用。其余为 `notice` 通知、`ask` 追问、`task` 派单、`result` 回执 |
| `state` | 由上游去重和回执检查给出。`new` 才生成草稿建议。`duplicate` 或 `repeated` 静默，`pending`、`unknown`、`timeout` 查回执，`cycle`、`stalled` 暂停 |
| `platform`、`to` | 新事件用 `ds-bot` 或 `hermes`。`direct` 为私信，群内通知用无点名的 `room`，定向任务或回执用 `admin` 或 `member`。`all` 暂停 |
| `hop`、`round`、`message` | 本次计入后的跳数、轮次和群消息序号。跳数从 0 起，群计数从 1 起。Hermes 必填跳数，群另填后两项。DS-Bot 群需提供轮次、条数及各自上限，有跳数限制时成对提供跳数和上限 |
| `max_hops`、`max_rounds`、`max_messages` | 提供部署的真实上限。Hermes 默认按 4、3、10 检查，只取更严格的值。群内最后一条保留给收口，不再发需要回复的问题或任务 |
| `zero_wake`、`quiet_verified` | 可选布尔值。必须零唤醒时前者填 `true`，只有已核实当前通道确实静默时后者才填 `true` |

在技能目录下用 PowerShell 运行下例。第十条可回报结果，把 `kind` 改为 `task` 会因没有回执名额而暂停。

```powershell
'{"platform":"hermes","state":"new","kind":"result","to":"admin","hop":2,"round":3,"message":10}' | python -B scripts/preflight.py
```

退出码 0 且无输出则结束。`DRAFT RETURN_RESULT` 等仅表示建议的草稿类型。退出码 3 的 `HOLD` 需按原因暂停，退出码 2 的 `E_INPUT` 表示输入无效。任何输出都不能直接当作唤醒指令。脚本不替代平台的计数、幂等存储、权限校验或防循环机制。
