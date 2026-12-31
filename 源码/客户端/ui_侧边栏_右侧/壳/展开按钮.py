'收起时，对话标题角上的打开按钮'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,span
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 悬停提示,锚名工具
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_通用设置 import 快捷键变了
lazy from ..状态.存储 import 页签变了
lazy from .样式_展开按钮 import 样式模块,所有样式

__all__=['展开按钮','展开规格','读展开规格','样式模块','所有样式']


@数据类(frozen=True)
class 展开规格:
    '收起时标题角这一席的输入。缺省语义见 读展开规格'
    会话标识:object=None
    展开:bool=False
    存储:object=None
    提示:str='打开侧边栏'
    无障碍:str|None=None


def 读展开规格(属性:object)->展开规格:
    '外部协议只在这里读一次。sidebar.right.toggle 的键会接到提示后面。'
    if type(属性) is not dict:
        raise TypeError('展开按钮份额必须是 dict')
    会话标识=属性['会话标识']
    展开=False
    存储=属性.get('存储')
    if 存储 is not None:
        表面=存储.读快照().按会话.get(会话标识)
        if 表面 is not None:
            展开=表面.布局.get('expanded') is True
    提示='打开侧边栏'
    无障碍=None
    for 行 in 属性['快捷键'].读目录():
        if type(行) is not dict or 行.get('id')!='sidebar.right.toggle':
            continue
        if type(行.get('keys')) in (list,tuple):
            for 键 in 行['keys']:
                提示=提示+' '+str(键)
        if 行.get('aria') is not None:
            无障碍=str(行['aria'])
        break
    return 展开规格(
        会话标识=会话标识,展开=展开,存储=存储,提示=提示,无障碍=无障碍,
    )


class 展开按钮(组件):
    '面板收起时显示。展开后这一席藏起自己'
    __样式表__=所有样式
    必需份额=('会话标识','存储','快捷键')
    __监听事件__=(页签变了,快捷键变了)#存储或快捷键变了就重算

    def __init__(自身,属性:dict):
        '只记份额、这一轮的规格与锚名'
        super().__init__(属性)
        自身.规格=读展开规格(自身.属性)
        自身.锚名=锚名工具.新锚名('右栏展开')#按钮和气泡共用
        自身.悬停中=False#停在按钮上才显示说明

    def 子组件(自身)->tuple:
        '收起时才挂说明气泡'
        规格=读展开规格(自身.属性)
        if 规格.展开:
            return ()
        return (('提示',悬停提示,{
            '锚名':自身.锚名,
            '标签':规格.提示,
            '方位':'bottom',
            '打开':自身.悬停中,
        }),)

    def 进入(自身,事件:object=None):
        '指针停到按钮上'
        if 自身.悬停中:
            return
        自身.悬停中=True
        自身.刷新()

    def 离开(自身,事件:object=None):
        '指针离开按钮'
        if 自身.悬停中 is not True:
            return
        自身.悬停中=False
        自身.刷新()

    def 渲染(自身)->object:
        '按钮与它的说明。外层只为把说明摆在按钮旁边，不占布局'
        规格=读展开规格(自身.属性)
        图=具名图标.左栏16({'class':'icon'})
        图.属性['data-dsh-css']=样式模块
        钮=button({
            'type':'button',
            'class':'button',
            'data-dsh-css':样式模块,
            'aria-label':'打开右侧边栏',
            'aria-keyshortcuts':规格.无障碍,
            'data-sidebar-right-expand':'',
            'hidden':规格.展开,
            'inert':规格.展开,
            '被点击时':自身.展开,
            '指针进入时':自身.进入,
            '指针离开时':自身.离开,
        },图,样式={'anchor-name':自身.锚名})
        return span({'style':'display:contents'},钮,自身.取坑('提示'))

    def 展开(自身,_事件:object=None):
        '展开这一会话'
        规格=读展开规格(自身.属性)
        存储=规格.存储
        if 存储 is not None:
            存储.设展开(规格.会话标识,True)
