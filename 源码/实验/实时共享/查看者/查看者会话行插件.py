'查看页侧栏上的分叉来源标记'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import span,text
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..分享选项 import 分享选项工具
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['查看者会话行插件','查看者分叉标记']

会话列表变了='session/list-changed'#会话列表源一次通知广播一次


class 会话行工具:
    '会话列表快照里按标识取一行'
    @staticmethod
    def 按标识获取(列表:object,标识:object)->object:
        '列表快照里的一行'
        if isinstance(列表,dict):
            按标识=列表.get('byId') or {}
        else:
            按标识=getattr(列表,'byId',{}) or {}
        if isinstance(按标识,dict):
            return 按标识.get(标识)
        return None


class 查看者会话行插件:
    '在会话行前面挂上分叉标记'
    依赖=['slots','locale','sessions']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 注入(*位置参数:object)->dict:
            '整份会话表，分叉标记自己按行算'
            return {
                '会话面':上下文.sessions,
            }

        def 登记()->object:
            'liveshare.fork 这一格'
            return 上下文.slots.register({
                'name':'sidebar.session.row.leading',
                'id':'liveshare.fork',
                'inject':注入,
            },查看者分叉标记)

        def 效应()->object:
            '插进行首槽'
            return 上下文.slots.inject('sidebar.session.row.leading',登记)

        上下文.副作用(效应)

default=查看者会话行插件


class 查看者分叉标记(组件):
    '有分叉谱系才画。来源标题能读到就写进提示'
    必需份额=('会话面',)
    __监听事件__=(会话列表变了,)

    def 渲染(自身)->object:
        '叉子字形。没有谱系就藏起'
        会话标识=自身.属性.get('sessionId')
        列表=自身.属性['会话面'].list.取快照()
        会话行=会话行工具.按标识获取(列表,会话标识)
        if isinstance(会话行,dict):
            投影=会话行.get('projectionValues') or {}
        elif 会话行 is None:
            谱系值=None
            投影=None
        else:
            投影=getattr(会话行,'projectionValues',None) or {}
        if 投影 is not None:
            if isinstance(投影,dict):
                谱系值=投影.get('forkLineage')
            else:
                谱系值=getattr(投影,'forkLineage',None)
        谱系=None
        if isinstance(谱系值,dict) and 谱系值.get('origin')=='fork' and 谱系值.get('workspaceReadOnly') is True:
            源会话=谱系值.get('sourceSessionId')
            if isinstance(源会话,str):
                谱系=源会话
            else:
                谱系=''
        if 谱系 is None:
            return span({'data-liveshare-fork':'true','hidden':True})
        标题行=会话行工具.按标识获取(列表,谱系) if 谱系 else None
        if 标题行 is None:
            标题=None
        elif isinstance(标题行,dict):
            标题=标题行.get('title')
        else:
            标题=getattr(标题行,'title',None)
        译函数=自身.属性.get('t')
        if 标题:
            提示=分享选项工具.获取文案(译函数,'viewer.row.forkSource',{'title':标题})
        else:
            提示=分享选项工具.获取文案(译函数,'viewer.row.fork')
        return span({'data-liveshare-fork':'true','title':提示},text('⑂'))
