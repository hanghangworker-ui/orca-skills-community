# 如何辨认同一次失败

## 共享路径失败

八个条目使用同一工具和目录。第一条就报找不到可执行文件，先查解析后的目录、引号和文件存在性。修正后仍用第一条验证返回内容。重开窗口、把第 1 页换成第 2 页，都不能证明路径已修好。

如果第一条已通过，第三条才发现数据缺失，保留前两条。先确定是单条损坏还是共同前置失败。已证实彼此独立时，隔离坏项并核验下一组首条。跨组同一个共享依赖出错时暂停所有依赖组。

## 主命令有效，另有 Hook failed

先看退出状态、目标文件和有效内容。提示含 `plugin contents changed`、`hook approval required` 时，只能推断某个 Hook 需要确认。辨认来源、是否承担必要保护、是否影响这一步。别从一行提示推断具体插件，也别把它当作自动审批依据。

| 可查证的层次 | 可以说什么 | 不能外推什么 |
|---|---|---|
| 本机配置文件 | 指定项已写入 | 进程已经重载 |
| 同工作区的新进程 | 新进程读到预期状态 | 旧会话已经生效 |
| 原会话在相同条件下复验 | 该场景本次是否重现 | 所有环境永远不会重现 |

保留原会话的工作和接续点。只查配置时到第一层就够。只有需要验证现场、且已有权限时才继续。出现新风险时即时报告，不被告警去重规则压掉。

## 可直接复用的只读循环

从技能的 `scripts` 目录导入。传入还没有执行的条目，禁止传入已启动的异步任务。此函数不运行终端命令、不连接插件、不读取凭据。被传入的函数必须只读，调用方负责确认权限、目标与保护。可选告警只传已核实的稳定分类，未知保护用 `protection_missing=True`。

```python
from pathlib import Path
from guarded_reads import BatchStopped, Read, guarded_reads

def load_text(path):
    return Read(Path(path).read_text(encoding="utf-8"))

def verify_text(path, text):
    return text.startswith("# ") and len(text.splitlines()) >= 2

def review(paths, seen):
    try:
        return guarded_reads(paths, load_text, verify_text, warned=seen)
    except BatchStopped as exc:
        # exc.verified 为已通过的前缀，exc.index 为待核对下标，从零算起。
        # 修正后只提交 paths[exc.index:]，先验证原样本。
        raise
```

只有确认安全的临时读取故障才由读取函数抛出 `TemporaryReadError(等待秒数)`。默认等待预算 60 秒，超出就停止并说明服务建议时间。验证器报错不会触发重新读取。调用其他语言的工具也遵循同样顺序，等首件校验完成再排后续任务。

## 反例

- 导出作业已返回编号且进度从 20% 变为 45%，沿用原任务，不报失败。
- 发布按钮超时，先按业务唯一键查原记录。查不到回执仍不重发，保留未知。
- 普通日志中有旧错误，本次输出和时间都正确，不因历史文本重做。
