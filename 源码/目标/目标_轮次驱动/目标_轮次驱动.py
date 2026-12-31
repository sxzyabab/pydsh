'同会话目标轮次驱动：经智能体、会话和目标服务自动续跑'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading,json
lazy from ...依赖.cordis import 纤程状态
lazy from ...内核.智能体 import 下一步
lazy from ...模型后端.llm import 消息工具
lazy from . import 提示
lazy from ..目标 import 目标引用,目标阻塞原因
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...内核.作用域 import 作用域载体
    from ..目标 import 目标视图

class 轮次预订:
    '一次已排队、尚未被日志接纳的自动轮次。只活在本进程'
    def __init__(自身,目标:目标视图,轮次:int,消息:dict,内容:list):
        自身.目标标识=目标.标识
        自身.修订=目标.修订
        自身.轮次=轮次
        自身.消息标识=消息['id']
        自身.内容=内容
        自身.阶段='queued'
        自身.已取消=False
        自身.已过期=False

class 续跑状态:
    '一个在线智能体生命周期上的驱动状态'
    def __init__(自身,智能体:object):
        自身.智能体=智能体
        自身.预订=None
        自身.有竞争=False
        自身.需要检查点=False
        自身.已请求=False
        自身.驱动线程=None
        自身.正在停止=False

class 目标轮次工具:
    '判断目标轮次消息来源，并把抛出值收成日志文本'

    @staticmethod
    def 是否目标轮次来源(来源:dict)->bool:
        '来源是否为自动发出的正数目标轮次'
        return 来源['kind']=='goal' and 来源['round']>0

    @staticmethod
    def 同一轮次(来源:dict,预订:轮次预订)->bool:
        '消息来源是否就是这份预订'
        return 来源['goalId']==预订.目标标识 and 来源['revision']==预订.修订 and 来源['round']==预订.轮次

    @staticmethod
    def 同一排队(内容:object,来源:dict,预订:轮次预订)->bool:
        '排队中的消息是否整份等于预订，避免把后来改过的提示当成自己的'
        return 目标轮次工具.是否目标轮次来源(来源) and 目标轮次工具.同一轮次(来源,预订) and 内容==预订.内容

    @staticmethod
    def 渲染抛出(抛出值:object)->str:
        '日志里只留可读文本，不带路径'
        return str(抛出值)


class 目标_轮次驱动插件:
    '安装自动续跑。每个智能体最多一条串行驱动线程'
    依赖=['agents','goals','sessions']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        状态表={}

        def 状态于(智能体:object)->续跑状态:
            '用 id 当键，再用 is 确认是同一个对象'
            键=id(智能体)
            表中的状态=状态表.get(键)
            if 表中的状态 is not None and 表中的状态.智能体 is 智能体:
                return 表中的状态
            状态=续跑状态(智能体)
            状态表[键]=状态
            return 状态

        def 当前目标(状态:续跑状态)->目标视图|None:
            '不活的智能体没有当前目标。goals.获取 会断言实例身份'
            if 上下文.agents.获取(状态.智能体.id) is not 状态.智能体:
                return None
            return 上下文.goals.获取(状态.智能体)

        def 可以驱动(状态:续跑状态)->bool:
            return (上下文.纤程.状态==纤程状态.已激活
                and not 状态.正在停止
                and 上下文.agents.获取(状态.智能体.id) is 状态.智能体
                and 状态.智能体.状态=='idle'
                and not 状态.有竞争)

        def 检查点后可以(状态:续跑状态)->bool:
            return 可以驱动(状态) and not 状态.需要检查点

        def 解除武装(状态:续跑状态):
            '去掉自动续跑权限。失败只记日志，避免拆除路径再抛'
            try:
                目标=当前目标(状态)
                if 目标 is not None and 目标.武装.线上值=='armed':
                    上下文.goals.解除武装(状态.智能体)
            except Exception as 错误:
                上下文.日志.警告(f'goal-round-driver：无法解除智能体 "{状态.智能体.id}" 的武装：{目标轮次工具.渲染抛出(错误)}')

        def 已在收件箱(智能体:object,消息:dict)->bool:
            for 候选 in 智能体.inbox.下一步队列:
                if 候选['id']==消息['id']:
                    return True
            for 候选 in 智能体.inbox.下一轮队列:
                if 候选['id']==消息['id']:
                    return True
            return False

        def 恢复其它已领取(智能体:object,消息列表:list,消息身份:object):
            '丢掉本轮时，把同批里其它已领取消息放回下一步，轮次零的提示不留'
            保留=[]
            for 消息 in 消息列表:
                if 消息['id']==消息身份:
                    continue
                来源=消息['source']
                if 来源['kind']=='goal' and 来源['round']==0:
                    continue
                保留.append(消息)
            for 消息 in reversed(保留):
                if 已在收件箱(智能体,消息):
                    continue
                智能体.inbox.前置(下一步,消息)

        def 驱动(状态:续跑状态):
            '静止时先落盘已接纳的工作，再最多预订一轮'
            智能体=状态.智能体
            if not 可以驱动(状态):
                return
            #落盘失败就解除武装，这次不再预订
            if 状态.需要检查点:
                状态.需要检查点=False
                try:
                    上下文.sessions.落盘(智能体.session)
                except Exception as 错误:
                    上下文.日志.警告(f'goal-round-driver：智能体 "{智能体.id}" 的耐久检查点失败：{目标轮次工具.渲染抛出(错误)}')
                    解除武装(状态)
                    return
                if not 检查点后可以(状态):
                    return
            #收件箱里已有预订时，只要求检查点后再看一眼
            尝试=状态.预订
            if 尝试 is not None:
                状态.预订=None
                状态.需要检查点=True
                状态.已请求=True
                return
            #不是活跃且已武装的目标，就不排队
            目标=当前目标(状态)
            if 目标 is None or 目标.阶段.线上值!='active' or 目标.武装.线上值!='armed':
                return
            #轮次用尽就阻塞，不再排队
            if 目标.已接纳轮次>=目标.轮次上限:
                上下文.goals.阻塞(智能体,目标引用(目标.标识,目标.修订),目标阻塞原因(
                    'round-limit',f'目标已达到配置的 {目标.轮次上限} 轮上限。',
                ))
                return
            #排下一轮；排不进且目标还在，就记 queue-failed
            轮次=目标.已接纳轮次+1
            正文=(
                '<goal_round>\n'
                f'目标：{json.dumps(目标.陈述,ensure_ascii=False)}\n'
                f'轮次：{轮次}/{目标.轮次上限}\n\n'
                '在同一会话中继续朝该目标工作。把当前工作区、'
                '工具结果和持久会话状态当作权威；去查看它们，不要假定'
                '先前的叙述仍然有效。做出具体进展并验证结果。在'
                '声称完成之前，收集整个目标已经达成的证据，读取当前'
                '目标，并把它标记为完成。如果仍有工作，把目标保持为活动以进入下一轮。在报告阻塞之前，遵循'
                '已配置的目标工具策略。\n'
                '</goal_round>'
            )
            内容=[{'type':'text','text':正文}]
            消息=消息工具.创建用户消息({
                'content':内容,
                'source':{'kind':'goal','goalId':目标.标识,'revision':目标.修订,'round':轮次},
            })
            预订=轮次预订(目标,轮次,消息,内容)
            状态.预订=预订
            try:
                智能体.后续(消息)
            except Exception as 错误:
                状态.预订=None
                上下文.日志.警告(f'goal-round-driver：无法为智能体 "{智能体.id}" 排队第 {轮次} 轮：{目标轮次工具.渲染抛出(错误)}')
                最新=当前目标(状态)
                仍是这份=(最新 is not None and 最新.标识==目标.标识 and 最新.修订==目标.修订
                    and 最新.阶段.线上值=='active' and 最新.武装.线上值=='armed')
                if 仍是这份:
                    上下文.goals.阻塞(智能体,目标引用(最新.标识,最新.修订),目标阻塞原因(
                        'queue-failed',f'无法排队目标轮次 {轮次}：{目标轮次工具.渲染抛出(错误)}',
                    ))

        def 请求驱动(状态:续跑状态):
            '多次触发合成一条线程。线程在跑时只把已请求置上'
            if 状态.正在停止:
                return
            状态.已请求=True
            if 状态.驱动线程 is not None:
                return
            def 在线程执行():
                #无发起方执行驱动；异常只记日志并解除武装
                try:
                    def 循环():
                        while 状态.已请求 and not 状态.正在停止:
                            状态.已请求=False
                            try:
                                驱动(状态)
                            except Exception as 错误:
                                上下文.日志.警告(f'goal-round-driver：智能体 "{状态.智能体.id}" 的驱动失败：{目标轮次工具.渲染抛出(错误)}')
                                解除武装(状态)
                    上下文.agents.无发起方(循环)
                except Exception as 错误:
                    上下文.日志.警告(f'goal-round-driver：无法启动智能体 "{状态.智能体.id}" 的驱动：{目标轮次工具.渲染抛出(错误)}')
                    解除武装(状态)
                #退出时清掉线程标记；期间又有请求就再起一条
                finally:
                    状态.驱动线程=None
                    if 状态.已请求 and not 状态.正在停止:
                        请求驱动(状态)
            状态.驱动线程=threading.Thread(target=在线程执行, daemon=True)
            状态.驱动线程.start()

        def 安装()->可调用:
            '挂上续跑监听，停止时再跑返回的清理'
            #出错就解除武装，拆除时按对象身份删掉状态
            def 智能体错误(派发对象:作用域载体,载荷:dict,*位置参数:object):
                解除武装(状态于(载荷['agent']))
            上下文.监听('agent/error',智能体错误)

            def 智能体已拆除(派发对象:作用域载体,载荷:dict,*位置参数:object):
                状态表.pop(id(载荷['agent']),None)
            上下文.监听('agent/disposed',智能体已拆除)

            def 智能体已创建(派发对象:作用域载体,载荷:dict,*位置参数:object):
                '新生命周期不继承预订、竞争标记和检查点'
                状态=状态于(载荷['agent'])
                状态.预订=None
                状态.有竞争=False
                状态.需要检查点=False
            上下文.监听('agent/created',智能体已创建)

            def 智能体状态(派发对象:作用域载体,载荷:dict,*位置参数:object):
                '回到空闲时作废未进日志的预订；仍打在当前修订上就暂停'
                智能体=载荷['agent']
                状态=状态于(智能体)
                if 载荷['status']!='idle':
                    return
                #queued、claimed 或已取消，且仍打在这份活跃修订上
                状态.有竞争=False
                尝试=状态.预订
                目标=当前目标(状态)
                打到本修订=(尝试 is not None
                    and (尝试.阶段=='queued' or 尝试.阶段=='claimed' or 尝试.已取消)
                    and 目标 is not None and 目标.阶段.线上值=='active' and 目标.武装.线上值=='armed'
                    and 尝试.目标标识==目标.标识 and 尝试.修订==目标.修订)
                if 打到本修订 or (尝试 is not None and 尝试.阶段=='queued'):
                    状态.预订=None
                    try:
                        if 尝试.阶段=='queued':
                            智能体.inbox.移除(尝试.消息标识)
                        if 打到本修订:
                            上下文.goals.暂停(智能体,目标引用(目标.标识,目标.修订))
                    except Exception as 错误:
                        上下文.日志.警告(f'goal-round-driver：无法结算智能体 "{智能体.id}" 已取消的目标轮次：{目标轮次工具.渲染抛出(错误)}')
                        解除武装(状态)
                请求驱动(状态)
            上下文.监听('agent/status',智能体状态)

            def 目标已变更(派发对象:作用域载体,载荷:dict,*位置参数:object):
                '变更之后要求先落盘，再触发一次驱动'
                智能体=载荷['agent']
                变更=载荷['change']
                状态=状态于(智能体)
                状态.需要检查点=True
                请求驱动(状态)
            上下文.监听('goal/changed',目标已变更)

            def 收件箱插入(派发对象:作用域载体,载荷:dict,*位置参数:object):
                '别的消息进了下一轮队列时，排队中的预订作废'
                智能体=载荷['agent']
                消息=载荷['message']
                在下一轮=False
                for 候选 in 智能体.inbox.下一轮队列:
                    if 候选['id']==消息['id']:
                        在下一轮=True
                        break
                if not 在下一轮:
                    return
                状态=状态于(智能体)
                尝试=状态.预订
                if 尝试 is not None and 目标轮次工具.同一排队(消息['content'],消息['source'],尝试):
                    return
                状态.有竞争=True
                if 尝试 is not None and 尝试.阶段=='queued':
                    尝试.已过期=True
            上下文.监听('agent/inbox/inserted',收件箱插入)

            #领取把阶段标成 claimed，丢弃标成已取消
            def 收件箱领取(派发对象:作用域载体,载荷:dict,*位置参数:object):
                状态=状态于(载荷['agent'])
                消息=载荷['message']
                尝试=状态.预订
                if 尝试 is not None and 目标轮次工具.同一排队(消息['content'],消息['source'],尝试):
                    尝试.阶段='claimed'
            上下文.监听('agent/inbox/claimed',收件箱领取)

            def 收件箱丢弃(派发对象:作用域载体,载荷:dict,*位置参数:object):
                状态=状态于(载荷['agent'])
                消息=载荷['message']
                尝试=状态.预订
                if 尝试 is not None and 目标轮次工具.同一排队(消息['content'],消息['source'],尝试):
                    尝试.已取消=True
            上下文.监听('agent/inbox/discarded',收件箱丢弃)

            def 会话事件(派发对象:作用域载体,会话:会话,事件:会话事件):
                '只改仍挂在这份会话上的预订'
                智能体=上下文.agents.获取(会话.id)
                if 智能体 is None or 智能体.session is not 会话:
                    return
                状态=状态于(智能体)
                类型=事件.类型
                #user/message 命中预订标识时标成 admitted
                if 类型=='user/message':
                    if 状态.预订 is not None and 事件.数据['id']==状态.预订.消息标识:
                        状态.预订.阶段='admitted'
                    return
                if 类型!='turn/end':
                    return
                原因=事件.数据['reason']
                #输出被 max-tokens 截断时解除武装
                if 原因['kind']=='max-tokens':
                    解除武装(状态)
                    return
            上下文.监听('session/event',会话事件)

            def 预订仍有效(状态:续跑状态,内容:object,来源:dict)->bool:
                尝试=状态.预订
                目标=当前目标(状态)
                return (上下文.纤程.状态==纤程状态.已激活
                    and not 状态.正在停止 and 尝试 is not None and 尝试.阶段=='claimed'
                    and not 尝试.已过期 and 目标轮次工具.同一排队(内容,来源,尝试)
                    and 目标 is not None and 目标.标识==来源['goalId'] and 目标.修订==来源['revision']
                    and 目标.阶段.线上值=='active' and 目标.武装.线上值=='armed'
                    and 来源['round']==目标.已接纳轮次+1)

            def 预步骤(派发对象:作用域载体,载荷:dict,下一:可调用)->dict:
                '进入步骤前核对已领取的目标轮次'
                智能体=载荷['agent']
                消息列表=载荷['messages']
                #一批里只认第一条目标轮次来源
                提交=None
                for 消息 in 消息列表:
                    if 目标轮次工具.是否目标轮次来源(消息['source']):
                        提交=消息
                        break
                if 提交 is None:
                    return 下一()
                内容=提交['content']
                来源=提交['source']
                状态=状态于(智能体)
                #预订对不上就把同批其它消息放回，并拒绝这一步
                有效=False
                try:
                    有效=预订仍有效(状态,内容,来源)
                except Exception as 错误:
                    上下文.日志.警告(f'goal-round-driver：智能体 "{智能体.id}" 的预步骤检查失败：{目标轮次工具.渲染抛出(错误)}')
                    解除武装(状态)
                if not 有效:
                    尝试=状态.预订
                    if 尝试 is not None and 目标轮次工具.同一轮次(来源,尝试):
                        尝试.已过期=True
                        状态.预订=None
                    恢复其它已领取(智能体,消息列表,提交['id'])
                    请求驱动(状态)
                    return {'kind':'reject'}
                #下游拒绝时，目标还在就记 prompt-rejected
                try:
                    决定=下一()
                except Exception as 错误:
                    状态.预订=None
                    请求驱动(状态)
                    raise 错误
                if 决定['kind']=='reject':
                    状态.预订=None
                    目标=当前目标(状态)
                    仍是这份=(目标 is not None and 目标.标识==来源['goalId'] and 目标.修订==来源['revision']
                        and 目标.阶段.线上值=='active' and 目标.武装.线上值=='armed')
                    if 仍是这份:
                        上下文.goals.阻塞(智能体,目标引用(目标.标识,目标.修订),目标阻塞原因(
                            'prompt-rejected','目标轮次在进入步骤前被拒绝。',
                        ))
                    return 决定
                #下游返回后再核对一次，过期了同样打回
                try:
                    有效=预订仍有效(状态,内容,来源)
                except Exception as 错误:
                    上下文.日志.警告(f'goal-round-driver：智能体 "{智能体.id}" 的决定后检查失败：{目标轮次工具.渲染抛出(错误)}')
                    解除武装(状态)
                    有效=False
                if not 有效:
                    状态.预订=None
                    恢复其它已领取(智能体,决定['messages'],提交['id'])
                    请求驱动(状态)
                    return {'kind':'reject'}
                #通过后这条用户消息开启新的请求串
                下一决定=dict(决定)
                下一决定['startsRequestSeries']=True
                return 下一决定
            上下文.监听('agent/pre-step',预步骤)

            #安装时已经在线的智能体先解除武装
            for 智能体 in 上下文.agents.列出():
                解除武装(状态于(智能体))

            def 拆除():
                '停止后续驱动并解除武装，等空闲后再并上线程'
                #先标停止，并收集还要等的智能体和线程
                智能体待等=[]
                线程待等=[]
                for 状态 in list(状态表.values()):
                    状态.正在停止=True
                    解除武装(状态)
                    尝试=状态.预订
                    if 尝试 is not None:
                        尝试.已过期=True
                    if 状态.智能体.状态=='running':
                        智能体待等.append(状态.智能体)
                    if 状态.驱动线程 is not None:
                        线程待等.append(状态.驱动线程)
                #等智能体空闲，再等驱动线程结束
                for 智能体 in 智能体待等:
                    智能体.等到空闲()
                for 线程 in 线程待等:
                    线程.join()
                状态表.clear()
            return 拆除

        上下文.副作用(安装,'目标轮次驱动的生命周期')

__all__=['目标_轮次驱动插件','提示']

default=目标_轮次驱动插件
