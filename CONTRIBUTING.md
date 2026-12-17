# 把你做顺手的一件事分享出来

欢迎新方法、改进和反例。一次只改一件明确的事。投稿内容会公开，请先用虚构输入替换真实材料。维护者不会要求你交出密钥、聊天记录或完整工作目录。

## 我只有一个好用的方法

登录 GitHub，打开 [分享卡](https://github.com/hanghangworker-ui/orca-skills-community/issues/new?template=01-share.yml)。可以先照着这个例子写。

> **场景**　每次活动结束都要核对获奖名单和照片。
>
> **做法**　先按匿名作品编号匹配，重名时核对组别。
>
> **试一条**　A 组和 B 组都叫纸桥，只有 B 组的照片获准使用。
>
> **期待结果**　只选 B 组的照片，不能把照片安到 A 组。

有想法但不方便公开材料时，请只描述规则。发现已有技能判断错了，可以 [提交反例](https://github.com/hanghangworker-ui/orca-skills-community/issues/new?template=02-feedback.yml)。

## 我有能直接用的技能

1. 搜 [技能目录](CATALOG.md)。已有相似技能时优先补示例或边界。说明哪些做法来自第三方，核实许可并保留署名。
2. 用 GitHub 的 Fork 创建自己的副本。新建分支，进入 `skills`，使用 **Add file → Create new file**。例如填写 `photo-matcher/SKILL.md`，粘贴 [文件模板](templates/skill.md)。只使用小写英文字母、数字和连字符，目录名与 name 保持一致。
3. 提交到自己的分支。若还有参考材料，放在该目录下的 `references/`，仅添加必要的脱敏示例。可以顺手在 [目录](CATALOG.md) 增加一行。不会改目录也欢迎先提草稿。
4. 回到自己的 Fork，选择 **Contribute → Open pull request**。核对目标为本仓库的 `main`，检查 **Files changed** 只包含本次改动，按模板说明如何试用。详见 [GitHub 提交说明](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request-from-a-fork)。

维护者会读具体内容，核对许可与权限，使用虚构输入复测后再决定合并。提交本身不会直接改主分支。想补充归属说明可以用自己的公开 GitHub 用户名。

## 怎样判断值得收录

- 能说清什么时候用，什么时候不要用。至少给一条可复制的正例、一条相近反例和可观察的结果。
- 必要工具、网络、账号、费用、读写范围和失败后的下一步写明。遇到结果未知先查回执。
- 不打包运行环境、账号、日志、真实对话、客户资料、未经授权的附件或自动执行的安装逻辑。脚本尽量保持可选。
- 只提交你有权分享的内容。原创贡献按本仓库 [MIT 许可](LICENSE) 提供。第三方内容须标出原始出处、适用许可和修改范围，不明确时只提交自己的方法说明。

## 维护者合并前

先看变更和隐藏文件，在干净的临时目录中用可信版本的检查工具检查。不要为了审核直接运行投稿者的脚本。核对同名冲突、相对链接、依赖、正反例和安全边界。新条目要加入目录。维护者确认代码安全后，再在隔离环境运行需要的测试。

```sh
python -B -X utf8 tools/library.py check
python -B -X utf8 -m unittest discover -s tests
```

小改动在原 Pull Request 迭代。涉及外发、账号权限、自动执行或脚本依赖的改动单独说明。发现敏感信息按 [安全说明](SECURITY.md) 处理。
