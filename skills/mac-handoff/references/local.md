# macOS 终端操作

先看原文有无同名任务。若同名段没有程序标记，手工合并并保留原有所有权机制。项目根必须是独立目录。命令以 zsh 为例，用本机实际项目和任务名替换。默认用 CODEX_THREAD_ID 或 CODEX_SESSION_ID 标识会话，其他宿主需传 --actor 和唯一的本机会话标识。

```sh
tool="$HOME/.agents/skills/mac-handoff/scripts/state.py"
root="$HOME/Projects/示例 项目"
task="export-fix"
python3 -B "$tool" show --root "$root" --task "$task"
```

读返回的 rev、legacy、body、meta 和 current，并按真实信息合并。保存时提供刚读到的 rev，不能从最新版本静默覆盖。指定的 --file 是项目内相对路径，可多次传入。

```sh
python3 -B "$tool" save --root "$root" --task "$task" --rev "$rev" \
  --goal '导出中文' --scope '只改导出模块' --decisions '已确认 UTF-8' \
  --failed '改显示字体无效' --progress '未提交' --proof '定向测试通过' \
  --jobs '无' --next '核对 Excel 导入' --accept '无乱码并通过回归' --file 'src/export.py'
```

每次变更前先重新 show。源端确认停写后 offer --root "$root" --task "$task" --rev "$rev" --to "$receiver"。目标会话先只读核验，再用 claim 和同一组 root、task、最新 rev 接手。不知道对方标识且用户明确选择开放移交时才省略 --to。核对失败就反馈差异，原端确认对方未开始后才 cancel。脚本检查登记的文件，未登记的内容应另外核对。源会话已失效时需明确接管指示，核实停写并备份原文后再人工维护归属。


交出和认领时核对 Git 提交及分支。未登记的新文件仍要单独检查。若原清单里的文件已全部删除并确认不再用于验收，重新保存时显式传 --clear-files。只传 --file 时应列出完整新清单。脚本锁仅约束同一用户下本机安装的协作脚本。
