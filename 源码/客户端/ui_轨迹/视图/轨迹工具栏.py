'轨迹工具栏：时长开关、折叠轮次和调用、搜索'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,input,span,text
lazy from ...ui_基础界面组件 import 描边图标工具
lazy from ...ui_基础界面组件 import circle,path,svg
lazy from .样式_轨迹工具栏 import 样式模块

__all__=['轨迹工具栏','样式模块']


class 时长按钮(button):
    '使用实际时长与实际等宽操作之间的开关'

    def __init__(自身,实测:object,切换:可调用):
        super().__init__({
            'type':'button',
            'class':'toggle',
            'data-dsh-css':样式模块,
            'aria-label':'使用实际时长',
            'aria-pressed':'true' if 实测 else 'false',
            'title':'使用等宽操作' if 实测 else '使用实际时长',
            '被点击时':切换,
        },svg({
            'class':'toggleIcon',
            'data-dsh-css':样式模块,
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
        },circle({'cx':'8','cy':'8','r':'5.25'}),path({'d':'M8 4.75V8l2.25 1.5'})),'时长')


class 实际时间按钮(button):
    '实际时间开关。整颗控件由样式表按 data-on 画'

    def __init__(自身,实际时间:object,切换:可调用):
        super().__init__({
            'type':'button',
            'class':'control',
            'data-dsh-css':样式模块,
            'role':'switch',
            'hidden':True,
            'aria-checked':'true' if 实际时间 else 'false',
            '被点击时':切换,
        },span({},'实际时间'),span({
            'class':'controlTrack',
            'aria-hidden':'true',
            'data-dsh-css':样式模块,
            'data-on':'true' if 实际时间 else None,
        },span({'class':'controlThumb','data-dsh-css':样式模块})))


class 折叠按钮(button):
    '一次收起或展开所有轮次或所有调用'

    def __init__(自身,标签文字:str,无障碍文字:str,已收起:object,点击:可调用):
        super().__init__({
            'type':'button',
            'class':'action',
            'data-dsh-css':样式模块,
            'aria-label':无障碍文字,
            'aria-pressed':'true' if 已收起 else 'false',
            'title':无障碍文字,
            '被点击时':点击,
        },
            span({'class':'actionIcon','aria-hidden':'true','data-dsh-css':样式模块},
                text('⊞' if 已收起 else '⊟')),
            标签文字,
        )


class 轨迹工具栏(div):
    '时长、时间、轮次、调用与搜索。整棵描述按这一轮的份额算'

    def __init__(自身,属性:dict):
        #按这一轮份额决定时长、时间和收起文案
        实测=属性.get('actualDuration')
        实际时间=属性.get('actualTime')
        轮次收起=属性.get('allTurnsCollapsed')
        调用收起=属性.get('allAssistantsCollapsed')
        查询=属性.get('searchQuery') or ''
        轮次文字='展开所有轮次' if 轮次收起 else '收起所有轮次'
        调用文字='展开所有调用' if 调用收起 else '收起所有调用'
        搜索子=轨迹工具栏.搜索子(查询,属性['onSearchQueryChange'])

        #左边是开关和折叠，右边是搜索
        super().__init__({
            'class':'root',
            'data-dsh-css':样式模块,
            'role':'toolbar',
            'aria-label':'轨迹工具栏',
        },div({'class':'inner','data-dsh-css':样式模块},
            div({'class':'actions','data-dsh-css':样式模块},
                时长按钮(实测,属性['onActualDurationChange']),
                实际时间按钮(实际时间,属性['onActualTimeChange']),
                折叠按钮('轮次',轮次文字,轮次收起,属性['onToggleAllTurns']),
                折叠按钮('调用',调用文字,调用收起,属性['onToggleAllAssistants']),
            ),
            div({'class':'search','data-dsh-css':样式模块},*搜索子)))

    @staticmethod
    def 搜索子(查询:str,改查询:可调用)->list:
        '搜索图标能画出来才放进输入框前面'
        图=描边图标工具.描边图标({
            'size':11,
            'class':'searchIcon',
            'data-dsh-css':样式模块,
        },'0 0 16 16',[
            'M6.58727 11.8586C9.55061 11.8586 11.9529 9.45637 11.9529 6.49304C11.9529 3.5297 9.55061 1.12744 6.58727 1.12744C3.62394 1.12744 1.22168 3.5297 1.22168 6.49304C1.22168 9.45637 3.62394 11.8586 6.58727 11.8586Z',
            'M10.2991 10.3933L14.7783 14.8725',
        ],16,1)
        搜索子=[]
        if 图 is not None:
            搜索子.append(图)
        搜索子.append(input({
            'type':'search',
            'class':'searchInput',
            'data-dsh-css':样式模块,
            'aria-label':'搜索轨迹',
            'placeholder':'搜索',
            'value':查询,
            '输入中时':改查询,
        }))
        return 搜索子
