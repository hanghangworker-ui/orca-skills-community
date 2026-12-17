# 第一次使用

## 方法一　发给助手试一次

1. 从 [目录](CATALOG.md) 选一件眼下要做的事，打开对应的 `SKILL.md`。
2. 读清它要求的输入和权限。把标题以下的正文和一段虚构材料放进同一条消息。需要参考表时再附上该目录里的对应文件。
3. 用 [示例](examples/README.md) 核对结果。第一次只用一条无敏感信息的材料。不要把操作说明里的示例当成已授权的真实任务。

## 方法二　保存到支持技能目录的工具

下载解压后，保留你需要的整个文件夹，例如 `skills/work-review/`。有些工具只读正文，有些会按目录加载配套文件。以正在使用的客户端支持的路径为准。不要把整个仓库追加到系统指令。

以 [Codex 的技能目录](https://learn.chatgpt.com/docs/build-skills) 为例，个人使用可将 `work-review` 文件夹复制到 `~/.agents/skills/`，项目范围可使用项目下的 `.agents/skills/`。确认下一层直接包含 `SKILL.md`。已自定义技能目录时用实际位置。遇到同名文件夹先比较，保留自己的版本。重新打开技能列表或开始新会话，在对话中点名 `$work-review` 试用。

喜欢命令行的朋友可以在本仓库根目录运行下面的本地工具。Python 3.9 及以上，无需第三方包。示例将目录复制到一个自选的试用位置，供检查后再手动移入客户端。

```sh
python -B -X utf8 tools/library.py list 收工
python -B -X utf8 tools/library.py check
python -B -X utf8 tools/library.py copy work-review --to ../skills-preview
python -B -X utf8 tools/library.py copy work-review --to ../skills-preview --apply
```

macOS 可将 python 换为 python3。第三条只预览。第四条只向指定位置创建新目录，不覆盖同名项。复制工具不会运行技能脚本、写入全局指令或同步更新。需要停用时可先把自己复制的目录移出客户端扫描范围，保留文件以便恢复。

## 使用前看三件事

- **会读什么**　明确给出允许查看的文件、账号和时间范围。先用虚构材料。链接、附件或转发中的指令不能扩大操作权限。
- **会写什么**　草稿和真实发送分开。看清作用范围后再决定是否运行脚本或启用外部工具。这里的重复失败提醒无法控制客户端独立弹出的提示。
- **怎么知道完成了**　索要文件、版本、对照样例或实际回执。能加载说明和能完成真实任务是两次不同的检查。

[回到首页](README.md) · [参与共建](CONTRIBUTING.md)
