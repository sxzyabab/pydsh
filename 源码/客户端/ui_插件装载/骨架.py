'本页共用的骨架：开关、卡片头、占位卡片与安装对话框的标题块'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,li,p,section,span,ul
lazy from ..ui_基础界面组件 import 开关标记
lazy from .常量 import 样式模块
lazy from .构件 import 画稿座
lazy from .呈现 import 管理错误
if 仅类型检查:
    from .呈现 import 包展示
    from .装载存储 import 组合包快照,行快照

__all__=[
    '开关规格','启用开关','状态标签','状态标签工具',
    '标题行','卡片头','列表骨架','主体行','主体块',
]


@数据类(frozen=True)
class 开关规格:
    '启用开关这一轮的选中、禁用、标签、题文和变更回调'
    选中:bool
    禁用:bool
    标签:str
    题文:object
    变更:object

    @classmethod
    def 从包(类,包:组合包快照,忙:object,标题:object,变更:object)->开关规格:
        '组合包开关。Host 拒绝或读不了时锁上，并说明原因'
        锁=包.锁住理由()
        读不了=包.读不出状态()
        return 类(
            选中=包.启用,
            禁用=忙 is True or 锁 is not None or (读不了 and not 包.缺文件可装()),
            标签=f"启用 {标题 or ''}",
            题文=锁,
            变更=变更,
        )

    @classmethod
    def 从行(类,行:行快照,忙:object,标题:object,变更:object)->开关规格:
        '一行开关。没有活入口或 Host 拒绝时锁上'
        锁=行.只读理由
        题文=None if 锁 is None else 管理错误(码=锁).说明()
        return 类(
            选中=行.启用,
            禁用=忙 is True or 锁 is not None or not 行.能启停(),
            标签=f"启用组件 {标题 or ''}",
            题文=题文,
            变更=变更,
        )


class 启用开关(开关标记):
    '组合包的启用开关。Host 拒绝或读不了时锁上，并说明原因'

    def __init__(自身,属性:dict):
        规格=开关规格.从包(属性['pkg'],属性.get('busy'),属性.get('title'),属性.get('onSetEnabled'))
        super().__init__(
            选中=规格.选中,
            禁用=规格.禁用,
            标签=规格.标签,
            题文=规格.题文,
            变更=规格.变更,
        )


class 状态标签(span):
    '卡片标题后的一枚状态标签'
    def __init__(自身,文案:str,语气:str):
        super().__init__({'data-dsh-css':样式模块,'class':'tag statusTag','data-tone':语气},文案)


class 状态标签工具:
    '卡片与详情共用的包状态标签'

    @staticmethod
    def 包列(包:组合包快照,展示:包展示)->list:
        '实验、异常、缺文件与可更新各一枚，按这个顺序'
        列=[]
        if 展示.实验 is True:
            列.append(状态标签('实验性','info'))
        if 包.状态()=='problem':
            列.append(状态标签('异常','danger'))
        if 包.可得性=='missing':
            列.append(状态标签('包不可用' if 包.已装 is True else '未安装','outline'))
        if 包.可更新():
            列.append(状态标签('可更新','info'))
        return 列


class 标题行(div):
    '一行标题。卡片头与详情页共用'
    def __init__(自身,*子节点:object):
        super().__init__({'data-dsh-css':样式模块,'class':'titleRow'},*子节点)


class 卡片头(div):
    '卡片共有的头：画稿、名称、标签、一行说明和末尾控件'

    def __init__(自身,属性:dict):
        '内容全由调用方给出。标题按钮的点击回调随建树一次挂好'
        标题=属性.get('title') or ''

        def 打开(事件:object=None):
            '打开这一张。回调每轮都可能换，点击时再读'
            回调=属性.get('onOpen')
            if 回调 is not None:
                回调()

        行子=[button({
            'type':'button',
            'class':'cardTitle cardOpen',
            'aria-label':f'查看 {标题}',
            '被点击时':打开,
        },标题)]
        标签列=属性.get('tags')
        if 标签列 is not None:
            行子.append(span({},*标签列))
        主子=[标题行(*行子)]
        说明文=属性.get('description')
        if 说明文 is not None:
            主子.append(span({'data-dsh-css':样式模块,'class':'cardDesc'},说明文))
        头子=[]
        图标=属性.get('icon')
        if 图标 is None:
            头子.append(画稿座())
        else:
            头子.append(画稿座(图标))
        头子.append(div({'data-dsh-css':样式模块,'class':'cardMain'},*主子))
        尾部=属性.get('end')
        if 尾部 is not None:
            头子.append(div({'data-dsh-css':样式模块,'class':'cardEnd'},尾部))
        super().__init__({'class':'cardHead','data-dsh-css':样式模块},*头子)


class _骨架卡(li):
    '首屏占位卡。灰条搭出的空卡片'
    def __init__(自身):
        super().__init__({'class':'card'},
            div({'data-dsh-css':样式模块,'class':'cardHead'},
                span({'data-dsh-css':样式模块,'class':'cardIcon skeletonFill skeletonIcon'}),
                div({'data-dsh-css':样式模块,'class':'cardMain'},
                    标题行(
                        span({'data-dsh-css':样式模块,'class':'cardTitle skeletonText skeletonTitle'},
                            span({'data-dsh-css':样式模块,'class':'skeletonFill skeletonBar'}),
                        ),
                    ),
                    span({'data-dsh-css':样式模块,'class':'cardDesc skeletonText skeletonDescription'},
                        span({'data-dsh-css':样式模块,'class':'skeletonFill skeletonBar'}),
                    ),
                ),
                div({'data-dsh-css':样式模块,'class':'cardEnd skeletonActions'}),
            ),
        )


class 列表骨架(section):
    '第一次读取时的占位卡片'

    def __init__(自身,属性:dict):
        '四张空卡片。读屏从 label 念这一块的用途'
        项列=[]
        for 序号 in range(4):
            项列.append(_骨架卡())
        super().__init__({
            'class':'group',
            'data-dsh-css':样式模块,
            'role':'status',
            'aria-label':属性.get('label') or '',
            'data-plugin-loading':'',
        },
            div({'data-dsh-css':样式模块,'class':'groupHead','aria-hidden':'true'},
                span({'data-dsh-css':样式模块,'class':'groupTitle skeletonText skeletonHeading'},
                    span({'data-dsh-css':样式模块,'class':'skeletonFill skeletonBar'}),
                ),
            ),
            ul({'data-dsh-css':样式模块,'class':'cards','aria-hidden':'true'},*项列),
        )


@数据类(frozen=True)
class 主体行:
    '安装对话框里名称、说明、版本与规格这几行'
    规格:str
    标题:str
    说明:str|None=None
    版本:str|None=None
    显示规格:bool=False


class 主体块(div):
    '安装对话框里的名称、说明、版本和规格'

    def __init__(自身,行数据:主体行):
        '按有没有说明和版本画'
        子=[p({'data-dsh-css':样式模块,'class':'subjectName'},行数据.标题)]
        if 行数据.说明 is not None:
            子.append(p({'data-dsh-css':样式模块,'class':'subjectDesc'},行数据.说明))
        if 行数据.版本 is not None:
            子.append(p({'data-dsh-css':样式模块,'class':'subjectMeta'},f"版本 {行数据.版本}"))
        if 行数据.显示规格 is True:
            子.append(p({'data-dsh-css':样式模块,'class':'subjectSpec'},行数据.规格))
        super().__init__({
            'class':'subject',
            'data-dsh-css':样式模块,
            'data-install-subject':行数据.规格,
        },*子)
