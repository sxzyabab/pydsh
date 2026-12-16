'本页共用的骨架：开关、卡片头、占位卡片与安装对话框的标题块'
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import button,div,li,p,section,span,ul
from ..ui_基础界面组件 import 开关标记
from .常量 import 样式模块
from .呈现 import 错误说明,可更新
from .构件 import 画稿座

__all__=['启用开关','行开关','计算开关规格','题行','状态标签','包状态标签列','卡片头','列表骨架','主体块']


@数据类(frozen=True)
class 开关规格:
    '启用开关这一轮的选中、禁用、标签、题文和变更回调'
    选中:bool
    禁用:bool
    标签:str
    题文:object
    变更:object


def 计算开关规格(包,忙,标题,变更):
    '开关的选中、禁用、标签与题文。Host 拒绝或读不了时锁上，并说明原因'
    锁=包.get('readOnlyReason') is not None
    读不了=包.get('enabled') is not True and 包.get('error') is not None
    可装缺文件=包.get('availability')=='missing' and 包.get('installTarget') is not None
    题=None
    if 锁:
        题=错误说明({'code':包['readOnlyReason']})
    return 开关规格(
        选中=包.get('enabled') is True,
        禁用=忙 is True or 锁 or (读不了 and not 可装缺文件),
        标签=f"启用 {标题 or ''}",
        题文=题,
        变更=变更,
    )


class 启用开关(开关标记):
    '组合包的启用开关。Host 拒绝或读不了时锁上，并说明原因'

    def __init__(自身,属性):
        规格=计算开关规格(
            属性['pkg'],
            属性.get('busy'),
            属性.get('title'),
            属性.get('onSetEnabled'),
        )
        super().__init__(
            选中=规格.选中,
            禁用=规格.禁用,
            标签=规格.标签,
            题文=规格.题文,
            变更=规格.变更,
        )


class 行开关(开关标记):
    '一行的开关。没有活入口或 Host 拒绝时锁上'

    def __init__(自身,属性):
        行=属性['row']
        锁=行.get('readOnlyReason') is not None or 行.get('entryId') is None
        题=None
        if 行.get('readOnlyReason') is not None:
            题=错误说明({'code':行['readOnlyReason']})
        super().__init__(
            选中=行.get('enabled') is True,
            禁用=属性.get('busy') is True or 锁,
            标签=f"启用组件 {属性.get('title') or ''}",
            题文=题,
            变更=属性.get('onChange'),
        )

class 卡片头(div):
    '卡片共有的头：画稿、名称、标签、一行说明和末尾控件'

    def __init__(自身,属性):
        '内容全由调用方给出。标题按钮的点击回调随建树一次挂好'
        标题=属性.get('title') or ''

        def 打开(事件=None):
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
        主子=[题行(*行子)]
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

class 题行(div):
    '一行标题。卡片头与详情页共用'
    def __init__(自身,*子节点):
        super().__init__({'data-dsh-css':样式模块,'class':'titleRow'},*子节点)

class 状态标签(span):
    '卡片标题后的一枚状态标签'
    def __init__(自身,文案,语气):
        super().__init__({'data-dsh-css':样式模块,'class':'tag statusTag','data-tone':语气},文案)

def 包状态标签列(包,文,状态):
    '卡片与详情共用的包状态标签'
    列=[]
    if 文['beta'] is True:
        列.append(状态标签('实验性','info'))
    if 状态=='problem':
        列.append(状态标签('异常','danger'))
    if 包.get('availability')=='missing':
        缺文件文='包不可用' if 包.get('installed') is True else '未安装'
        列.append(状态标签(缺文件文,'outline'))
    if 可更新(包):
        列.append(状态标签('可更新','info'))
    return 列

class _骨架卡(li):
    '首屏占位卡。灰条搭出的空卡片'
    def __init__(自身):
        super().__init__({'class':'card'},
            div({'data-dsh-css':样式模块,'class':'cardHead'},
                span({'data-dsh-css':样式模块,'class':'cardIcon skeletonFill skeletonIcon'}),
                div({'data-dsh-css':样式模块,'class':'cardMain'},
                    题行(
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

    def __init__(自身,属性):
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

class 主体块(div):
    '安装对话框里的名称、说明、版本和规格'

    def __init__(自身,行数据):
        '按有没有说明和版本画'
        子=[p({'data-dsh-css':样式模块,'class':'subjectName'},行数据['title'])]
        if 行数据.get('description') is not None:
            子.append(p({'data-dsh-css':样式模块,'class':'subjectDesc'},行数据['description']))
        if 行数据.get('version') is not None:
            子.append(p({'data-dsh-css':样式模块,'class':'subjectMeta'},f"版本 {行数据['version']}"))
        if 行数据.get('showSpec') is True:
            子.append(p({'data-dsh-css':样式模块,'class':'subjectSpec'},行数据['spec']))
        super().__init__({
            'class':'subject',
            'data-dsh-css':样式模块,
            'data-install-subject':行数据['spec'],
        },*子)
