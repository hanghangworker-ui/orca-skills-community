"""Sequential, verified reads. Callers supply authorized read-only functions."""
from dataclasses import dataclass
from math import isfinite
import sys
import time


@dataclass(frozen=True)
class Read:
    output: object
    code: int = 0
    optional_warning: str = ""   # A stable category, never raw stderr.
    protection_missing: bool = False


class TemporaryReadError(Exception):
    """Raise only for documented transient errors on a safe read."""

    def __init__(self, retry_after):
        super().__init__("temporary")
        self.retry_after = retry_after


class BatchStopped(RuntimeError):
    """Keep verified values. Check the failed item before resuming at index."""

    def __init__(self, reason, index, verified, attempts):
        super().__init__(reason)
        self.index = index
        self.verified = tuple(verified)
        self.attempts = attempts


def _notice(message):
    print(message, file=sys.stderr)


def guarded_reads(items, read, check, *, notice=_notice, wait=time.sleep,
                  warned=None, max_wait=60):
    """Run in order, never prefetch. A strict True from check(item, output) is required.

    Reuse a set for warned only within this task. max_wait is a local budget in
    seconds. A longer server delay stops the batch instead of shortening it.
    """
    verified = []
    seen = warned if warned is not None else set()
    attempts = 0

    def stop(reason):
        failure = BatchStopped(reason, len(verified), verified, attempts)
        notice(f"第 {failure.index + 1} 条暂停，{reason}。已核验 {failure.index} 条，后续未启动。")
        raise failure from None

    for item in items:
        for attempt in range(2):
            attempts += 1
            try:
                result = read(item)
            except TemporaryReadError as exc:
                delay = exc.retry_after
                if attempt:
                    stop("临时读取失败再次出现")
                if (type(delay) not in (int, float) or not 0 < delay <= max_wait
                        or not isfinite(delay)):
                    stop("等待时间未知或超出预算")
                wait(delay)
                continue
            except FileNotFoundError:
                stop("路径不存在")
            except PermissionError:
                stop("权限不足")
            except Exception as exc:
                stop("读取失败 " + type(exc).__name__)
            break
        if not isinstance(result, Read):
            stop("返回结构不符合约定")
        if result.protection_missing:
            stop("必要保护未生效，先核对当前结果和保护状态")
        if type(result.code) is not int or result.code != 0:
            stop("退出状态异常")
        try:
            valid = check(item, result.output)
        except Exception as exc:
            stop("验证失败 " + type(exc).__name__)
        if valid is not True:
            stop("输出未通过校验")
        verified.append(result.output)
        warning = result.optional_warning
        if warning and warning not in seen:
            seen.add(warning)
            notice(f"已保留核验结果。附加告警 {warning}，本任务同类告警只提示一次。")
    return verified
