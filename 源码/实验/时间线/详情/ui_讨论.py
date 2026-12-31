'讨论列表和编辑框'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,li,span,textarea,ul
lazy from ..样式_时间线 import 样式模块
if 仅类型检查:
    from ..记录.校验批注 import 时间线控制

__all__=['讨论视图']


class 讨论视图:
    '批注列表、编辑器和控制状态提示的界面构造'
    @staticmethod
    def 列表(批注表:list)->object:
        '已有的讨论。回复靠左一条边'
        if len(批注表)==0:
            return ul({'class':'timeline-annotation-list','data-dsh-css':样式模块},
                li({'class':'timeline-muted','data-dsh-css':样式模块},'暂无讨论'))
        项列=[]
        for 批注 in 批注表:
            if 批注.回复 is None:
                态文='待回复'
            else:
                态文='已回复'
            子节点=[
                div({'class':'timeline-annotation-heading','data-dsh-css':样式模块},
                    span({},'你'),
                    span({},态文),),
                div({},批注.文本),
            ]
            if 批注.回复 is not None:
                子节点.append(div({'class':'timeline-annotation-reply','data-dsh-css':样式模块},
                    '智能体'+'：'+批注.回复.文本))
            if 批注.控制 is not None:
                子节点.append(div({'class':'timeline-muted','data-dsh-css':样式模块},
                    讨论视图.控制说明(批注.控制)))
            项列.append(li({'class':'timeline-annotation','data-dsh-css':样式模块},*子节点))
        return ul({'class':'timeline-annotation-list','data-dsh-css':样式模块},*项列)

    @staticmethod
    def 控制说明(控制:时间线控制)->str:
        '把控制请求的动作、送达和结局写成人能看懂的一句'
        动作='暂停' if 控制.动作=='pause' else '继续'
        状态表={
            'applied':'已应用',
            'completed':'任务已完成',
            'unavailable':'任务已不在计划中',
            'answered':'已回复，状态未变',
            'superseded':'已被新请求替代',
        }
        结局=控制.结局
        if 结局 is not None:
            状态文=状态表.get(结局.状态,结局.状态)
        elif 控制.送达=='unknown':
            状态文='送达未确认'
        else:
            状态文='等待确认'
        return '请求'+动作+' · '+状态文

    @staticmethod
    def 编辑(草稿:dict,变更:可调用,发送:可调用)->object:
        '草稿和发送。忙的时候按钮不可用'
        文本=草稿.get('text') or ''

        def 关掉(_事件:object=None):
            '收起编辑器，文字先留着'
            变更({'open':False})

        确定属性={'type':'button','class':'timeline-primary','data-dsh-css':样式模块}
        if 草稿.get('busy') is True or 文本.strip()=='':
            确定属性['disabled']=True

        def 输入了(事件:object=None):
            '发送钮跟正文是否为空走。整页重铺会丢掉焦点'
            目标=getattr(事件,'target',None)
            if 目标 is None:
                return
            正文=getattr(目标,'value','') or ''
            变更({'text':正文})
            按钮=目标.parentNode.查询元素('.timeline-primary')
            if 按钮 is None:
                return
            if 草稿.get('busy') is True or 正文.strip()=='':
                按钮.setAttribute('disabled','true')
            else:
                按钮.removeAttribute('disabled')

        def 点击_发送按钮(_事件:object=None):
            '交给外面保存'
            发送()

        return div({'class':'timeline-annotation-editor','data-dsh-css':样式模块},
            textarea({
                'placeholder':'描述问题、提出疑问，或请求添加工作…',
                '输入中时':输入了,
            },文本),
            div({},
                button({'type':'button','被点击时':关掉},'取消'),
                button(确定属性,'发送给智能体'),),)
