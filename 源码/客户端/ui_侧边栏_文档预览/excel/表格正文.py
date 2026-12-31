'表格正文：只读工作表，整棵描述每轮重算'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,span,table,td,tr
lazy from ...ui_基础界面组件 import 组件
lazy from ..异常 import 表格预览错误,表格打不开
lazy from ..服务.远程过程调用 import 宿主文件
lazy from .格式 import excel格式
lazy from .转换 import 转换excel

__all__=['表格正文']


def 特性名(项:object)->object:
    '表格里没画出来的部分'
    if 项=='charts':
        return '图表'
    if 项=='images':
        return '图片'
    if 项=='shapes':
        return '形状'
    if 项=='conditionalFormatting':
        return '条件格式'
    return 项


def _格文(格:object)->str:
    '单元格展示串；空单元格为空串'
    if not isinstance(格,dict):
        return ''
    值=格.get('v')
    if not isinstance(值,dict):
        return ''
    显示=值.get('m')
    if isinstance(显示,str):
        return 显示
    原=值.get('v')
    return '' if 原 is None else str(原)


def _有公式(表:list)->bool:
    '工作表是否含已存公式'
    for 表页 in 表:
        格表=表页.get('celldata') if isinstance(表页,dict) else None
        if not isinstance(格表,list):
            continue
        for 格 in 格表:
            值=格.get('v') if isinstance(格,dict) else None
            if isinstance(值,dict) and 值.get('f') is not None:
                return True
    return False


class 表格正文(组件):
    '只读工作表：表标签、单元格展示值、公式与不支持特性提示'

    def __init__(自身,属性:dict):
        '只记解析缓存与当前表号'
        super().__init__(属性)
        自身.缓存键=None
        自身.结果=None
        自身.错误=None
        自身.表号=0

    def _解析(自身,数据:bytes,格式:str):
        '同一份字节只解析一次。读不出来时记下错误码'
        键=(id(数据),格式)
        if 自身.缓存键==键:
            return
        自身.缓存键=键
        自身.结果=None
        自身.错误=None
        自身.表号=0
        上限=自身.属性.get('limits')
        if 上限 is None:
            自身.错误=表格打不开()
            return
        try:
            自身.结果=转换excel(数据,格式,上限)
        except 表格预览错误 as 错:
            自身.错误=错

    def 点击_重试按钮(自身,事件:object=None):
        '丢掉解析结果再读一次'
        自身.缓存键=None
        自身.刷新()

    def 绑定切换(自身,表号:int)->可调用:
        '给每一颗表标签配一个只认自己序号的回调'

        def 点击_工作表(事件:object=None):
            '切换当前工作表'
            自身.表号=表号
            自身.刷新()

        return 点击_工作表

    def 计算表标签(自身,表列:list)->object|None:
        '两张以上工作表才有表标签'
        if len(表列)<=1:
            return None
        钮列=[]
        for 序号,表页 in enumerate(表列):
            名=表页.get('name') if isinstance(表页,dict) else str(序号+1)
            钮列.append(button({
                'type':'button',
                'data-excel-sheet':str(序号),
                '被点击时':自身.绑定切换(序号),
            },名 if isinstance(名,str) and 名!='' else str(序号+1)))
        return div({},*钮列)

    def 计算网格(自身,表页:dict)->object|None:
        '一张表的单元格网格。没有格子时为空'
        格表=表页.get('celldata') if isinstance(表页.get('celldata'),list) else []
        网格={}
        for 格 in 格表:
            if not isinstance(格,dict):
                continue
            行=格.get('r')
            列=格.get('c')
            if not isinstance(行,int) or not isinstance(列,int) or 行<0 or 列<0:
                continue
            网格[(行,列)]=_格文(格)
        if len(网格)==0:
            return None
        行号=sorted({行 for 行,_列 in 网格})
        列号=sorted({列 for _行,列 in 网格})
        横列=[]
        for 行 in 行号:
            格列=[]
            for 列 in 列号:
                格列.append(td({},网格[(行,列)] if (行,列) in 网格 else ''))
            横列.append(tr({},*格列))
        return table({},*横列)

    def 渲染(自身)->object:
        '按字节算出这一轮的表'
        #内容不是完整字节，或路径认不出格式时，直接打不开
        内容=自身.属性.get('content')
        地址=自身.属性.get('resourceAddress') or ''
        if not isinstance(内容,dict) or 内容.get('kind')!='bytes':
            return div({},str(表格打不开()))
        数据=内容.get('data')
        if isinstance(数据,bytearray):
            数据=bytes(数据)
        if not isinstance(数据,bytes):
            return div({},str(表格打不开()))
        路径=宿主文件(地址)['path'] if isinstance(地址,str) else ''
        try:
            格式=excel格式(路径)
        except 表格预览错误:
            return div({},str(表格打不开()))
        自身._解析(数据,格式)

        #解析失败给出说明和重试；没有工作表同样打不开
        if 自身.错误 is not None:
            return div({},
                str(自身.错误),
                button({'type':'button','data-excel-retry':'',
                    '被点击时':自身.点击_重试按钮},'重试'),
            )
        簿=自身.结果 if isinstance(自身.结果,dict) else {}
        表列=簿['sheets'] if isinstance(簿.get('sheets'),list) else []
        if len(表列)==0:
            return div({},str(表格打不开()))

        #先提示不支持的特性和公式，再拼表标签与当前网格
        子=[]
        特性=簿['unsupportedFeatures'] if isinstance(簿.get('unsupportedFeatures'),list) else []
        if len(特性)>0:
            名表=[特性名(项) for 项 in 特性 if isinstance(项,str)]
            子.append(div({},f'当前预览不支持此工作簿中的{"、".join(名表)}。请使用系统应用打开，以获得完整体验。'))
        if _有公式(表列):
            子.append(span({
                'aria-label':'此工作簿包含公式，显示结果可能缺失或不准确。',
                'title':'此工作簿包含公式，显示结果可能缺失或不准确。',
            },'警告'))
        标签=自身.计算表标签(表列)
        if 标签 is not None:
            子.append(标签)
        号=自身.表号 if 0<=自身.表号<len(表列) else 0
        表页=表列[号] if isinstance(表列[号],dict) else {}
        网格=自身.计算网格(表页)
        if 网格 is not None:
            子.append(网格)
        return div({'class':'excel'},*子)
