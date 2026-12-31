'浏览器里的用户提问：作曲卡片、迟到回复，以及转发来的提问瀑布'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from . import (
    异常,
    约定,
    问题回复,
    问题回复视图,
    提问卡片,
    提问共用,
    计划审阅面板,
    样式_问题回复视图,
    样式_提问撰写器,
    样式_计划审阅面板,
)
lazy from .异常 import 提问拒绝#线路拒绝
lazy from .约定.槽位 import 待答提问,瀑布通道#卡片与通道
lazy from .问题回复 import 问题回复定义,回复种类#对话节点
lazy from .问题回复视图 import 问题回复视图#气泡
lazy from .提问卡片 import 提问流,所有样式#逐题卡片与样式
lazy from .提问卡片 import 提问撰写器#作曲入口
lazy from .提问共用 import 解析推荐标签#推荐标记
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '异常','约定','问题回复','问题回复视图','提问卡片','提问共用','提问撰写器',
    '提问流','解析推荐标签','所有样式','计划审阅面板',
    '样式_问题回复视图','样式_提问撰写器','样式_计划审阅面板',
    '用户提问界面插件',
]


def 排队回复(收件:object)->set:
    '收件箱里还没被接纳的提问回复，按调用标识收成集合'
    排队=set()
    if 收件 is None:
        return 排队
    for 字段 in ('next-step','next-turn'):
        if 字段 not in 收件 or 收件[字段] is None:
            continue
        for 消息 in 收件[字段]:
            if type(消息) is not dict or 'source' not in 消息:
                continue
            来源=消息['source']
            if type(来源) is not dict:
                continue
            if 'kind' not in 来源 or 来源['kind']!=回复种类:
                continue
            if 'callId' in 来源 and type(来源['callId']) is str:
                排队.add(来源['callId'])
    return 排队


class 提问卡片表:
    '按卡片键保存已发布的提问。隐藏的卡片不在待处理表里，仍由这里决定何时结束'
    def __init__(自身,上下文:上下文,发布:可调用):
        '记下上下文与待处理交互的发布函数'
        自身.上下文=上下文#卡片广播用
        自身.发布=发布#发布到会话
        自身._表={}#键到卡片

    def 按调用(自身,会话标识:object,调用标识:object)->dict|None:
        '按会话和工具调用找卡片。没有就是没有'
        键=待答提问.键于(会话标识,调用标识)
        if 键 in 自身._表:
            return 自身._表[键]
        return None

    def 全部(自身)->list:
        '当前所有卡片'
        return list(自身._表.values())

    def 会话键(自身,会话标识:object)->list:
        '这一会话还登记着的草稿键'
        结果=[]
        for 卡片 in 自身.全部():
            if 卡片['待答'].sessionId==会话标识:
                结果.append(卡片['待答'].key)
        return 结果

    def 确保(自身,会话标识:object,问题:object,调用标识:object)->dict:
        '有调用标识就复用。没有则每次新建'
        if 调用标识 is not None:
            已有=自身.按调用(会话标识,调用标识)
            if 已有 is not None:
                return 已有
        def 同胞()->list:
            '创建之后仍向登记表要这一会话的键'
            return 自身.会话键(会话标识)
        return 自身._创建(待答提问(自身.上下文,会话标识,问题,调用标识,同胞))

    def _创建(自身,待:待答提问)->dict:
        '发布到作曲座位，并记下这张卡片'
        请求集合=set()#还没结束的转发
        def 委托清理():
            '卸下时把瀑布交给下一环，并等转发结束'
            待.委托()
            for 门闩 in list(请求集合):
                门闩.wait()
        箱={'撤销':自身.发布(待,委托清理)}#当前发布
        def 隐藏():
            '从座位撤下，请求还在'
            if 箱['撤销'] is not None:
                箱['撤销']()
                箱['撤销']=None
        def 揭示():
            '重新发布，让它压过别的待处理'
            if 箱['撤销'] is not None:
                箱['撤销']()
            箱['撤销']=自身.发布(待,委托清理)
        卡片={'待答':待}#先占位，移除要认出自己
        def 移除():
            '从登记表删掉并关掉卡片'
            if 待.key not in 自身._表 or 自身._表[待.key] is not 卡片:
                return
            del 自身._表[待.key]
            待.关闭()
            if 箱['撤销'] is not None:
                箱['撤销']()
                箱['撤销']=None
        def 跟踪(门闩:object)->可调用:
            '转发开始时记下，结束时摘掉'
            请求集合.add(门闩)
            def 结束():
                '这一次转发已经结束'
                请求集合.discard(门闩)
            return 结束
        def 有请求()->bool:
            '还有转发没结束'
            return len(请求集合)>0
        卡片['隐藏']=隐藏
        卡片['揭示']=揭示
        卡片['移除']=移除
        卡片['跟踪']=跟踪
        卡片['有请求']=有请求
        if 待.review is None:
            待.接上座位({'隐藏':隐藏})
        else:
            待.接上座位({'隐藏':移除})
        自身._表[待.key]=卡片
        return 卡片

    def 揭示(自身,会话标识:object,调用标识:object)->bool:
        '把还能回答的那张放回座位'
        卡片=自身.按调用(会话标识,调用标识)
        if 卡片 is None:
            return False
        卡片['揭示']()
        return True

    def 复核(自身,会话标识:object,调用标识:object,记录:dict)->bool:
        '没有活卡片就按记录做一张只读卡，然后放回座位'
        卡片=自身.按调用(会话标识,调用标识)
        if 卡片 is None:
            def 同胞()->list:
                '这张只读卡也参与草稿修剪'
                return 自身.会话键(会话标识)
            卡片=自身._创建(待答提问(
                自身.上下文,
                会话标识,
                记录['questions'],
                调用标识,
                同胞,
                记录['answers'],
            ))
        卡片['揭示']()
        return True

    def 释放(自身):
        '插件卸下时，把每张还活着的瀑布交回去'
        for 卡片 in 自身.全部():
            卡片['待答'].委托()
            卡片['移除']()


class 回答面板:
    '给工具行调用的两个动作。方法名保持 reveal 和 review'
    def __init__(自身,卡片:提问卡片表):
        '记下卡片表'
        自身.卡片=卡片

    def reveal(自身,会话标识:object,调用标识:object)->bool:
        '把面板放回输入框'
        return 自身.卡片.揭示(会话标识,调用标识)

    def review(自身,会话标识:object,调用标识:object,记录:dict)->bool:
        '打开只读记录'
        return 自身.卡片.复核(会话标识,调用标识,记录)


class 用户提问界面插件:
    '登记草稿、提问卡片、作曲链、迟到回复，并接上提问瀑布'
    依赖=['sessions','uiSession','slots','uiConversation']#所需服务

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        @数据类
        class 提问草稿状态:
            '按请求键记提问进度'
            进度表:dict=字段(default_factory=dict)

        class 提问草稿存储:
            '按请求键记提问进度。变化用 context 广播'
            def __init__(自身):
                '空进度表'
                自身.状态=提问草稿状态()

            def 读快照(自身)->提问草稿状态:
                '当前进度表'
                return 自身.状态

            def 变了(自身):
                '一次写入广播一次'
                上下文.广播('user-questions/changed')

            def 替换(自身,请求键:object,进度:object):
                '按请求键写下这一条进度'
                自身.状态.进度表[请求键]=进度
                自身.变了()

            def 清除(自身,请求键:object):
                '删掉这一条，其它请求留下'
                留下={}
                for 键,值 in 自身.状态.进度表.items():
                    if 键!=请求键:
                        留下[键]=值
                自身.状态.进度表=留下
                自身.变了()

            def 修剪(自身,保留:object):
                '只留下还活着的请求'
                活=set(保留)
                留下={}
                for 键,值 in 自身.状态.进度表.items():
                    if 键 in 活:
                        留下[键]=值
                自身.状态.进度表=留下
                自身.变了()

        提问草稿表={}#会话标识到提问草稿存储
        def 取提问草稿(会话标识:object)->提问草稿存储:
            '按会话取草稿存储。没有就现造'
            已有=提问草稿表.get(会话标识)
            if 已有 is not None:
                return 已有
            实例=提问草稿存储()
            提问草稿表[会话标识]=实例
            return 实例
        def 忘提问草稿(会话标识:object):
            '会话结束时丢掉这一份'
            提问草稿表.pop(会话标识,None)

        def 撰写注入(会话标识:object,*位置参数:object)->dict:
            '这一会话的提问进度'
            实例=提问草稿存储() if 会话标识 is None else 取提问草稿(会话标识)
            return {
                '存储':实例,
            }

        def 会话拆除(派发对象:object,会话:object):
            '丢掉这一会话的提问进度'
            忘提问草稿(会话.id)
        上下文.监听('session/disposed',会话拆除)

        def 优先级(交互:object)->int:
            '计划审阅比普通提问更靠前'
            if 交互.kind=='plan-review':
                return 2
            return 1
        登记待处理=上下文.uiSession.登记待处理交互(优先级)
        卡片=提问卡片表(上下文,登记待处理)
        def 卡片寿命()->可调用:
            '插件卸下时交回每张瀑布'
            def 拆():
                '释放全部卡片'
                卡片.释放()
            return 拆
        上下文.副作用(卡片寿命,'ui-user-questions: cards')

        def 面板寿命()->object:
            '把打开面板的两个动作交给工具行'
            return 上下文.反射.提供服务('userQuestionPanels',回答面板(卡片))
        上下文.副作用(面板寿命,'ui-user-questions: answer panels')

        def 继续提问()->可调用:
            '把投影里还能回答的调用做成卡片。收件箱里排队的回复先不显示成可编辑'
            会话服务=上下文.sessions
            停止表={}#会话到退订
            def 调和():
                '按当前会话列表重绑投影，并增删卡片'
                #按当前会话列表重绑，走了的退订
                快照=会话服务.list.取快照()
                已绑={}
                for 摘要 in 快照['byId'].values():
                    会话标识=摘要['id']
                    绑定=会话服务.binding(会话标识)
                    if 绑定 is not None:
                        已绑[会话标识]=绑定
                for 会话标识,停项 in list(停止表.items()):
                    if 会话标识 in 已绑:
                        continue
                    停项()
                    del 停止表[会话标识]
                for 会话标识,绑定 in 已绑.items():
                    if 会话标识 in 停止表:
                        continue
                    提问面=绑定.session.projections.面('userQuestions')
                    收件面=绑定.session.projections.面('inbox')
                    停提问=提问面.订(调和)
                    停收件=收件面.订(调和)
                    def 停止这一场(停提问:可调用=停提问,停收件:可调用=停收件):
                        '这一场的两份投影都退订'
                        停提问()
                        停收件()
                    停止表[会话标识]=停止这一场
                行表={}#还能回答的行
                for 会话标识,绑定 in 已绑.items():
                    投影=绑定.session.projections.面('userQuestions').取快照()
                    收件=绑定.session.projections.面('inbox').取快照()
                    排队=排队回复(收件)
                    活跃=()
                    if 投影 is not None:
                        活跃=投影['active']
                    for 行 in 活跃:
                        if 行['state']=='continued' and 行['callId'] in 排队:
                            continue
                        键=待答提问.键于(会话标识,行['callId'])
                        行表[键]={'会话':会话标识,'行':行}

                #继续的接上远程，打开的标成 open，没有请求的拿掉
                for 项 in 行表.values():
                    会话标识=项['会话']
                    行=项['行']
                    if 行['state']=='continued':
                        一张=卡片.确保(会话标识,行['questions'],行['callId'])
                        def 远程作答(答案:object,会话标识:object=会话标识,调用标识:object=行['callId']):
                            '本树没有作答方法'
                            raise RuntimeError('本树没有 userQuestions.answer')
                        一张['待答'].接上远程({'作答':远程作答})
                        一张['待答'].设状态('continued')
                        continue
                    已有=卡片.按调用(会话标识,行['callId'])
                    if 已有 is not None:
                        已有['待答'].设状态('open')
                for 一张 in 卡片.全部():
                    待=一张['待答']
                    if 待.callId is None or 待.review is not None:
                        continue
                    if 待.key in 行表 or 一张['有请求']() or 待.有瀑布():
                        continue
                    一张['移除']()
            调和()
            停列表=会话服务.list.订(调和)
            def 停止():
                '退订列表和每一场的投影'
                停列表()
                for 停止项 in 停止表.values():
                    停止项()
                停止表.clear()
            return 停止
        上下文.副作用(继续提问,'ui-user-questions: continued questions')

        def 选择(属性:dict)->待答提问|None:
            '只选中提问卡片'
            待=属性.get('pendingInteraction')
            if type(待) is 待答提问:
                return 待
            return None

        def 登记撰写()->object:
            '等作曲链出现后登记提问入口'
            return 上下文.slots.register({
                'name':'conversation.composer',
                'select':选择,
                'inject':撰写注入,
                'children':{
                    'conversation.plan-review.actions':{'kind':'list','scope':'session'},
                },
            },提问撰写器)
        上下文.slots.inject('conversation.composer',登记撰写)
        上下文.uiConversation.events.register(问题回复定义)
        def 登记回复()->object:
            '等聊天节点出现后登记回复气泡'
            return 上下文.slots.register({
                'name':'conversation.chat.node',
                'key':'question-reply',
            },问题回复视图)
        上下文.slots.inject('conversation.chat.node',登记回复)

        def 监听(拥有方:object,请求:dict,下一:可调用)->object:
            '有会话就把这次瀑布接到卡片上，作答、委托或取消后再把结果交回'
            会话标识=上下文.sessions.scopeOf(拥有方)
            if 会话标识 is None:
                return 下一()
            等待=请求.get('wait')
            调用标识=None
            if 等待 is not None and 'callId' in 等待:
                调用标识=等待['callId']
            if 等待 is not None and 等待.get('timed') is True and 调用标识 is not None:
                #本树没有 userQuestions.attachWait：带时限的等待拿不到前台认领。
                #不能静默当成不限时，否则宿主到点之后收到的答案无处可去
                raise RuntimeError('本树没有 userQuestions.attachWait')
            一张=卡片.确保(会话标识,请求['questions'],调用标识)
            完成门=threading.Event()#转发结束
            结束跟踪=一张['跟踪'](完成门)
            箱={'种类':None,'答案':None,'错误':None}#瀑布的结果
            门闩=threading.Event()#有结果了
            锁=threading.Lock()#只收第一个
            已结算=False#通道只结算一次
            def 结算(种类:str,答案:object=None,错误:object=None)->bool:
                '结算一次，并让卡片拆掉这条瀑布'
                nonlocal 已结算
                with 锁:
                    if 已结算:
                        return False
                    已结算=True
                    箱['种类']=种类
                    箱['答案']=答案
                    箱['错误']=错误
                一张['待答'].拆下瀑布(通道)
                门闩.set()
                return True
            def 解决(答案:object):
                '用户答完'
                结算('答案',答案=答案)
            def 拒绝(种类:object):
                '把这次拒绝映成宿主认得的线路错误'
                结算('错误',错误=提问拒绝(种类))
            def 委托():
                '交给瀑布下一环'
                结算('委托')
            通道=瀑布通道(截止=None,解决=解决,拒绝=拒绝,委托=委托)
            一张['待答'].接上瀑布(通道)
            try:
                门闩.wait()
                if 箱['种类']=='委托':
                    return 下一()
                if 箱['错误'] is not None:
                    raise 箱['错误']
                return 箱['答案']
            finally:
                if 调用标识 is None:
                    一张['移除']()
                完成门.set()
                结束跟踪()
        上下文.监听('user-questions/request',监听)

default=用户提问界面插件
