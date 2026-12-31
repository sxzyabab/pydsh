'设置里的预设分区：内置与自定义两个分组的卡片、默认标记、帮助与组装入口'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,code,div,h2,h3,li,p,section,span,ul
lazy from ...预设.智能体预设注册表 import 内置预设判定工具#内置与自定义分组
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from . import 预设名册
lazy from .样式_预设分区 import 样式模块,所有样式 as 分区样式表
if 仅类型检查:
    from .名册状态 import 名册快照

__all__=[
    '样式模块标识','样式模块','分区样式表','所有样式','分区说明','分区说明实例',
    '预设分区','名册快照变了','分区快照变了',
]

样式模块标识='预设分区样式'
所有样式=分区样式表

名册快照变了='agent-preset/roster-changed'#名册存储换值后广播
分区快照变了='agent-preset/section-changed'#分区存储换值后广播


@数据类(frozen=True)
class 分区说明:
    '这一页所有固定中文：页眉、分组名、动作名与徽标'
    标题:str
    导语:str
    内置分组:str
    自定义分组:str
    设为默认:str
    已是默认:str
    加载失败:str
    查看配置:str
    模式说明:str
    如何使用:str
    创造入口:str
    暂无说明:str


分区说明实例=分区说明(
    标题='Agent 预设',
    导语='选择 Agent 的工具和工作方式。日常任务用「标准模式」，扩展 DSH 的能力用「创造模式」。',
    内置分组='内置',
    自定义分组='自定义',
    设为默认='设为新任务默认',
    已是默认='新任务默认',
    加载失败='加载失败',
    查看配置='查看配置',
    模式说明='模式说明',
    如何使用='如何使用',
    创造入口='让 Agent 帮我创建预设模式',
    暂无说明='暂无说明。',
)


class 预设分区(组件):
    '设置里的预设分区，浮层由别处持有'
    必需份额=(
        'close','名册存储','分区存储',
        '设为默认','打开查看','打开帮助',
        '进入创造模式',
    )
    __样式表__=所有样式
    __监听事件__=(名册快照变了,分区快照变了)

    def 渲染(自身)->object:
        '内置分组、自定义分组与创造模式入口，整棵按这一轮快照重建'
        名册快照=自身.属性['名册存储'].读快照()
        子节点列=[自身.计算页眉()]
        if 名册快照.失败说明!='':
            子节点列.append(自身.计算失败说明(名册快照.失败说明))
        属性={'class':'section','data-dsh-css':样式模块}
        if 名册快照.状态!='就绪':
            return section(属性,*子节点列)
        内置分组=自身.计算分组(分区说明实例.内置分组,自身.取可见条目(名册快照,True))
        自定义分组=自身.计算分组(
            分区说明实例.自定义分组,
            自身.取可见条目(名册快照,False),
            自身.计算创造入口(名册快照),
        )
        if 内置分组 is not None:
            子节点列.append(内置分组)
        if 自定义分组 is not None:
            子节点列.append(自定义分组)
        return section(属性,*子节点列)

    def 取可见条目(自身,名册快照:名册快照,是否内置:bool)->list:
        '按内置与自定义分开，编码工具关掉时藏起 PTC 与极简'
        结果=[]
        for 预设条目 in 名册快照.预设条目:
            if 内置预设判定工具.是否内置预设(预设条目) is not 是否内置:
                continue
            if 名册快照.编码工具开启 is not True and 预设名册.预设名册工具.是编码工具预设(预设条目):
                continue
            结果.append(预设条目)
        return 结果

    def 计算页眉(自身)->object:
        '标题与一句导语'
        标题=h2({'class':'title','data-dsh-css':样式模块},分区说明实例.标题)
        导语=p({'class':'intro','data-dsh-css':样式模块},分区说明实例.导语)
        return div({'class':'header','data-dsh-css':样式模块},标题,导语)

    def 计算失败说明(自身,说明:str)->object:
        '名册读取或默认写入的失败句'
        return p({'class':'error','data-dsh-css':样式模块,'role':'alert'},说明)

    def 计算分组(自身,标题:str,条目列:list,分组尾:object=None)->object|None:
        '一个分组的标题、卡片列与可选的分组尾。两者都空就返回 None'
        if len(条目列)==0 and 分组尾 is None:
            return None
        分组子节点=[h3({'class':'groupHead','data-dsh-css':样式模块},标题)]
        if len(条目列)>0:
            卡片列=[]
            for 预设条目 in 条目列:
                卡片列.append(自身.计算预设卡(预设条目))
            分组子节点.append(ul({'class':'cards','data-dsh-css':样式模块},*卡片列))
        if 分组尾 is not None:
            分组子节点.append(分组尾)
        return section({'class':'group','data-dsh-css':样式模块},*分组子节点)

    def 计算预设卡(自身,预设条目:object)->object:
        '一张预设卡：名字、标识、说明、默认标记、帮助与查看'
        标识=预设条目.标识
        展示=预设名册.预设名册工具.取预设展示(预设条目)
        健康=预设名册.预设名册工具.是健康预设(预设条目)
        默认=预设条目.是默认 is True
        损坏说明=预设条目.损坏说明
        动作=分区说明实例.已是默认 if 默认 is True else 分区说明实例.设为默认
        类名='card'
        if 健康 is not True:
            类名=类名+' cardBroken'
        if 默认 is True:
            类名=类名+' cardActive'
        主属性={
            'type':'button','class':'cardMain','data-dsh-css':样式模块,
            'aria-pressed':'true' if 默认 is True else 'false',
            'aria-disabled':'true' if 健康 is not True else 'false',
            'aria-label':动作+'：'+展示.名称,
            'title':动作,
            '被点击时':自身.点击_默认按钮(标识),
        }
        #已经是默认时主按钮停用。加载失败的卡带上损坏说明
        if 默认 is True:
            主属性['disabled']=True
        身份子节点=[span({'class':'cardName','data-dsh-css':样式模块,'title':展示.名称},展示.名称)]
        if 健康 is not True:
            身份子节点.append(span({'class':'brokenBadge','data-dsh-css':样式模块},
                分区说明实例.加载失败,
                span({'class':'brokenTip','data-dsh-css':样式模块,'aria-hidden':'true'},损坏说明),
            ))
        分组名=分区说明实例.内置分组 if 内置预设判定工具.是否内置预设(预设条目) else 分区说明实例.自定义分组
        身份子节点.append(span({
            'class':'cardBadge','data-dsh-css':样式模块,
            'data-tone':'solid' if 默认 is True else 'outline',
        },分区说明实例.已是默认 if 默认 is True else 分组名))
        身份行=span({'class':'cardHead','data-dsh-css':样式模块},
            span({'class':'cardIdentity','data-dsh-css':样式模块},*身份子节点),
            code({'class':'cardId','data-dsh-css':样式模块,'title':标识},标识),
        )
        说明文本=分区说明实例.暂无说明 if 展示.说明 is None else 展示.说明
        主内容子节点=[
            身份行,
            span({'class':'cardDesc','data-dsh-css':样式模块,'title':说明文本},说明文本),
        ]
        if 健康 is not True:
            主内容子节点.append(span({'class':'cardBrokenReason','data-dsh-css':样式模块,'role':'alert'},损坏说明))
        脚部子节点=[]
        if 内置预设判定工具.是否内置预设(预设条目) is True:
            卡动作列=('说明','用法','查看')
        else:
            卡动作列=('查看',)
        for 卡动作 in 卡动作列:
            if 卡动作=='查看':
                脚部子节点.append(button({
                    'type':'button','class':'iconButton','data-dsh-css':样式模块,
                    'data-tip':分区说明实例.查看配置,'aria-label':分区说明实例.查看配置+'：'+展示.名称,
                    '被点击时':自身.点击_查看按钮(标识),
                },具名图标.浏览16({})))
                continue
            if 卡动作=='说明':
                显示名=分区说明实例.模式说明
            else:
                显示名=分区说明实例.如何使用
            脚部子节点.append(button({
                'type':'button','class':'helpButton',
                'data-dsh-css':样式模块,
                'aria-label':显示名+'：'+展示.名称,
                '被点击时':自身.点击_帮助按钮(标识,卡动作),
            },显示名))
        return li({'class':类名,'data-dsh-css':样式模块},
            button(主属性,*主内容子节点),
            div({'class':'cardFoot','data-dsh-css':样式模块},*脚部子节点),
        )

    def 计算创造入口(自身,名册快照:名册快照)->object|None:
        '自定义分组末尾进入创造模式的一行'
        if 预设名册.预设名册工具.是创造入口可用(名册快照) is not True:
            return None
        return button({
            'type':'button','class':'creatorButton','data-dsh-css':样式模块,
            '被点击时':自身.点击_创造按钮,
        },具名图标.加号16({'size':14}),分区说明实例.创造入口)

    def 点击_默认按钮(自身,标识:str)->可调用:
        '把这一份设为默认。返回按位的点击回调'
        def 被点击(_事件:object=None):
            '坏掉的不能设为默认'
            名册快照=自身.属性['名册存储'].读快照()
            预设条目=预设名册.预设名册工具.取预设条目(名册快照,标识)
            if 预设条目 is None:
                return
            if 预设名册.预设名册工具.是健康预设(预设条目) is not True:
                return
            自身.属性['设为默认'](标识)
        return 被点击

    def 点击_查看按钮(自身,标识:str)->可调用:
        '打开这一份的组装。返回按位的点击回调'
        def 被点击(_事件:object=None):
            '点查看配置'
            自身.属性['打开查看'](标识)
        return 被点击

    def 点击_帮助按钮(自身,标识:str,帮助页:str)->可调用:
        '打开这一份帮助的某一页。返回按位的点击回调'
        def 被点击(_事件:object=None):
            '点模式说明或如何使用'
            自身.属性['打开帮助'](标识,帮助页)
        return 被点击

    def 点击_创造按钮(自身,_事件:object=None):
        '暂存创造模式并关掉设置'
        自身.属性['进入创造模式']()
        自身.属性['close']()
