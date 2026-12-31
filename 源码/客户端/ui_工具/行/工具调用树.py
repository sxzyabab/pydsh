'工具调用树。每次调用交给工具视图槽，没有登记时退回通用工具行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span
lazy from ...ui_基础界面组件 import icons,原语控件
lazy from ...ui_基础界面组件 import 组件
lazy from ..模型.活动 import 活动工具,活动图标,活动标题
lazy from ..模型.工具行材料 import 行变体,工具行材料读取
lazy from ..异常 import 工具界面错误
lazy from .工具行 import 工具行,聊天变了
lazy from .样式_工具调用树 import 样式模块,所有样式 as 工具调用树样式表

__all__=['工具调用','调用树材料','工具调用树','调用枝','调用节解析','子调用上限','子调用初显']

#子调用超过上限时只列前若干条，每次点省略行翻一倍
子调用上限=24
子调用初显=20
省略行格式='另有 {} 次调用'
条数格式='×{}'
程序行键='nested'
根枝键='根枝'
卡键前缀='卡'
子键前缀='子'
调用阶段结果='result'
调用阶段准备='preparing'
调用阶段开始='start'


@数据类(frozen=True)
class 工具调用:
    '一次调用的只读形状。准备中的子调用列恒为空'
    调用标识:str
    工具名:str
    阶段:str
    调用块:dict
    子调用列:tuple


@数据类(frozen=True)
class 调用树材料:
    '整棵树要的外部件。除根块与渲染槽外都可能缺席'
    根块:dict
    渲染槽:object
    工作目录:str|None=None
    家目录:str|None=None
    打开文件:object=None
    检视:object=None
    载图:object=None

    def 计算枝份额(自身,块:dict)->dict:
        '给一根枝的份额。跨组件边界，键名是组件协议原文'
        return {
            'block':块,
            'renderSlot':自身.渲染槽,
            'cwd':自身.工作目录,
            'home':自身.家目录,
            'openFile':自身.打开文件,
            'inspectCall':自身.检视,
            'loadImage':自身.载图,
        }

    @classmethod
    def 从份额(类,属性:object)->调用树材料:
        '''整棵树的份额只在这里读一次。

        node.data.root 必有且必须是记录；渲染槽必有；
        宿主信息 缺席或不是记录时没有家目录。'''
        if type(属性) is not dict:
            raise 工具界面错误('工具调用树份额必须是记录')
        if 'renderSlot' not in 属性:
            raise 工具界面错误('工具调用树份额缺少渲染槽')
        节点=属性.get('node')
        if type(节点) is not dict:
            raise 工具界面错误('工具调用树份额的 node 必须是记录')
        数据=节点.get('data')
        if type(数据) is not dict:
            raise 工具界面错误('工具调用树的 node 缺少 data')
        if type(数据.get('root')) is not dict:
            raise 工具界面错误('工具调用树的 node.data 缺少 root')
        return 类(
            根块=数据['root'],
            渲染槽=属性['renderSlot'],
            工作目录=属性.get('cwd'),
            家目录=类.取家目录(属性.get('宿主信息')),
            打开文件=属性.get('openFile'),
            检视=属性.get('inspectCall'),
            载图=属性.get('loadImage'),
        )

    @staticmethod
    def 取家目录(信息:object)->str|None:
        '宿主事实是 dict。home 缺席或不是非空字符串时没有家目录'
        if type(信息) is not dict:
            return None
        家=信息.get('home')
        if type(家) is str and 家!='':
            return 家
        return None


class 调用节解析:
    '外部调用块归一成调用节'

    @staticmethod
    def 解析(块:object)->工具调用:
        '把外部调用块归一成调用节。不是记录或缺 callId 就抛'
        if type(块) is not dict:
            raise 工具界面错误('工具调用树的调用块必须是记录')
        if 'callId' not in 块:
            raise 工具界面错误('工具调用树的调用块缺少调用标识')
        #kind 在则是结果，preparing 单独一档，其余算已开始
        if 'kind' in 块:
            阶段=调用阶段结果
        elif 块.get('phase')==调用阶段准备:
            阶段=调用阶段准备
        else:
            阶段=调用阶段开始
        #结果阶段从 call.name 取工具名，其余从 name 取
        工具名=''
        if 阶段==调用阶段结果:
            头=块.get('call')
            if type(头) is dict and type(头.get('name')) is str:
                工具名=头['name']
        else:
            名=块.get('name')
            if type(名) is str:
                工具名=名
        #准备中没有子调用，其余递归归一
        子调用列=()
        if 阶段!=调用阶段准备:
            原始子=块.get('subCalls')
            if 原始子 is None:
                原始子=()
            if type(原始子) not in (list,tuple):
                raise 工具界面错误('工具调用树的子调用必须是列表或元组')
            子调用列=tuple(调用节解析.解析(子块) for 子块 in 原始子)
        return 工具调用(
            调用标识=str(块['callId']),
            工具名=工具名,
            阶段=阶段,
            调用块=块,
            子调用列=子调用列,
        )


class 工具调用树(组件):
    '一根工具调用及其递归子调用'
    __样式表__=(*工具调用树样式表,)
    必需份额=('node','renderSlot')
    __监听事件__=(聊天变了,)#节点数据来自对话快照，快照换了整棵树跟着换

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额。材料每轮由 子组件 现读'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.材料=None

    def 子组件(自身)->tuple:
        '整棵树只有一个根枝'
        自身.材料=调用树材料.从份额(自身.属性)
        return ((根枝键,调用枝,自身.材料.计算枝份额(自身.材料.根块)),)

    def 渲染(自身)->object:
        '根枝的坑就是树根'
        return 自身.取坑(根枝键)


class 调用枝(组件):
    '一次调用及其子调用。卡片优先用工具视图槽，没有登记时退回通用工具行'
    __样式表__=(*工具调用树样式表,)
    必需份额=('block','renderSlot')
    __监听事件__=(聊天变了,)#调用形状与子调用都从对话快照读

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '记份额与本轮子调用显示条数'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.调用=None
        自身.已显子调用=子调用初显
        自身.活动=None

    ################################ 份额 ################################

    @staticmethod
    def 计算属主份额(属性:dict,调用:工具调用)->dict:
        '工具视图槽拿到的拥有方。页面相关键由渲染器补'
        return {
            'callId':调用.调用标识,
            'toolName':调用.工具名,
            'phase':调用.阶段,
            'block':调用.调用块,
            'openFile':属性.get('openFile'),
            'cwd':属性.get('cwd'),
            'home':属性.get('home'),
            'loadImage':属性.get('loadImage'),
            'inspect':调用枝.计算查看回调(属性.get('inspectCall'),调用.调用标识),
        }

    @staticmethod
    def 计算查看回调(检视:可调用|None,调用标识:str)->可调用|None:
        '把检视回调包成无参动作。没有检视时为空'
        if 检视 is None:
            return None

        def 查看调用():
            '打开这一次调用的轨迹'
            检视(调用标识)
        return 查看调用

    ################################ 本轮 ################################

    def 算本轮(自身):
        '读这一轮的调用形状，并判断这一枝要不要走程序调用头行'
        自身.调用=调用节解析.解析(自身.属性['block'])
        材料=工具行材料读取.读取(
            自身.调用.工具名,自身.调用.调用块,
            自身.属性.get('cwd'),自身.属性.get('home'))
        自身.活动=None
        if 材料.变体 is 行变体.代码 and len(自身.调用.子调用列)>0:
            自身.活动=活动工具.共同活动(自身.调用.子调用列)

    def 子组件(自身)->tuple:
        '本枝的工具行、子调用各占一键'
        自身.算本轮()
        声明=[(自身.卡键(),工具行,自身.计算属主份额(自身.属性,自身.调用))]
        for 子调用 in 自身.可见子调用():
            声明.append((子键前缀+子调用.调用标识,调用枝,{
                'block':子调用.调用块,
                'renderSlot':自身.属性['renderSlot'],
                'cwd':自身.属性.get('cwd'),
                'home':自身.属性.get('home'),
                'openFile':自身.属性.get('openFile'),
                'inspectCall':自身.属性.get('inspectCall'),
                'loadImage':自身.属性.get('loadImage'),
            }))
        return tuple(声明)

    def 卡键(自身)->str:
        '工具行按调用标识认身份，换调用不继承旧状态'
        return 卡键前缀+自身.调用.调用标识

    def 可见子调用(自身)->tuple:
        '超过上限时只列前若干条，其余靠省略行翻倍'
        子列=自身.调用.子调用列
        if len(子列)<=子调用上限:
            return 子列
        return 子列[:自身.已显子调用]

    def 省略数(自身)->int:
        '还没列出的子调用条数'
        if len(自身.调用.子调用列)<=子调用上限:
            return 0
        return len(自身.调用.子调用列)-len(自身.可见子调用())

    ################################ 描述 ################################

    def 计算根标记(自身)->dict:
        '这一枝根的属性。调用标识留给检查器定位'
        return {
            'data-dsh-css':样式模块,
            'class':'callRow',
            'data-chat-anchor-key':'call:'+自身.调用.调用标识,
            'data-chat-call-id':自身.调用.调用标识,
        }

    def 渲染(自身)->object:
        '本枝工具行与缩进的子调用。程序调用把两者收进一个头行'
        视图=自身.取坑(自身.卡键())
        子行=自身.计算子调用行()
        if 自身.活动 is None:
            子=[] if 视图 == None else [视图]
            if 子行 is not None:
                子.append(子行)
            return div(自身.计算根标记(),*子)
        return div(自身.计算根标记(),自身.计算程序头行(视图,子行))

    def 计算子调用行(自身)->object:
        '子调用各占的坑与可选省略行。没有子调用时为空'
        坑列=[]
        for 子调用 in 自身.可见子调用():
            坑=自身.取坑(子键前缀+子调用.调用标识)
            if 坑 != None:
                坑列.append(坑)
        if len(坑列)==0:
            return None
        省略=自身.省略数()
        if 省略>0:
            坑列.append(div({
                'data-dsh-css':样式模块,
                'class':'omission',
                'data-subcalls-omitted':str(省略),
                'role':'button',
                'tabindex':'0',
                '被点击时':自身.点击_省略行,
                '键按下时':自身.键_省略行,
            },
                span({'data-dsh-css':样式模块,'class':'omissionIcon'},
                    icons.具名图标.省略16({'size':14})),
                省略行格式.format(省略),
            ))
        return div({
            'data-dsh-css':样式模块,
            'class':'subCalls',
            'data-subcalls':'',
        },*坑列)

    def 计算程序头行(自身,视图:object,子行:object)->object:
        '程序调用：活动图标与标题、子调用条数，下面是程序本身与子调用'
        行子=[
            span({'data-dsh-css':样式模块,'class':'leading'},
                活动图标[自身.活动]({'size':14})),
            span({'data-dsh-css':样式模块,'class':'programTitle'},
                活动标题[自身.活动]),
        ]
        条数=len(自身.调用.子调用列)
        if 条数>1:
            行子.append(原语控件.状态与动效.闪烁文字(条数格式.format(条数),False,'count'))
        体子=[]
        if 视图 != None:
            体子.append(div({'data-dsh-css':样式模块,'class':程序行键},视图))
        if 子行 is not None:
            体子.append(子行)
        return div({
            'data-dsh-css':样式模块,
            'class':'program',
            'data-program-call':自身.调用.工具名,
        },div({'data-dsh-css':样式模块,'class':'programHead'},*行子),*体子)

    ################################ 回调 ################################

    def 点击_省略行(自身,事件:object=None):
        '每点一次多列一倍'
        自身.已显子调用=自身.已显子调用*2
        自身.刷新()

    def 键_省略行(自身,事件:object):
        '回车与空格翻倍，并挡掉页面滚动'
        键=事件.key
        if 键!='Enter' and 键!=' ':
            return
        事件.preventDefault()
        自身.点击_省略行()
