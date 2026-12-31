'设置页里的运行限制节。两个输入字段是子组件，靠取值字段自己的句柄保节点'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,h3,p,section,table,tbody,td,th,tr
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 取值字段
lazy from .限额状态 import 限额宿主变了,限额草稿变了
lazy from .样式_子智能体限额字段 import 样式模块,所有样式 as 限额字段样式
lazy from .样式_子智能体卡片 import 所有样式 as 卡片样式
if 仅类型检查:
    from pywebbridge.元素 import 元素

__all__=['样式模块','所有样式','限额设置节']

#本包限额几何与设置页的分节几何各是各的模块名，互不覆盖
所有样式=[*限额字段样式,*卡片样式]


class 限额设置节(组件):
    '运行限制节：标题、深度与并行容量两个字段。说明由取值字段自己开合'
    必需份额=('投影','限额','输入限额字段','清限额字段')
    __样式表__=所有样式
    __监听事件__=(限额宿主变了,限额草稿变了)#父级刷新不带着子级走，两节各自醒

    def __init__(自身,属性:dict):
        '按实例生成一次标题标识，aria-labelledby 跨轮不变'
        super().__init__(属性)
        自身.标题标识='subagent-limits-'+str(id(自身))

    def 子组件(自身)->tuple:
        '深度与容量各一个取值字段。标识是 深度 与 容量'
        投影=自身.属性['投影']
        禁用=(not 投影.可写) or 投影.保存中

        def 输入回调(字段名:str)->可调用:
            '这个字段的输入回调。失焦时才把草稿交给暂存'

            def 输入(文本:str):
                '把这次失焦的草稿交给暂存'
                自身.属性['输入限额字段'](字段名,文本)
            return 输入

        def 清除回调(字段名:str)->可调用:
            '这个字段的清除回调，返回复位后该显示的文本'

            def 清除()->str:
                '清除这一项的覆盖'
                return 自身.属性['清限额字段'](字段名)
            return 清除

        #0 是禁用子智能体，1 只允许主 Agent 创建。工具自己的深度优先
        深度说明=div({},
            p({'class':'helpText','data-dsh-css':样式模块},
                '限制 Agent 创建子智能体的递归层级。'),
            table({
                'class':'depthTable',
                'data-dsh-css':样式模块,
                'aria-label':'最大递归深度说明',
            },tbody({},
                tr({},th({'scope':'row'},'0'),td({},'禁用子智能体')),
                tr({},th({'scope':'row'},'1'),td({},'仅允许主 Agent 创建子智能体')),
            )),
            p({'class':'helpText','data-dsh-css':样式模块},
                '如果某个工具单独设置了最大递归深度，以该工具的设置为准。'),
        )
        容量说明=div({},
            p({'class':'helpText','data-dsh-css':样式模块},
                '同一主 Agent 下，所有递归层级同时存活的子智能体总数，主 Agent 不计入。达到上限时，新的启动请求会被拒绝。'),
        )
        深度文本=自身.属性['限额'].取字段文本('maxDepth')
        容量文本=自身.属性['限额'].取字段文本('maxActiveSubagents')
        深度校验=自身.属性['限额'].取字段校验('maxDepth')
        容量校验=自身.属性['限额'].取字段校验('maxActiveSubagents')
        深度份额={
            '标识':'plugin-config-subagent-depth',
            '标题':'最大递归深度',
            '覆盖文字':'已覆盖',
            '复位文字':'恢复默认',
            '非法说明':'请输入不小于 0 的整数。',
            '数字':True,
            '禁用':禁用,
            '文本':深度文本,
            '已覆盖':投影.深度.已覆盖,
            '非法':深度校验(深度文本),
            '校验回调':深度校验,
            '编辑回调':输入回调('maxDepth'),
            '复位回调':清除回调('maxDepth'),
            '帮助标题':'最大递归深度说明',
            '帮助内容':深度说明,
        }
        容量份额={
            '标识':'plugin-config-subagent-capacity',
            '标题':'子智能体并行数量上限',
            '覆盖文字':'已覆盖',
            '复位文字':'恢复默认',
            '非法说明':'请输入不小于 1 的整数。',
            '数字':True,
            '禁用':禁用,
            '文本':容量文本,
            '已覆盖':投影.容量.已覆盖,
            '非法':容量校验(容量文本),
            '校验回调':容量校验,
            '编辑回调':输入回调('maxActiveSubagents'),
            '复位回调':清除回调('maxActiveSubagents'),
            '帮助标题':'子智能体并行数量上限说明',
            '帮助内容':容量说明,
        }
        return (('深度',取值字段,深度份额),('容量',取值字段,容量份额))

    def 渲染(自身)->元素:
        '标题与两个字段坑。说明内容作为取值字段的帮助传下去，本节不建节点'
        return section({
            'class':'section limitsSection',
            'data-dsh-css':'subagentCard',
            'aria-labelledby':自身.标题标识,
        },
            h3({
                'class':'heading',
                'data-dsh-css':'subagentCard',
                'id':自身.标题标识,
            },'运行限制'),
            自身.取坑('深度'),
            自身.取坑('容量'),
        )
