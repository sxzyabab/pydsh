'浏览器里的目标条、命令输入气泡和命令引用'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...目标.目标 import 目标错误 as 目标域错误,目标引用,目标视图
lazy from .异常 import 目标错误
lazy from . import (
    命令输入,
    命令输入视图,
    命令引用,
    用户文本规则,
    目标条,
)
lazy from .目标条 import (
    目标激活边,
    目标变更成功,
    目标变更失败,
    目标变更结局,
    目标武装,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['目标界面插件']

目标投影面键='goal'#这一包认的投影键，与目标域登记的一致


class 目标激活源:
    '这一会话的激活快照。投影、会话快照、激活边与连接重置任一变就重算并广播'
    def __init__(自身,上下文:上下文,会话服务:object,会话标识:object,绑定:object,投影面:object,读目标:可调用):
        '先订上变化，再算第一份'
        自身.上下文=上下文
        自身.会话服务=会话服务
        自身.会话标识=会话标识
        自身.绑定=绑定#登记时的绑定，换过就是这一份已过期
        自身.投影面=投影面
        自身.读目标=读目标
        自身.快照=目标激活边.空()
        投影面.订(自身.重算)#投影作废
        绑定.session.订(自身.重算)#会话快照作废
        上下文.监听('session/view-invalidated',自身.视图作废)
        上下文.监听('goal/activation-changed',自身.激活变化)
        上下文.监听('connection/reset',自身.重算)
        自身.重算()#立刻对齐

    def 读快照(自身)->目标激活边:
        '当前激活边。同一对象直到下一次发布'
        return 自身.快照

    def 视图作废(自身,标识:object):
        '这一会话的界面快照作废后重算'
        if 标识==自身.会话标识:
            自身.重算()

    def 激活变化(自身,事件:dict):
        '这一会话的激活边变化后重算'
        if 事件['sessionId']==自身.会话标识:
            自身.重算()

    def 重算(自身):
        '按当前投影与实时目标重算快照，变了才广播'
        if 自身.会话服务.binding(自身.会话标识) is not 自身.绑定:#绑定已换
            return#这一份已经过期
        引用=自身.活跃引用(自身.投影面.取快照())#当前活跃引用
        if 引用 is None:#不再活跃
            下一份=目标激活边.空()
        else:#仍活跃
            实时=自身.读目标()#同步读
            if 实时 is None:#实时目标还没到
                下一份=目标激活边(标识=引用['id'],修订=引用['revision'])
            else:#带上武装
                下一份=目标激活边(
                    标识=实时.标识,
                    修订=实时.修订,
                    武装=目标武装.从线上(实时.武装.线上值),
                )
        if 下一份==自身.快照:#同值
            return
        自身.快照=下一份#换上
        自身.上下文.广播('goal/activation',自身.会话标识)#通知条

    @staticmethod
    def 活跃引用(投影:object)->dict|None:
        '只有 active 才拿得到引用'
        if 投影 == None:#没有投影
            return None#非活跃
        目标=投影['goal']#持久目标
        if 目标['phase']!='active':#非活跃
            return None#非活跃
        return 目标#整份当引用


class 目标变更动作:
    '这一会话的四个目标变更动词。每次都按当前投影取比较交换引用'
    def __init__(自身,上下文:上下文,会话服务:object,会话标识:object):
        '记下改目标要用的两样'
        自身.上下文=上下文
        自身.会话服务=会话服务
        自身.会话标识=会话标识

    def 编辑(自身,陈述:str)->目标变更结局:
        '按当前引用替换陈述'
        引用=自身.当前引用()
        if 引用 is None:#没有目标
            return 自身.无当前目标()
        return 自身.改目标(自身.上下文.goals.编辑,引用,陈述)

    def 暂停(自身)->目标变更结局:
        '暂停活跃目标'
        引用=自身.当前引用()
        if 引用 is None:#没有目标
            return 自身.无当前目标()
        return 自身.改目标(自身.上下文.goals.暂停,引用)

    def 恢复(自身)->目标变更结局:
        '恢复暂停的目标'
        引用=自身.当前引用()
        if 引用 is None:#没有目标
            return 自身.无当前目标()
        return 自身.改目标(自身.上下文.goals.恢复,引用)

    def 清除(自身)->目标变更结局:
        '清除当前目标'
        引用=自身.当前引用()
        if 引用 is None:#没有目标
            return 自身.无当前目标()
        return 自身.改目标(自身.上下文.goals.清除,引用)

    def 当前引用(自身)->目标引用|None:
        '调用动词时读投影上的当前引用'
        绑定=自身.会话服务.binding(自身.会话标识)
        if 绑定 is None:#没有绑定
            return None#无可改
        投影=绑定.session.projections.面(目标投影面键).取快照()
        if 投影 == None:#没有目标
            return None#无可改
        目标=投影['goal']#持久目标
        return 目标引用(目标['id'],目标['revision'])#比较交换引用

    @staticmethod
    def 无当前目标()->目标变更失败:
        '没有比较交换引用时的本地失败，不走线协议'
        return 目标变更失败(码='no-current-goal',说明='没有可修改的当前目标')

    def 改目标(自身,方法:可调用,引用:目标引用,请求:object=None)->目标变更结局:
        '在线智能体上改当前目标，把域错误收成变更结局。成功值由投影自己带来，这里不读'
        智能体=自身.上下文.agents.获取(自身.会话标识)
        if 智能体 is None:#没有在线智能体
            return 目标变更失败(码='no-live-agent',说明='没有在线智能体')
        try:
            if 请求 is None:#无请求体
                方法(智能体,引用)
            else:#带陈述
                方法(智能体,引用,请求)
        except 目标域错误 as 错误:#目标域拒绝带稳定码
            return 目标变更失败(码=错误.code,说明=错误.message)
        except Exception as 错误:#其它失败只有消息
            return 目标变更失败(码=None,说明=str(错误))
        return 目标变更成功()


class 目标界面插件:
    '登记命令引用、命令输入气泡和目标坞'
    依赖=['slots','sessions','goals','agents','uiConversation']#槽位、会话、目标、智能体、对话

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '把命令节点、命令引用与目标坞挂到对话的槽上'
        上下文=自身.上下文
        上下文.uiConversation.events.register(命令输入.目标命令输入定义)#命令输入节点
        上下文.uiConversation.userText.register(用户文本规则.目标命令引用规则)#命令原文
        上下文.slots.inject('conversation.user.text.node',自身.登记命令引用)#命令引用框
        上下文.slots.inject('conversation.chat.node',自身.登记命令输入)#气泡
        上下文.slots.inject('conversation.input.dock',自身.登记坞)#坞

    def 登记命令引用(自身)->object:
        'conversation.user.text.node 的 command 条目'
        return 自身.上下文.slots.register({
            'name':'conversation.user.text.node',#槽名
            'key':'command',#命令
            'priority':100,#优先级
        },命令引用.命令引用)

    def 登记命令输入(自身)->object:
        'conversation.chat.node 的 command-input 条目'
        return 自身.上下文.slots.register({
            'name':'conversation.chat.node',#槽名
            'key':'command-input',#命令输入
        },命令输入视图.命令输入视图)

    def 登记坞(自身)->object:
        'conversation.input.dock 的 goal 条目'
        return 自身.上下文.slots.register({
            'name':'conversation.input.dock',#槽名
            'id':'goal',#条目
            'order':10,#顺序
            'inject':自身.注入坞,#按会话注入
        },目标条.目标坞)

    def 注入坞(自身,会话标识:object,*位置参数:object)->dict:
        '这一会话的激活源和四个变更动词。绑定不在时抛会话不可用'
        上下文=自身.上下文
        会话服务=上下文.sessions
        绑定=会话服务.binding(会话标识)
        if 绑定 is None:#不可用
            目标错误.抛出会话不可用(会话标识)
        投影面=绑定.session.projections.面(目标投影面键)
        读目标=自身.造读目标(会话标识,绑定)
        激活源=目标激活源(上下文,会话服务,会话标识,绑定,投影面,读目标)
        动作=目标变更动作(上下文,会话服务,会话标识)
        return {#注入面。键名是槽位契约
            '目标投影':投影面,
            '目标激活':激活源,
            'onEdit':动作.编辑,
            'onPause':动作.暂停,
            'onResume':动作.恢复,
            'onClear':动作.清除,
        }

    def 造读目标(自身,会话标识:object,绑定:object)->可调用:
        '等初始历史打开后再读实时目标。绑定换过或没打开就抛'
        上下文=自身.上下文
        会话服务=上下文.sessions

        def 读目标()->目标视图|None:
            '同步读一次实时目标。没打开或没有在线智能体都抛'
            if 会话服务.binding(会话标识) is not 绑定:#这一份已经过期
                目标错误.抛出会话不可用(会话标识)

            def 打开后读(引用:object)->目标视图|None:
                '没打开就抛打开错误，否则读目标'
                状态=引用.binding.session.读快照()#会话快照
                if 状态.打开状态!='open':#还没打开
                    打开错误=状态.打开错误#打开失败
                    if 打开错误 is None:#没有现成错误
                        raise 目标错误(f'会话 "{会话标识}" 还没有打开')#未打开
                    raise 打开错误#原错误
                智能体=上下文.agents.获取(会话标识)#在线智能体
                if 智能体 is None:#没有
                    raise 目标错误(f'会话 "{会话标识}" 没有在线智能体')#不可读
                return 上下文.goals.获取(智能体)#实时目标

            return 会话服务.using(会话标识,{'source':'goalActivation'},打开后读)

        return 读目标


default=目标界面插件
