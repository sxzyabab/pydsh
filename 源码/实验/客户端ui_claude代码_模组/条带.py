'提示上方的模组条带：当前绘制，按钮点击发回宿主'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,span,text
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .样式_条带 import 样式模块,所有样式
if 仅类型检查:
    from ..claude代码_模组 import 序列化元素

__all__=['条带','条带节点工具','条带变了']

条带变了='claude-code-mods/band-changed'#任一会话的画面换了就广播，载荷带会话号
颜色表={'yellow','red','green','cyan','blue','magenta','gray','grey','white','black'}#终端色名


class 条带节点工具:
    '把序列化树译成条带描述时用到的色名、旗标、间距与节点'

    @staticmethod
    def 读取色名(色名:object)->str|None:
        '终端色名。grey 收成 gray。不是色名则不写'
        if not isinstance(色名,str) or 色名 not in 颜色表:
            return None
        if 色名=='grey':
            return 'gray'
        return 色名

    @staticmethod
    def 读取旗标(标记:object)->bool|None:
        '只有真才留下，假和缺席都不写属性'
        if 标记 is True:
            return True
        return None

    @staticmethod
    def 换算间距(间距值:object)->str|None:
        '数字按 4 像素一档。布尔不算数字'
        if isinstance(间距值,bool) or not isinstance(间距值,(int,float)):
            return None
        return f'{间距值*4}px'

    @staticmethod
    def 写数据(表:dict)->dict:
        '有值才留下。真写成 true'
        属性={}
        for 属性名,属性值 in 表.items():
            if 属性值 is None:
                continue
            if 属性值 is True:
                属性[属性名]='true'
            else:
                属性[属性名]=str(属性值)
        return 属性

    @staticmethod
    def 节点描述(节点值:str|序列化元素,进行中:str|None,按下:可调用)->object:
        '把序列化树的一层译成描述'
        #这一层是字符串时，直接交文本节点
        if isinstance(节点值,str):
            return text(节点值)
        种类=节点值['type']
        道具=节点值['props']
        #种类是 Text 时，把色和字样写进 span
        if 种类=='Text':
            子级=tuple(条带节点工具.节点描述(子,进行中,按下) for 子 in 节点值['children'])
            return span({
                'class':'text',
                **条带节点工具.写数据({
                    'data-color':条带节点工具.读取色名(道具.get('color')),
                    'data-bold':条带节点工具.读取旗标(道具.get('bold')),
                    'data-dim':条带节点工具.读取旗标(道具.get('dimColor')),
                    'data-italic':条带节点工具.读取旗标(道具.get('italic')),
                    'data-underline':条带节点工具.读取旗标(道具.get('underline')),
                }),
            },*子级)
        #种类是 Button 时，按禁用和热键组按钮
        if 种类=='Button':
            标签=str(道具['label'])
            热键=道具.get('hotkey')
            if not isinstance(热键,str):
                热键=None
            动作号=节点值['actionId'] if 节点值.get('actionId') is not None else ''
            禁用=道具.get('disabled') is True or 动作号=='' or 进行中 is not None
            钮属性={
                'class':'button',
                'type':'button',
                'aria-busy':'true' if 进行中==动作号 else 'false',
            }
            if 禁用:
                钮属性['disabled']=True
            钮子=[标签]
            if 热键 is not None:
                钮子.append(span({'class':'hotkey'},f'[{热键}]'))
            if not 禁用:
                钮属性['被点击时']=按下(动作号)
            return button(钮属性,*钮子)
        #其余按 Box，把间距和边框写成 div
        子级=tuple(条带节点工具.节点描述(子,进行中,按下) for 子 in 节点值['children'])
        水平值=道具.get('paddingX')
        if 水平值 is None:
            水平值=道具.get('padding')
        垂直值=道具.get('paddingY')
        if 垂直值 is None:
            垂直值=道具.get('padding')
        间距样式={}
        水平=条带节点工具.换算间距(水平值)
        垂直=条带节点工具.换算间距(垂直值)
        if 水平 is not None:
            间距样式['padding-left']=水平
            间距样式['padding-right']=水平
        if 垂直 is not None:
            间距样式['padding-top']=垂直
            间距样式['padding-bottom']=垂直
        间距=条带节点工具.换算间距(道具.get('gap'))
        if 间距 is not None:
            间距样式['gap']=间距
        有边框='border' in 道具 and 道具['border'] is not False
        return div({
            'class':'box',
            **条带节点工具.写数据({
                'data-direction':'row' if 道具.get('flexDirection')=='row' else 'column',
                'data-border':True if 有边框 else None,
                'data-color':条带节点工具.读取色名(道具.get('borderColor')) if 有边框 else None,
            }),
        },*子级,样式=间距样式)


class 条带(组件):
    '提示上方的当前模组绘制。没有树时不留 group'
    __样式表__=所有样式
    必需份额=('条带','press')
    __监听事件__=(条带变了,)#任一会话的画面换了就刷新，读自己这一份快照

    def __init__(自身,属性:dict):
        '只记这一下进行中的动作与失败句'
        super().__init__(属性)
        自身.进行中:str|None=None
        自身.提示:str|None=None

    def 渲染(自身)->object:
        '读这一帧的画面。没有树就交一个空壳'
        画面=自身.属性['条带'].读快照()
        树=None
        代数=None
        if 画面 is not None and 画面['tree'] is not None:
            代数=画面['generation']
            树=画面['tree']
        if 树 is None:
            return span({'style':'display:contents'})
        顶层=[]
        for 顶层节点 in 树:
            顶层.append(span({'class':'text'},
                条带节点工具.节点描述(顶层节点,自身.进行中,自身.按下)))
        if 自身.提示 is not None:
            顶层.append(div({'class':'notice','role':'status'},自身.提示))
        return div({
            'data-dsh-css':样式模块,
            'class':'band',
            'role':'group',
            'aria-label':'Claude Code 模组',
            'data-generation':str(代数),
        },*顶层)

    def 按下(自身,动作号:str)->可调用:
        '点一个动作号的回调。失败写在条带下方'
        def 点击_动作项(事件:object|None=None):
            画面=自身.属性['条带'].读快照()
            代数=None if 画面 is None else 画面['generation']
            自身.进行中=动作号
            自身.提示=None
            自身.刷新()
            try:
                自身.属性['press'](代数,动作号)
            except Exception as 错误:
                自身.进行中=None
                原文=getattr(错误,'message',None)
                if not isinstance(原文,str):
                    原文=str(错误)
                自身.提示='按钮操作失败：'+原文
            else:
                自身.进行中=None
            自身.刷新()
        return 点击_动作项
