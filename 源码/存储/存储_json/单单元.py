'single 布局：一个单元是 `<根>/<名>.json`。内存是权威，每次写入整文件原子发布一次'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from ..存储 import 介质格式错误
lazy from ..存储 import 键值单元
lazy from .格式 import 单元状态,序列化,解析
lazy from ...工具.原子写入 import 原子发布工具,耐久档_同步目录
if 仅类型检查:
    from ..存储 import 键值单元描述符,单元快照
__all__=['打开单单元','单单元']

class 单单元(键值单元):
    '整文件单元。每次调用要么整份落盘，要么内存回到调用前'
    def __init__(自身,描述符:键值单元描述符,路径:str,状态:单元状态,关闭回调:可调用):
        super().__init__(描述符,关闭回调)
        自身._路径=路径
        自身._状态=状态

    def 全部读出(自身)->单元快照:
        '当前内存快照'
        自身._断言打开()
        return 自身._状态.快照()

    def 写记录(自身,表:str,键:str,值:object):
        '覆盖一条记录并发布整文件。发布失败时这条改动不留在内存里'
        自身._断言打开()
        记录=自身._取表(表)
        曾有键=键 in 记录
        先前=记录[键] if 曾有键 else None
        记录[键]=值
        try:
            自身._发布()
        except Exception:
            if 曾有键:
                记录[键]=先前
            else:
                del 记录[键]
            raise

    def 删记录(自身,表:str,键列表:list):
        '一次发布删掉一批。一个键都没删到时不写盘，也不改版本戳'
        自身._断言打开()
        记录=自身._取表(表)
        删掉={}
        for 键 in dict.fromkeys(键列表):
            if 键 not in 记录:
                continue
            删掉[键]=记录.pop(键)
        if len(删掉)==0:
            return
        try:
            自身._发布()
        except Exception:
            记录.update(删掉)
            raise

    def 写全局(自身,值:object):
        '写入全局槽并发布整文件。未声明全局槽时拒绝'
        自身._断言打开()
        if not 自身.描述符.有全局:
            raise 介质格式错误(f"单元 '{自身.描述符.名称}' 未声明全局槽")
        先前=自身._状态.全局值
        自身._状态.全局值=值
        try:
            自身._发布()
        except Exception:
            自身._状态.全局值=先前
            raise

    def _取表(自身,表:str)->dict:
        if 表 not in 自身._状态.记录映射:
            raise 介质格式错误(f"单元 '{自身.描述符.名称}' 未声明表 '{表}'")
        return 自身._状态.记录映射[表]

    def _发布(自身):
        '把当前内存整份写盘。打开时已把内存版本改成描述符的当前版本，所以这次发布会盖上新戳'
        原子发布工具.发布(自身._路径,序列化(自身.描述符.名称,自身._状态),耐久档_同步目录)

def 打开单单元(描述符:键值单元描述符,根目录:str,关闭回调:可调用)->单单元:
    '读取已有文件，或在第一次写入前保持空单元。打开本身不改文件'
    路径=os.path.join(根目录,描述符.名称+'.json')
    try:
        with open(路径,'r',encoding='utf-8') as 文件:
            文本=文件.read()
    except FileNotFoundError:
        状态=单元状态(描述符.版本,None,{表:{} for 表 in 描述符.表名})
    else:
        状态=解析(文本,描述符)
    #内存版本无条件改成描述符当前版本，下次发布跟着盖新戳
    状态.版本=描述符.版本
    return 单单元(描述符,路径,状态,关闭回调)
