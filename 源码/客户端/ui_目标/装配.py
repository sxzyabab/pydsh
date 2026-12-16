'浏览器里的目标条、命令输入气泡和命令引用'
from ...目标.目标 import 目标错误 as 目标域错误
from .异常 import 抛出会话不可用,目标错误
from . import (
    命令输入,
    命令输入视图,
    命令引用,
    槽位,
    用户文本规则,
    目标条,
)

__all__=[
    '槽位','命令输入','用户文本规则','命令引用','命令输入视图','目标条',
    '目标界面插件',
]

class 目标界面插件:
    '登记命令引用、命令输入气泡和目标坞'
    依赖=['slots','sessions','goals','agents','uiConversation']#槽位、会话、目标、智能体、对话

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.uiConversation.events.register(命令输入.目标命令输入定义)#命令输入节点
        上下文.uiConversation.userText.register(用户文本规则.目标命令引用规则)#命令原文

        def 登记命令引用():
            'conversation.user.text.node 的 command 条目'
            return 上下文.slots.register({#等文本节点槽
                'name':'conversation.user.text.node',#槽名
                'key':'command',#命令
                'priority':100,#优先级
            },命令引用.命令引用)#引用框

        上下文.slots.inject('conversation.user.text.node',登记命令引用)#命令引用框

        def 登记命令输入():
            'conversation.chat.node 的 command-input 条目'
            return 上下文.slots.register({#等聊天节点槽
                'name':'conversation.chat.node',#槽名
                'key':'command-input',#命令输入
            },命令输入视图.命令输入视图)#气泡

        上下文.slots.inject('conversation.chat.node',登记命令输入)#气泡
        会话服务=上下文.sessions#会话服务
        无当前目标={#没有 CAS 时的本地失败
            'ok':False,#失败
            'error':{'code':'no-current-goal','message':'没有可修改的当前目标'},#码和说明
        }#失败结束

        def 引用于(会话标识):
            '调用动词时读投影上的当前引用'
            当前绑定=会话服务.binding(会话标识)#此刻绑定
            if 当前绑定 is None:#没有绑定
                return None#无可改
            投影=当前绑定.session.projections.面('goal').取快照()#goal 投影
            if 投影 == None:#没有目标
                return None#无可改
            目标=投影['goal']#持久目标
            return {'id':目标['id'],'revision':目标['revision']}#CAS

        def 登记坞():
            'conversation.input.dock 的 goal 条目'
            def 注入坞(会话标识,*位置参数):
                '这一会话的激活源和四个变更动词'
                绑定=会话服务.binding(会话标识)#登记时的绑定
                if 绑定 is None:#不可用
                    抛出会话不可用(会话标识)#两处共用
                会话=绑定.session#会话面
                投影面=会话.projections.面('goal')#投影面

                def 读目标():
                    '等初始历史打开后再读实时目标'
                    def 打开后读(引用):
                        '没打开就抛打开错误，否则读目标'
                        状态=引用.binding.session.读快照()#会话快照
                        if 状态.打开状态!='open':#还没打开
                            打开错误=状态.打开错误#打开失败
                            if 打开错误 is None:#没有现成错误
                                raise 目标错误(
                                    'session "'+str(会话标识)+'" is not open')#未打开
                            raise 打开错误#原错误
                        智能体=上下文.agents.获取(会话标识)#在线智能体
                        if 智能体 is None:#没有
                            raise 目标错误(
                                'session "'+str(会话标识)+'" has no agent')#不可读
                        return {'ok':True,'value':上下文.goals.获取(智能体)}#实时目标

                    return 会话服务.using(
                        会话标识,{'source':'goalActivation'},打开后读)#持有到读完

                def 活跃引用(投影):
                    '只有 active 才拿得到引用'
                    if 投影 == None:#没有投影
                        return None#非活跃
                    目标=投影['goal']#持久目标
                    if 目标['phase']!='active':#非活跃
                        return None#非活跃
                    return 目标#整份当引用

                class 目标激活源:
                    '这一会话的激活快照。四类事件一到就重算并广播'
                    def __init__(自身):
                        '先订上变化，再算第一份'
                        自身.快照={}#当前激活快照
                        投影面.订(自身.重算)#投影作废
                        会话.订(自身.重算)#会话快照作废
                        上下文.监听('session/view-invalidated',自身.视图作废)
                        上下文.监听('goal/activation-changed',自身.激活变化)
                        上下文.监听('connection/reset',自身.重算)
                        自身.重算()#立刻对齐

                    def 读快照(自身):
                        '当前激活快照。同一对象直到下一次发布'
                        return 自身.快照

                    def 订(自身,监听):
                        '这一会话的激活变了就通知'
                        def 变化(标识):
                            '别份会话的广播直接丢掉'
                            if 标识==会话标识:
                                监听()
                        return 上下文.监听('goal/activation',变化)

                    def 视图作废(自身,标识):
                        '这一会话的界面快照作废后重算'
                        if 标识==会话标识:
                            自身.重算()

                    def 激活变化(自身,事件):
                        '这一会话的激活边变化后重算'
                        if 事件['sessionId']==会话标识:
                            自身.重算()

                    def 重算(自身):
                        '按当前投影与实时目标重算快照，变了才广播'
                        if 会话服务.binding(会话标识) is not 绑定:#绑定已换
                            return#这一份已经过期
                        引用=活跃引用(投影面.取快照())#当前活跃引用
                        if 引用 is None:#不再活跃
                            下一份={}
                        else:#仍活跃
                            结果=读目标()#同步读
                            目标=结果['value']#实时目标
                            if 目标 is None:#实时目标还没到
                                下一份={'id':引用['id'],'revision':引用['revision']}
                            else:#带上武装
                                下一份={
                                    'id':目标['id'],
                                    'revision':目标['revision'],
                                    'activation':目标['activation'],
                                }
                        if 下一份==自身.快照:#同值
                            return
                        自身.快照=下一份#换上
                        上下文.广播('goal/activation',会话标识)#通知条

                激活源=目标激活源()#这一会话的激活快照

                def 改目标(方法,引用,请求=None):
                    '在线智能体上改当前目标'
                    智能体=上下文.agents.获取(会话标识)#在线智能体
                    if 智能体 is None:#没有
                        return {'ok':False,'error':{
                            'code':'no-live-agent','message':'没有在线智能体'}}#失败
                    try:
                        if 请求 is None:#无请求体
                            值=方法(智能体,引用)#调用
                        else:#带请求
                            值=方法(智能体,引用,请求)#调用
                    except 目标域错误 as 错误:#目标域拒绝带稳定码
                        return {'ok':False,'error':{
                            'code':错误.code,'message':错误.message}}#失败
                    except Exception as 错误:#其它失败只有消息
                        return {'ok':False,'error':{
                            'code':None,'message':str(错误)}}#失败
                    return {'ok':True,'value':值}#成功

                def 编辑(陈述):
                    '按当前引用替换陈述'
                    引用=引用于(会话标识)#CAS
                    if 引用 is None:#没有目标
                        return 无当前目标#本地失败
                    return 改目标(上下文.goals.编辑,引用,{'objective':陈述})#编辑

                def 暂停():
                    '暂停活跃目标'
                    引用=引用于(会话标识)#CAS
                    if 引用 is None:#没有目标
                        return 无当前目标#本地失败
                    return 改目标(上下文.goals.暂停,引用)#暂停

                def 恢复():
                    '恢复暂停的目标'
                    引用=引用于(会话标识)#CAS
                    if 引用 is None:#没有目标
                        return 无当前目标#本地失败
                    return 改目标(上下文.goals.恢复,引用)#恢复

                def 清除():
                    '清除当前目标'
                    引用=引用于(会话标识)#CAS
                    if 引用 is None:#没有目标
                        return 无当前目标#本地失败
                    return 改目标(上下文.goals.清除,引用)#清除

                return {#注入面
                    '目标投影':投影面,#目标投影
                    '目标激活':激活源,#目标激活
                    'onEdit':编辑,#编辑
                    'onPause':暂停,#暂停
                    'onResume':恢复,#恢复
                    'onClear':清除,#清除
                }#注入结束

            return 上下文.slots.register({#等输入坞
                'name':'conversation.input.dock',#槽名
                'id':'goal',#条目
                'order':10,#顺序
                'inject':注入坞,#按会话注入
            },目标条.目标坞)#目标坞

        上下文.slots.inject('conversation.input.dock',登记坞)#坞

default=目标界面插件
