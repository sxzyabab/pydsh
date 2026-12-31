'分叉孩子每次工具调用单独判定。上限没装上、串了会话、或不在允许名单里都拒绝'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .分叉策略 import 分叉决定
__all__=['上限请求','分叉工具决定']

@数据类(frozen=True)
class 上限请求:
    '一次工具判定要看的孩子、会话和工具名'
    孩子会话号:str
    会话号:str
    工具名:str

def 分叉工具决定(上限:object,请求:上限请求)->object:
    '允许，或带稳定码的拒绝'
    if 上限 is None:
        return 分叉决定(False,'fork-ceiling-uninstalled','此宿主没有安装只读执行限制')
    if 请求.会话号!=请求.孩子会话号:
        return 分叉决定(False,'fork-child-mismatch','这个会话不是这次工具使用所来自的分叉')
    if 请求.工具名 not in 上限.允许工具 or 请求.工具名 in 上限.拒绝能力:
        return 分叉决定(False,'fork-tool-not-permitted','分叉不能使用 '+请求.工具名)
    return 分叉决定(True)
