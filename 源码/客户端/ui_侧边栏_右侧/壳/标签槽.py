'一张签的正文或标题。没有登记的类型就用后备'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,p,span,text
lazy from ...ui_基础界面组件 import 组件
lazy from ..约定.槽位 import 席名右侧签正文,席名右侧签标题
lazy from ..标签.标签信息 import 页签信息
lazy from .样式_右侧侧栏 import 样式模块,所有样式
if 仅类型检查:
    from .侧栏面板 import 面板规格

__all__=['标签槽','标签槽规格','读标签槽规格','样式模块','所有样式']


@数据类(frozen=True)
class 标签槽规格:
    '一张签上一格（正文或标题）这一轮的输入。缺省语义见 读标签槽规格'
    页签:dict|None=None
    签号:object=None
    种类:str=''
    席名:str=''
    后备:object=None
    面板:object=None


def 读标签槽规格(属性:object)->标签槽规格:
    '外部协议只在这里读一次。签不是 dict 就抛 TypeError，调用方要先提交布局。'
    if type(属性) is not dict:
        raise TypeError('标签槽份额必须是 dict')
    签=属性.get('签')
    if type(签) is not dict:
        raise TypeError('标签槽的签必须是 dict')
    签号=签.get('id')
    种类=签.get('kind')
    种类='' if 种类 is None else str(种类)
    席名=属性.get('席名')
    席名='' if 席名 is None else str(席名)
    后备=属性.get('后备')
    面板=属性.get('面板')
    return 标签槽规格(
        页签=签,签号=签号,种类=种类,席名=席名,后备=后备,面板=面板,
    )


class 标签槽(组件):
    '份额里的面板是右栏席那份规格，槽位、保留和钩子都从这里取。'
    __样式表__=所有样式
    必需份额=('签','席名','面板')

    def __init__(自身,属性:dict):
        '只记份额、出现次与保留拆除器'
        super().__init__(属性)
        自身.规格=读标签槽规格(自身.属性)
        自身.页签=页签信息(自身.取签上下文)
        自身.出现=None
        自身.出现号=''
        自身.卸保留=None

    def 取签上下文(自身)->dict:
        '这一轮页签读面要的东西'
        return {
            '面板':自身.规格.面板,
            '签号':自身.规格.签号,
            '是标题':自身.规格.席名==席名右侧签标题,
            '出现':自身.出现,
        }

    def 同步出现(自身):
        '已提交的出现次。签号与出现号一起记'
        自身.出现=自身.规格.面板.出现次(自身.规格.页签)
        自身.出现号=str(自身.出现['id'])

    def 读定义(自身,面板:面板规格)->dict|None:
        '种类对上的那个类型定义'
        种类=自身.规格.种类
        for 项 in 面板.标签表.条目():
            if type(项) is dict and 项.get('kind')==种类:
                return 项
        return None

    def 同步保留(自身,面板:面板规格,定义:dict|None):
        '保留只对正文生效，且类型要声明 keepMounted'
        保留=自身.规格.席名==席名右侧签正文 and 定义 is not None
        if 保留 and 定义.get('keepMounted') is not True:
            保留=False
        if 保留 and not callable(面板.保留标签):
            保留=False
        if 保留 and 自身.卸保留 is None:
            自身.卸保留=面板.保留标签(自身.规格.签号)
        elif 保留 is False and 自身.卸保留 is not None:
            自身.卸保留()
            自身.卸保留=None

    def 计算内容(自身,面板:面板规格,定义:dict|None)->object:
        '槽位优先。标题没有内容就用后备文字，正文写明还不能看'
        是标题=自身.规格.席名==席名右侧签标题
        键=自身.规格.种类
        if 定义 is not None and 定义.get('id'):
            键=定义['id']
        画槽=面板.渲染槽
        内容=None
        if callable(画槽):
            内容=画槽(自身.规格.席名,
                {'页签':自身.页签},
                {'entryKey':键,'fallback':自身.规格.后备})
        if type(内容) is str:
            return text(内容)
        if 内容 is not None:
            return 内容
        if 是标题:
            后备=自身.规格.后备
            if 后备 is None:
                return text('')
            return text(str(后备))
        return 缺查看方式提示()

    def 渲染(自身)->object:
        '读这一轮的出现次、保留与槽内容，再按席名选根'
        自身.规格=读标签槽规格(自身.属性)
        面板=自身.规格.面板
        自身.同步出现()
        定义=自身.读定义(面板)
        自身.同步保留(面板,定义)
        内容=自身.计算内容(面板,定义)
        if 自身.规格.席名==席名右侧签标题:
            return 签标题格(自身.出现号,自身.规格.签号,内容)
        return 签正文格(自身.出现号,自身.规格.签号,内容)

    def 拆除(自身):
        '保留跟着这一格走。内容节点归槽位与停靠面'
        if 自身.卸保留 is not None:
            自身.卸保留()
            自身.卸保留=None
        super().拆除()


class 缺查看方式提示(p):
    '这一类内容还没有查看器时的说明'

    def __init__(自身):
        super().__init__({
            'class':'unavailable',
            'data-dsh-css':样式模块,
            'data-sidebar-right-unavailable':'',
        },'这类内容还没有可用的查看方式。')


class 签标题格(span):
    '签上的标题一格。出现次与签号写在根上'

    def __init__(自身,出现号:str,签号:object,内容:object):
        属性={
            'class':'tabTitle',
            'data-dsh-css':样式模块,
            'data-sidebar-right-tab':str(签号),
            'data-sidebar-right-occurrence':出现号,
        }
        if 内容 is None:
            super().__init__(属性)
            return
        super().__init__(属性,内容)


class 签正文格(div):
    '签的正文一格。出现次与签号写在根上'

    def __init__(自身,出现号:str,签号:object,内容:object):
        属性={
            'class':'tabBody',
            'data-dsh-css':样式模块,
            'data-sidebar-right-tab':str(签号),
            'data-sidebar-right-occurrence':出现号,
        }
        if 内容 is None:
            super().__init__(属性)
            return
        super().__init__(属性,内容)
