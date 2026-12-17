# 从核对资料生成交付物

先确认当前任务是否要文件。只要比较时直接给可点击的仓库、证据和结论。选定版本后，先把**准备给收件人看的项目字段**写成 UTF-8 JSON，原始聊天、内部记录和不宜公开的地址放在清单之外。

## 最小实用清单

下例中的价格和套数仅用于演示计算。示例使用公开项目的固定版本，正式使用时按实际核价和核对日替换。

```json
{
  "title": "户外创客课选型",
  "as_of": "2026-12-17",
  "intro": "优先验证晴天读数，阴天改用方位演示。",
  "basis": "演算用假设单价，含打印耗材和记录卡，未计人工、运费及机时。",
  "projects": [
    {
      "no": "06",
      "name": "太阳时钟",
      "repo": "RyanDMott/equatorial-sundial",
      "rev": "5ece8a9cdabb0969b9534ca3c5d1009226347e4e",
      "licenses": [["MIT", "LICENSE"]],
      "files": ["equatorial_sundial.scad", "solar.py"],
      "controller": "无需开发板",
      "source": "OpenSCAD 模型和太阳位置计算脚本已公开。",
      "rights": "分发 MIT 许可代码时保留版权和许可声明。",
      "test": "改为当地经纬度与时区，在两个时刻核对影子。",
      "activity": "孩子先预测影子方向，用 AI 整理观察结果，再解释偏差。",
      "bom": [["耗材，克", 50, 0.06, 0.08], ["记录卡", 1, 2, 3]],
      "units": 2
    }
  ]
}
```

- 顶层必填 `title`、`as_of`、`basis`、`projects`。把特定选款建议放到 `intro`，筛选子集时自动省略。共用 `basis` 只写整体口径，不写未选项的编号、数量与金额。
- 每项至少要有数字字符串 `no`、短名 `name`、仓库 `repo`、完整小写提交号 `rev`。项目链接、版本链接和许可链接自动生成。编号不重复。交付前补全其余已核信息。
- `licenses` 每条为范围名称、许可文件相对路径。混合许可分行，无许可留空，在 `rights` 写明缺口。README 有单独限制时一并链接。文件名保持原大小写。`files` 只列建议先看的文件，打包仍获取完整快照。`evidence` 可写多条 `["报价名称与数量档", "https://…"]`，须是已核的公开 HTTPS 链接。不要将凭据、内网链接或临时签名填入任何字段。
- 币种为人民币。每套用 `"cost": [5, 15]` 或 `bom`，二选一。物料行依次为名称、每套用量、单价下限、单价上限，缺价用 null。每套先计算上下限，向外保留两位小数。重要成本来源或假设写入单项 `basis` 与 `evidence`，清单与完整 BOM 留本机备查。
- `units` 为要计入的成品套数。缺省为 0，不参与合计。候选未定时保留此值，切勿按课次乘算。示例每套 5 到 7 元，两套 10 到 14 元。一次性设备费用另列，预算仅覆盖清单中明列的项目。
- `controller` 放简短主控、核心配件或“不用开发板”的结论。`source` 写设计开放范围，`test` 写可证伪的首样试验。`activity` 按场景选填。脚本仅检查字段、引用和金额，事实、授权与技术结论由使用者依据原件判断。

## 命令

用 Python 3.10 或更高版本。从技能目录运行，变量换成实际路径。这里只展示写本机新目录的操作。若用户指定已有目录，将新版本放到它下面未使用的子目录。

```powershell
$manifest = '示例项目\选品\清单.json'
$inventory = '示例项目\选品\核对基准.json'
$archives = '示例项目\选品\版本原包'
$scriptPath = '.\scripts\scout.py'
python -B -X utf8 $scriptPath $manifest --out '示例项目\选品\评审稿' --pdf
python -B -X utf8 $scriptPath $manifest --out '示例项目\选品\公开下载' --pack --fetch
python -B -X utf8 $scriptPath $manifest --out '示例项目\选品\本地交付' --pack --inventory $inventory --archives $archives --only 06 --pdf
```

1. 不加参数只写中文索引。`--pdf` 需要本机 ReportLab，默认使用 Windows 微软雅黑，其他平台传 `--font` 和可选 `--bold-font` 指定中文 TrueType 字体。没有适合的字体或用户指定版式时，用本机可用的 PDF 工作流生成并复验，其他步骤可独立完成。只有文档时不要声称已核验全仓库。
2. `--pack --fetch` 仅用于已选定的公开 GitHub 项目。请求只含公开仓库名和提交，程序不使用令牌，不执行下载内容。保存文件树和原包供复验。若公开接口限流，用已连接的 GitHub 工具读取该提交的递归树，按下节整理为基准，再用 `--pack --fetch --inventory $inventory` 只下载固定提交的 ZIP。
3. 离线时用 `--pack --inventory $inventory --archives $archives`。若用户要几款，指定原编号如 `--only 04,05,06,10`。仅选中项进入包。已有原包推荐按 `编号-仓库名-提交前8位.zip` 或 `仓库名-完整提交.zip` 存放，也支持 `编号.zip`，每项三种文件名只能出现一个。
4. 输出目录须为新路径。结果放 `交付`，源码 ZIP 自带中文索引，传 `--pdf` 时也含评审页。`核验` 放回读记录、原始文件数、SHA-256 和文件树，留本机。ZIP 内文件名带大写、小写分歧时检查目标系统；只把已审核的交付文件提供给用户。
5. 脚本报错不发布半包。核对报错项目，优先修正版本、来源或证据。确有无法核验的项目，可先用 `--only` 交付可核实子集，并列明缺项。默认总原件与单包上限为 512 MiB。较大仓库核实空间后用 `--limit-mib` 调整或分批。已经下载的原包与同版文件树可以复用。

## 完整文件树

优先读取原仓库和[指定提交的递归文件树](https://docs.github.com/en/rest/git/trees)，确认返回版本、目录完整性与 `truncated == false`。若截断，沿子树逐层收齐。树含子模块、符号链接或特殊类型时单独评估，不能靠跳过它们宣称完整。常规文件只收录 mode 为 100644、100755 的 blob。不要用下载包自身反推对照清单。

核对基准是数组，每行按下方结构填真实值。每个普通文件记录完整相对路径、字节数和 Git blob SHA-1。非 ASCII 文件名保留原文。

```json
[{"repo":"owner/repository","rev":"完整提交号","truncated":false,"items":[["LICENSE",1064,"原始文件的 Git blob SHA-1"]]}]
```

[固定版本源码快照](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives)与提交历史、发行版附件分开。源包本身的压缩字节可能变动。按 [Git 对象格式](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) 对照每个文件。Git LFS 指针、导出排除、原始文件缺失、重复路径与版本不匹配都需核实原因。SHA 校验能证明和所给基准一致，不能替代安全审查、可复刻测试或许可判断。

## 最终复验

重开 PDF，查看总览、最密页、末页与长网址。检查中文可读、金额和编号一致、链接目标正确，实际打开与本地目标检查分别报告。先看对外文件名和索引，再核 ZIP 原件数及说明文件数。压缩包可能含第三方脚本、切片指令或媒体，事先提示相关条件。若需排除材料，另做清楚标注范围的版本，保留原许可与署名。
