'标准错误摘要是写入 hook/result 的 stderr 截断文本。线协议键仍是 stderrSummary、stderrSummaryMaxChars'
from __future__ import annotations
lazy from ...基础设施.通用工具.文本工具 import 截断utf8字节

默认标准错误摘要最大字节=500#按 UTF-8 字节计，不是字符数

class 钩子事件工具:
    '会话日志上的 hook/invoked 与 hook/result'
    @staticmethod
    def 追加钩子调用(会话:object,调用:object):
        '向会话追加一条 hook/invoked 事件，写明处理器和钩子点。缺省的 matcher 不写入载荷。会话是对象'
        载荷={
            'turn':调用.轮次,
            'point':调用.钩子点,
            'dialect':调用.方言,
            'handlerId':调用.处理器标识,
        }
        if 调用.匹配器 is not None:
            载荷['matcher']=调用.匹配器
        会话.追加('hook/invoked',载荷)

    @staticmethod
    def 追加钩子结果(会话:object,记录:object):
        '追加与 hook/invoked 成对的持久结果。记下的决策依次是已解析决策，再是 continue:false 时的 stop，否则 pass。会话是对象'
        输出=记录.输出
        修剪=(输出.标准错误 if 输出.标准错误 is not None else '').strip()
        if len(修剪)==0:
            摘要=None
        else:
            编码=修剪.encode('utf-8')
            if len(编码)>记录.标准错误摘要最大字节:
                摘要=截断utf8字节(修剪,记录.标准错误摘要最大字节)+'…'
            else:
                摘要=修剪
        if 输出.判定 is not None:
            判定=输出.判定
        elif 输出.继续 is False:
            判定='stop'
        else:
            判定='pass'
        载荷={
            'turn':记录.轮次,
            'point':记录.钩子点,
            'handlerId':记录.处理器标识,
            'decision':判定,
            'durationMs':记录.时长毫秒,
        }
        if 输出.退出码 is not None:#0 是合法退出码
            载荷['exitCode']=输出.退出码
        if 摘要 is not None:
            载荷['stderrSummary']=摘要
        会话.追加('hook/result',载荷)
