'设置页里的模型选择节：权限开关、目录状态与按提供方分组的候选行'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import (
    button,div,fieldset,h3,input,label,legend,p,section,span,text,
)
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 开关标记
lazy from .模型状态 import 模型目录状态,模型宿主变了
lazy from .样式_子智能体模型选择字段 import 样式模块,所有样式 as 模型字段样式
lazy from .样式_子智能体卡片 import 所有样式 as 卡片样式
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=[
    '样式模块','开关标签','所有样式','模型候选行',
    '模型目录区','模型选择节',
]

开关标签='允许 Agent 为子智能体选择模型'
#本包模型几何与设置页的分节几何各是各的模块名，互不覆盖
所有样式=[*模型字段样式,*卡片样式]


class 模型候选行(组件):
    '一条精确模型路由：勾选框、模型名、路由与不可用徽标'
    必需份额=('候选','禁用','换模型路由')
    __样式表__=所有样式
    __监听事件__=(模型宿主变了,)#勾选态由宿主投影收敛，父级刷新不带着这一行走

    def 渲染(自身)->元素:
        '勾选框、模型名、路由与不可用徽标。模型名、提供方名与路由串全走 text，不按 HTML 解析'
        候选=自身.属性['候选']

        def 暂存路由(_事件:JavaScript对象|None=None):
            '勾选或取消这一条精确路由'
            自身.属性['换模型路由'](候选.键名)

        勾选框=input({
            'type':'checkbox',
            'checked':候选.已选,
            'disabled':自身.属性['禁用'],
            '已变更时':暂存路由,
        })
        路由串=候选.路由.提供方+'/'+候选.路由.模型
        子节点列=[
            勾选框,
            span({},
                span({'class':'modelName','data-dsh-css':样式模块},text(候选.模型名)),
                span({'class':'route','data-dsh-css':样式模块},
                    text(候选.提供方名+' · '+路由串)),
            ),
        ]
        if not 候选.可用:
            子节点列.append(
                span({'class':'unavailable','data-dsh-css':样式模块},'当前不可用'))
        return label({'class':'model','data-dsh-css':样式模块},*子节点列)


class 模型目录区(组件):
    '目录状态、失败重试、部分失败与按提供方分组的候选行'
    必需份额=('投影','换模型路由','刷新模型目录')
    __样式表__=所有样式
    __监听事件__=(模型宿主变了,)#目录与候选都随宿主投影换，本区自己醒

    def 分组列(自身)->tuple:
        '可用候选按提供方相邻归组；不可用的已存路由收进最后一组。返回 (标题, 候选列) 元组'
        可用分组=[]
        不可用候选=[]
        for 候选 in 自身.属性['投影'].候选:
            if not 候选.可用:
                不可用候选.append(候选)
                continue
            if len(可用分组)==0 or 可用分组[-1][0]!=候选.提供方名:
                可用分组.append((候选.提供方名,[]))
            可用分组[-1][1].append(候选)
        if len(不可用候选)>0:
            可用分组.append(('已保存但当前不可用',不可用候选))
        return tuple((标题,tuple(候选列)) for 标题,候选列 in 可用分组)

    def 子组件(自身)->tuple:
        '每条候选一个行组件，标识是 候选+键名。键名跨轮稳定'
        投影=自身.属性['投影']
        禁用=(not 投影.可写) or 投影.保存中
        声明=[]
        for 候选 in 投影.候选:
            声明.append(('候选'+候选.键名,模型候选行,{
                '候选':候选,
                '禁用':禁用,
                '换模型路由':自身.属性['换模型路由'],
            }))
        return tuple(声明)

    def 渲染(自身)->元素:
        '目录提示与候选框。候选行坑按提供方分组摆进同一个 fieldset'
        投影=自身.属性['投影']
        子节点列=[]
        if 投影.目录状态==模型目录状态.加载中:
            子节点列.append(p({
                'class':'notice','data-dsh-css':样式模块,'role':'status',
            },'正在加载模型…'))
        if 投影.目录状态==模型目录状态.失败:
            def 点击_重试按钮(_事件:JavaScript对象|None=None):
                '重读一次模型目录。状态先落到加载中，本区随新投影刷新'
                自身.属性['刷新模型目录']()
            子节点列.append(div({
                'class':'catalogError','data-dsh-css':样式模块,'role':'alert',
            },
                span({},'无法加载模型。'),
                button({
                    'type':'button',
                    'id':'plugin-config-subagent-model-retry',
                    'data-dsh-css':样式模块,
                    '被点击时':点击_重试按钮,
                },'重试'),
            ))
        if 投影.目录部分失败:
            子节点列.append(p({'class':'notice','data-dsh-css':样式模块},
                '部分模型提供方暂时无法加载；已保存的选择仍可移除。'))
        if len(投影.候选)>0:
            分组节点列=[legend({},'Agent 可选择的模型')]
            for 分组标题,候选列 in 自身.分组列():
                行节点列=[div(
                    {'class':'providerName','data-dsh-css':样式模块},text(分组标题))]
                for 候选 in 候选列:
                    行节点列.append(自身.取坑('候选'+候选.键名))
                分组节点列.append(div(
                    {'class':'modelGroup','data-dsh-css':样式模块},*行节点列))
            子节点列.append(fieldset(
                {'class':'models','data-dsh-css':样式模块},*分组节点列))
        elif 投影.目录状态==模型目录状态.就绪:
            子节点列.append(p({'class':'notice','data-dsh-css':样式模块},
                '当前没有模型提供方公布模型。'))
        return div({'class':'selection','data-dsh-css':样式模块},*子节点列)


class 模型选择节(组件):
    '模型选择节：权限开关、目录加载与失败、候选分组与冲突提示'
    必需份额=('投影','设模型开启','换模型路由','刷新模型目录')
    __样式表__=所有样式
    __监听事件__=(模型宿主变了,)#父级刷新不带着子级走，本节自己醒

    def __init__(自身,属性:dict):
        '按实例生成一次标题标识，aria-labelledby 跨轮不变'
        super().__init__(属性)
        自身.标题标识='subagent-models-'+str(id(自身))

    def 子组件(自身)->tuple:
        '开启时才声明目录区。开关是纯受控原语，由本节每轮直接造描述，不进子组件'
        投影=自身.属性['投影']
        if not 投影.开启:
            return ()
        return (('目录区',模型目录区,{
            '投影':投影,
            '换模型路由':自身.属性['换模型路由'],
            '刷新模型目录':自身.属性['刷新模型目录'],
        }),)

    def 渲染(自身)->元素:
        '标题、开关行、开合说明、目录区与冲突提示'
        投影=自身.属性['投影']
        if 投影.开启:
            提示文='开启后，Agent 可以从下方授权模型中，为每个子智能体选择提供方、模型和推理强度。仅影响新会话。'
        else:
            提示文='关闭后，子智能体使用配置的默认模型或继承父 Agent 的模型；已选模型会保留。'
        子节点列=[
            h3({
                'class':'heading',
                'data-dsh-css':'subagentCard',
                'id':自身.标题标识,
            },'模型选择'),
            div({'class':'permission','data-dsh-css':样式模块},
                div({'class':'toggleRow','data-dsh-css':样式模块},
                    span({'class':'toggleLabel','data-dsh-css':样式模块},开关标签),
                    开关标记(
                        选中=投影.开启,
                        禁用=(not 投影.可写) or 投影.保存中,
                        标签=开关标签,
                        变更=自身.属性['设模型开启'],
                    ),
                ),
                p({'class':'hint','data-dsh-css':样式模块},提示文),
            ),
        ]
        if 投影.开启:
            子节点列.append(自身.取坑('目录区'))
        if 投影.是选择非法():
            子节点列.append(p({'class':'invalid','data-dsh-css':样式模块},
                '保存前请至少选择一个模型。'))
        if 投影.有冲突:
            子节点列.append(p(
                {'class':'conflict','data-dsh-css':样式模块,'role':'status'},
                '设置已在其他位置更新。请放弃修改后重试。'))
        return section({
            'class':'section',
            'data-dsh-css':'subagentCard',
            'aria-labelledby':自身.标题标识,
        },*子节点列)
