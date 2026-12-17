# PowerShell 操作

先读现有状态文件的标题和目标段。show 只识别脚本标记，legacy 为真或发现原有同义任务时不要 save 新段。沿用原结构手工合并，在原段记录任务 ID、当前写入方和待接手方。源端停写并登记后，由目标核对原段版本和关键文件，回读无冲突后更新为新写入方，再开始工作。只读审核不移交修改权。

有未提交成果时，给下面的 save 命令追加 --file 'src/export.py' 等相对路径，可重复指定。脚本写入 SHA-256，在 offer 和 claim 时重算，差异会阻止交出。若文件删除或变更，先核实，再取消待交接并按最新完整清单保存。未列出的文件仍须人工核对。

用实际安装目录。下面示例假定技能位于个人 .agents 目录。所有参数作为独立字符串传入，中文路径用引号。先核实项目目录和任务 ID，保留范围内的原信息，记录失败原因而非整段日志。

```powershell
$base = Join-Path $HOME '.agents'
$scriptPath = Join-Path $base 'skills/windows-handoff/scripts/state.py'
$target = @('--root', '.\示例项目', '--task', 'export-fix')
$old = python -X utf8 $scriptPath show @target | ConvertFrom-Json
$old
# 确认没有同名他人任务。下面内容仅为示例，按实际替换。
python -X utf8 $scriptPath save @target --rev $old.rev --goal '导出中文' --scope '只改导出模块，不发布' --decisions '用户确认 UTF-8' --failed '改界面字体无效，文件解码就错' --progress '修改未提交，尚未回归' --proof 'src/export.py，定向用例通过，未测 Excel' --jobs '无' --next '核对 Excel 打开结果' --accept '中文无乱码且原测试通过'
```

每次写前 show，使用返回的最新 rev。冲突时重读合并再写。show 返回旧元数据和当前 Git 基线。dirty 仅是提示，两次 dirty 相同不能证明内容相同。对影响验证的文件使用 Get-FileHash -LiteralPath 核对。已有其他结构就按原结构增量更新，不强行转换。仅本地保存，不自动提交。

同目录接续时优先用宿主可用的全新会话工具，带根目录、任务 ID、限制、第一步、验收和只读核对要求。检查新会话回执的目录和版本。源端停写，用 offer @target --rev 最新值 --to 目标线程ID，告知对端可接手。接手端重新 show，确认无差异且已获授权，用 claim @target --rev 最新值，再开始工作。手动换会话、确认交出且未知接手 ID 时可省略 --to，先到的合格接手方认领。只保存不能自动 offer。旧端还持有时先确认其已停写并完成移交。原端仅在确认对方未开始时用 cancel 收回待接手状态。若源会话已不可用，按用户明确的接管指示核实停写，备份后人工更正对应段 owner 和 pending，回读后再继续。

身份默认读取 CODEX_THREAD_ID 或 CODEX_SESSION_ID，缺失时用 --actor 传稳定且唯一的会话 ID。锁仅协调同用户本机此脚本的写入，不能禁止编辑器、其他机器或不同任务修改业务文件。跨设备不共享锁。


交出和认领时核对 Git 提交及分支。未登记的新文件仍要单独检查。若原清单里的文件已全部删除并确认不再用于验收，重新保存时显式传 --clear-files。只传 --file 时应列出完整新清单。脚本锁仅约束同一用户下本机安装的协作脚本。
