'设备中心的属性登记与订阅面：目录属性、生命周期快照与逐行观察'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...工具.值 import json值工具
lazy from .异常 import 设备中心错误,设备身份非法错误,设备重复登记错误
lazy from .登出 import 不可传,详情工具
lazy from .行 import 行工具
lazy from .类型 import (
    属性登记柄,目录快照事件,对等绑定记录,设备观察快照,目录观察快照,
)

__all__=['设备属性面','属性工具']

class 属性工具:
    '目录属性值的快照与复制'
    @staticmethod
    def 复制值(取值:object)->object:
        '按 JSON 结构复制一份。属性值不共享给调用方'
        if isinstance(取值,dict):
            结果={}
            for 键名,一项 in 取值.items():
                结果[键名]=属性工具.复制值(一项)
            return 结果
        if isinstance(取值,list):
            结果=[]
            for 一项 in 取值:
                结果.append(属性工具.复制值(一项))
            return 结果
        return 取值

class 属性主人:
    '一条目录属性当前的写入方与合并规则'
    def __init__(自身,合并:可调用|None):
        '合并缺席时冲突保留识别设备上的原值'
        自身.合并=合并


class 设备属性面:
    '目录属性与订阅'

    def 登记属性(自身,键:str,合并:可调用|None=None)->属性登记柄:
        '占用一个目录属性。拆除登记时从全部设备上摘掉这个属性'
        自身._断言可用()
        if 键=='__proto__':
            raise 设备身份非法错误('目录传不出名为 __proto__ 的属性','DEVICE_HUB_INVALID_ATTRIBUTE')
        if 键 in 自身.属性主表:
            raise 设备重复登记错误(f'设备属性「{键}」已经有写入方','DEVICE_HUB_DUPLICATE')
        主=属性主人(合并)

        def 清键():
            '清掉这个键在所有设备上的取值'
            自身._清属性键(键)

        def 安装()->可调用:
            '进入作用域时占住这个键，离开时摘掉键与全部取值'
            自身.属性主表[键]=主

            def 拆除():
                '摘掉键，并从每台设备上删掉它的取值'
                自身.属性主表.pop(键,None)
                自身.观察台.批量(清键)
            return 拆除
        拆除键=自身.上下文.副作用(安装,'device-hub: attribute')

        def 断言主():
            '这次登记还是当前的主'
            自身._断言可用()
            if 键 not in 自身.属性主表 or 自身.属性主表[键] is not 主:
                raise 设备中心错误('设备属性登记已经结束','DEVICE_HUB_ATTRIBUTE_DISPOSED')

        def 设值(标识:str,取值:object):
            '给已有设备写一个属性值'
            if json值工具.是否json值(取值) is not True:
                快照=不可传
            else:
                检查=详情工具.公开详情检查(取值)
                if 检查 is 不可传:
                    快照=不可传
                else:
                    快照=检查
            if 快照 is 不可传:
                raise 设备身份非法错误(
                    '设备属性需要无损 JSON，且不能含 __proto__ 键','DEVICE_HUB_INVALID_ATTRIBUTE')
            断言主()
            目录行=自身.行表[标识] if 标识 in 自身.行表 else None
            if 目录行 is None:
                raise 设备身份非法错误(f'设备「{标识}」不在目录里','DEVICE_HUB_UNKNOWN_DEVICE')
            目录行.属性表[键]=快照
            自身._发布设备(标识)

        def 删值(标识:str)->bool:
            '删掉一台设备上的这个属性值，返回原先有没有'
            断言主()
            目录行=自身.行表[标识] if 标识 in 自身.行表 else None
            删掉=False
            if 目录行 is not None and 键 in 目录行.属性表:
                del 目录行.属性表[键]
                删掉=True
            if 删掉 is True:
                自身._发布设备(标识)
            return 删掉

        return 属性登记柄(设值,删值,拆除键)

    def 观察生命周期(自身,监听:可调用)->可调用:
        '先收一份当前目录快照，之后按提交顺序收成员与绑定变更'
        自身._断言可用()
        绑定表=[]
        for 对等,绑定项 in 自身.对等表.items():
            绑定表.append(对等绑定记录(对等.标识,绑定项.行.身份.标识))
        设备=[]
        for 目录行 in 自身.行表.values():
            设备.append(行工具.行投影(目录行))
        return 自身.观察台.观察(自身.上下文,监听,目录快照事件('snapshot',tuple(设备),tuple(绑定表)))

    def 观察设备(自身,标识:str,监听:可调用)->可调用:
        '跟踪一台设备的记录。行不在时快照里的设备为 None'
        return 自身.观察台.观察设备(
            自身.上下文,标识,监听,设备观察快照('snapshot',自身.取设备(标识)))

    def 观察目录(自身,监听:可调用)->可调用:
        '跟踪整份目录：先给全部行，再给逐行变更'
        自身._断言可用()
        设备=[]
        for 目录行 in 自身.行表.values():
            设备.append(行工具.行投影(目录行))
        return 自身.观察台.观察目录(自身.上下文,监听,目录观察快照('snapshot',tuple(设备)))
