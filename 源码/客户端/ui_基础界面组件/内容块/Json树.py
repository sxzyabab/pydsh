'Json树：整棵描述重建。展开、复制与菜单是本地状态'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,div,span,元素
lazy from ..组件 import 组件
lazy from ...样式工具 import 剪贴板工具
lazy from ..样式_Json树 import 样式模块,所有样式 as Json树样式表
lazy from ..样式_菜单 import (
    样式模块 as 菜单模块,
    所有样式 as 菜单样式表,
)
lazy from .Json树格式 import (
    对象预览上限,
    数组预览上限,
    预览深度上限,
    值列表工具,
    路径工具,
    复制菜单工具,
    结构化树节点,
    结构化树规格,
)

__all__=[
    'Json树',
    '对象预览上限',
    '数组预览上限',
    '预览深度上限',
    '所有样式',
]#仅中文公开名

所有样式=(*Json树样式表,*菜单样式表)#复制菜单借用菜单样式，两份一起挂


class 复制区(div):
    '复制钮、复制选项钮与打开时的菜单列'
    def __init__(自身,标题:str,菜单开:bool,是容器:bool,点击默认:可调用,点击菜单:可调用,菜单项回调:可调用):
        按钮列=[
            button({
                'type':'button',
                'data-dsh-css':样式模块,
                '被点击时':点击默认,
            },标题),
            button({
                'type':'button',
                'data-dsh-css':样式模块,
                'aria-label':'复制选项',
                '被点击时':点击菜单,
            },'…'),
        ]
        if 菜单开:
            菜单项列=复制菜单工具.对象复制菜单项() if 是容器 else 复制菜单工具.值复制菜单项()
            菜单按钮列=[]
            for 菜单项 in 菜单项列:
                菜单按钮列.append(button({
                    'type':'button',
                    'class':'菜单项',
                    'data-dsh-css':菜单模块,
                    '被点击时':菜单项回调(菜单项['id']),
                },菜单项['label']))
            按钮列.append(div({
                'class':'菜单列',
                'data-dsh-css':菜单模块,
            },*菜单按钮列))
        super().__init__({'class':'Json复制 菜单','data-dsh-css':菜单模块},*按钮列)


class 树行(div):
    'JSON 树的一行：切换钮、字段、值、逗号。展开时先子行后闭括号'
    def __init__(自身,节点:结构化树节点,可复制:bool,是展开:可调用,指针回调:可调用,切换回调:可调用):
        取值=节点.节点值
        #先收这一行自己的节点
        行子=[]
        if 取值.可展开:
            行子.append(button({
                'type':'button',
                'class':'展开钮',
                'data-dsh-css':样式模块,
                'aria-expanded':'true' if 节点.已展开 else 'false',
                '被点击时':切换回调(节点.路径,节点.已展开),
            },'收起' if 节点.已展开 else '展开'))
        if 节点.字段 is not None:
            行子.append(span(
                {'class':'字段名','data-dsh-css':样式模块},
                值列表工具.字段文(节点.字段)+':',
            ))
        行子.append(span(
            {'class':'值 值-'+取值.种类,'data-dsh-css':样式模块},
            节点.值文字(),
        ))
        if 节点.末项 is False:
            行子.append(span({'class':'标点','data-dsh-css':样式模块},','))
        行容器=[div({'class':'本行','data-dsh-css':样式模块},*行子)]
        #子节点接在本行容器下面
        if 取值.可展开 and 节点.已展开:
            条目列=取值.条目
            下标=0
            while 下标<len(条目列):
                条目行=条目列[下标]
                路径段=下标 if 取值.是数组 else 条目行.路径键
                路径=节点.路径+(路径段,)
                子节点=结构化树节点(
                    节点值=条目行.条目值,
                    字段=条目行.字段,
                    路径=路径,
                    末项=下标==len(条目列)-1,
                    已展开=是展开(路径工具.路径标识(路径),False),
                )
                行容器.append(树行(子节点,可复制,是展开,指针回调,切换回调))
                下标=下标+1
            行容器.append(span({'class':'标点','data-dsh-css':样式模块},取值.闭括号))
        super().__init__({
            'class':'Json树行',
            'data-dsh-css':样式模块,
            '鼠标进入时':指针回调(节点.路径) if 可复制 else None,
        },*行容器)


class Json树(组件):
    '可展开的 JSON 树，带复制菜单与悬停高亮'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '只记份额；展开标记、复制路径与菜单留到这一轮'
        super().__init__(属性)
        自身.展开标记={}#路径标识到点击后的展开与否，没点过的用这一行的默认
        自身.复制路径=None#指针停在哪一行，复制区只由它决定
        自身.复制态='idle'
        自身.菜单开=False

    def 是展开(自身,标识:str,默认:bool)->bool:
        '这一支是否展开。点过的按点击结果，没点过的按这一行的默认'
        return 自身.展开标记.get(标识,默认)

    def 设置复制行(自身,路径:tuple):
        '记下指针停在哪一行。同一行反复进入不刷新，菜单开着时不抢目标'
        if 自身.菜单开 or 自身.复制路径==路径:
            return
        自身.复制路径=路径
        自身.复制态='idle'
        自身.刷新()

    def 构造行指针回调(自身,路径:tuple)->可调用:
        '这一行的指针进入回调'
        def 指针进入(_事件:JavaScript对象|None=None):
            自身.设置复制行(路径)
        return 指针进入

    def 指针离开(自身,_事件:JavaScript对象|None=None):
        '菜单没开时清掉复制目标与反馈'
        if 自身.菜单开 or 自身.复制路径 is None:
            return
        自身.复制路径=None
        自身.复制态='idle'
        自身.刷新()

    def 构造切换回调(自身,路径:tuple,当前展开:bool)->可调用:
        '这一行展开钮要的回调。点一次翻转这一支的展开标记'
        标识=路径工具.路径标识(路径)
        def 点击_切换(_事件:JavaScript对象|None=None):
            自身.展开标记[标识]=not 当前展开
            自身.刷新()
        return 点击_切换

    def 构造菜单项回调(自身,模式:str)->可调用:
        '菜单项要的回调。复制这一项并收起菜单'
        def 点击_菜单项(_事件:JavaScript对象|None=None):
            自身.菜单开=False
            自身.复制(模式)
        return 点击_菜单项

    def 读取复制节点(自身)->结构化树节点|None:
        '按复制路径在这一轮的数据里取那一行。数据换了或路径不在了就没有'
        路径=自身.复制路径
        if 路径 is None:
            return None
        当前值=结构化树规格.从份额(自身.属性).数据
        if 当前值 is None:
            return None
        字段名称=None
        for 路径段 in 路径:
            命中行=None
            for 条目行 in 当前值.条目:
                if 条目行.路径键==路径段:
                    命中行=条目行
                    break
            if 命中行 is None:
                return None
            当前值=命中行.条目值
            字段名称=命中行.字段
        return 结构化树节点(节点值=当前值,字段=字段名称,路径=路径)

    def 点击_默认按钮(自身,_事件:JavaScript对象|None=None):
        '按目标形态选默认复制模式'
        复制节点=自身.读取复制节点()
        if 复制节点 is None:
            return
        自身.复制('prettyJson' if 复制节点.节点值.是容器 else 'value')

    def 点击_菜单按钮(自身,_事件:JavaScript对象|None=None):
        '打开复制菜单'
        自身.菜单开=True
        自身.刷新()

    def 复制(自身,模式:str):
        '写剪贴板并记下结果'
        复制节点=自身.读取复制节点()
        if 复制节点 is None:
            return
        自身.复制态='copied' if 剪贴板工具.写剪贴板(复制节点.复制文本(模式)) else 'failed'
        自身.刷新()

    def 复制标题(自身,复制目标:结构化树节点)->str:
        '复制钮的四种标题'
        if 自身.复制态=='copied':
            return '复制成功'
        if 自身.复制态=='failed':
            return '复制失败'
        if 复制目标.节点值.是容器:
            return '复制格式化 JSON'
        return '复制值'

    def 渲染(自身)->元素:
        '复制区、根开括号、各行与根闭括号'
        规格=结构化树规格.从份额(自身.属性)
        类名='Json树'
        if 规格.附加类 is not None:
            类名=类名+' '+规格.附加类
        数据=规格.数据
        #数据缺席时根上只留标签
        if 数据 is None:
            return div({
                'class':类名,
                'data-dsh-css':样式模块,
                'aria-label':规格.标签,
            })
        子节点列=[]
        复制目标=自身.读取复制节点() if 规格.可复制 else None
        if 复制目标 is not None:
            子节点列.append(复制区(自身.复制标题(复制目标),自身.菜单开,复制目标.节点值.是容器,
                自身.点击_默认按钮,自身.点击_菜单按钮,自身.构造菜单项回调))
        #顶层收起时整棵是一行，展开时用括号包住各行
        根展开=自身.是展开(路径工具.路径标识(()),规格.顶层展开 is False)
        if 规格.顶层展开 is False or 数据.可展开 is False:
            节点=结构化树节点(节点值=数据,字段=None,路径=(),末项=True,已展开=根展开)
            子节点列.append(树行(节点,规格.可复制,自身.是展开,自身.构造行指针回调,自身.构造切换回调))
        else:
            子节点列.append(span({
                'data-dsh-css':样式模块,
                '鼠标进入时':自身.构造行指针回调(()) if 规格.可复制 else None,
            },数据.开括号))
            条目列=数据.条目
            下标=0
            while 下标<len(条目列):
                条目行=条目列[下标]
                路径段=下标 if 数据.是数组 else 条目行.路径键
                路径=(路径段,)
                节点=结构化树节点(
                    节点值=条目行.条目值,
                    字段=条目行.字段,
                    路径=路径,
                    末项=下标==len(条目列)-1,
                    已展开=自身.是展开(路径工具.路径标识(路径),False),
                )
                子节点列.append(树行(节点,规格.可复制,自身.是展开,自身.构造行指针回调,自身.构造切换回调))
                下标=下标+1
            子节点列.append(span({'data-dsh-css':样式模块},数据.闭括号))
        return div({
            'class':类名,
            'data-dsh-css':样式模块,
            'aria-label':规格.标签,
            '鼠标离开时':自身.指针离开,
        },*子节点列)
