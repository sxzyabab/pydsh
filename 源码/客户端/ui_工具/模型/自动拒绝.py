'自动拒绝的文案归一。审查拒绝是一次结果，不是异常路径'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类

__all__=['拒绝文案','自动拒绝工具']

空白行=re.compile(r'[\r\n\u2028\u2029]+')
未给原因='自动审查未授权此次操作'
拒绝摘要='自动审查已拒绝'
拒绝前缀='工具未执行。原因：'


@数据类(frozen=True)
class 拒绝文案:
    '拒绝行要显示的两段文字'
    摘要:str
    输出:str


class 自动拒绝工具:
    '自动审查拒绝原因的整理'

    @staticmethod
    def 归一拒绝原因(原因:object)->str|None:
        '只整理给人看的文字。没有可见文本时给 None'
        if 原因 is None:
            return None
        整理=空白行.sub(' ',原因.strip())
        if 整理=='':
            return None
        return 整理

    @classmethod
    def 本地化(类,原因:object)->拒绝文案:
        '把原因摊成摘要与输出。没有原因时用固定的那一句'
        归一=类.归一拒绝原因(原因)
        if 归一 is None:
            归一=未给原因
        return 拒绝文案(摘要=拒绝摘要,输出=拒绝前缀+归一)
