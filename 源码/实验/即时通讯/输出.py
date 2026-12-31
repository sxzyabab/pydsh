'输出渲染器登记表：按会话 spec.output 指定的渲染器驱动每一轮 im/activity；把已准入聊天里的按钮、下拉与勾选重新发成 im/button、im/select 与 im/check'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .发送 import 发送器
lazy from ...工具.线程调度 import 线程调度器,线程调度错误
lazy from .异常 import 即时通讯配置错误
lazy from .协议 import 键工具
lazy from .接收 import 准入工具

__all__=['输出登记表','输入面','无输出','最大反应事件数']

无输出='none'
最大反应事件数=1000


class 输入面:
    '一轮渲染与一次交互要读的宿主切片：聊天、来源与历史'

    def __init__(自身,聊天:可调用,来源:可调用,历史:object):
        '逐个记下，调用处直接用成员'
        自身.聊天=聊天
        自身.来源=来源
        自身.历史=历史


class 输出登记表:
    '渲染器登记表：按活动驱动一轮输出，并重发交互'

    def __init__(自身,上下文:上下文,输入:输入面,发送:发送器):
        '输入是宿主切片；发送是出站发送器'
        自身.上下文=上下文
        自身.输入=输入
        自身.发送=发送
        自身.锁=threading.RLock()
        自身.渲染器表={}
        自身.开着的轮次={}
        自身.链={}
        自身.见过的反应=set()

    def 启动(自身):
        '订阅活动、交互与反应事件；监听随上下文拆除'
        自身.上下文.监听('im/activity',自身.活动)

        def 按钮到(会话:dict):
            自身.守('按钮点击',自身.按钮体之(会话))

        def 选择到(会话:dict):
            自身.守('下拉选择',自身.选择体之(会话))

        def 勾选到(会话:dict):
            自身.守('勾选切换',自身.勾选体之(会话))

        def 反应加(会话:dict):
            自身.守('反应',自身.反应体之(会话,'added'))

        def 反应减(会话:dict):
            自身.守('反应',自身.反应体之(会话,'removed'))

        自身.上下文.监听('interaction/button',按钮到)
        自身.上下文.监听('interaction/select',选择到)
        自身.上下文.监听('interaction/check',勾选到)
        自身.上下文.监听('reaction-added',反应加)
        自身.上下文.监听('reaction-removed',反应减)

    def 按钮体之(自身,会话:dict)->可调用:
        '按钮处理的闭包'
        def 处理():
            自身.按钮(会话)
        return 处理

    def 选择体之(自身,会话:dict)->可调用:
        '下拉处理的闭包'
        def 处理():
            自身.选择(会话)
        return 处理

    def 勾选体之(自身,会话:dict)->可调用:
        '勾选处理的闭包'
        def 处理():
            自身.勾选(会话)
        return 处理

    def 反应体之(自身,会话:dict,动作:str)->可调用:
        '反应处理的闭包'
        def 处理():
            自身.反应(会话,动作)
        return 处理

    def 守(自身,标签:str,处理:可调用):
        '跑一个同步交互处理，抛出的失败在这里记下来而不是漏进广播'
        try:
            处理()
        except Exception as 错误:
            自身.上下文.日志.警告(f'即时通讯{标签}没有被处理：{错误}')

    def 登记(自身,渲染器:dict)->可调用:
        '登记一个渲染器；id 唯一，none 保留'
        标识=渲染器['id']
        if len(标识.strip())==0 or 标识==无输出:
            raise 即时通讯配置错误(f'输出渲染器 id {标识!r} 是保留值')
        with 自身.锁:
            if 标识 in 自身.渲染器表:
                raise 即时通讯配置错误(f'输出渲染器 {标识} 已经登记')

            def 撤回():
                '摘掉这个渲染器'
                with 自身.锁:
                    if 自身.渲染器表.get(标识) is 渲染器:
                        del 自身.渲染器表[标识]
            自身.渲染器表[标识]=渲染器
        return 撤回

    def 获取(自身,标识:str)->dict|None:
        '按 id 取渲染器'
        with 自身.锁:
            return 自身.渲染器表.get(标识)

    def 按钮(自身,会话:dict):
        'interaction/button 的处理体'
        按钮=会话.get('button')
        if 按钮 is None:
            return
        交互上下文=自身.交互(按钮)
        if 交互上下文 is None:
            return
        事件={
            'id':按钮['id'],
            'chat':交互上下文['chat'],
            'user':按钮['user'],
            'bot':按钮['bot'],
            'time':按钮['time'],
            'raw':按钮,
        }
        if 按钮.get('data') is not None:
            事件['data']=按钮['data']
        if 按钮.get('values') is not None:
            事件['values']=按钮['values']
        if 交互上下文.get('message') is not None:
            事件['message']=交互上下文['message']
        if 交互上下文.get('session') is not None:
            事件['session']=交互上下文['session']
        自身.上下文.广播('im/button',事件)

    def 选择(自身,会话:dict):
        'interaction/select 的处理体'
        选择=会话.get('select')
        if 选择 is None:
            return
        交互上下文=自身.交互(选择)
        if 交互上下文 is None:
            return
        事件={
            'id':选择['id'],
            'values':选择['values'],
            'chat':交互上下文['chat'],
            'user':选择['user'],
            'bot':选择['bot'],
            'time':选择['time'],
            'raw':选择,
        }
        if 选择.get('data') is not None:
            事件['data']=选择['data']
        if 交互上下文.get('message') is not None:
            事件['message']=交互上下文['message']
        if 交互上下文.get('session') is not None:
            事件['session']=交互上下文['session']
        自身.上下文.广播('im/select',事件)

    def 勾选(自身,会话:dict):
        'interaction/check 的处理体'
        勾选=会话.get('check')
        if 勾选 is None:
            return
        交互上下文=自身.交互(勾选)
        if 交互上下文 is None:
            return
        事件={
            'id':勾选['id'],
            'checked':勾选['checked'],
            'chat':交互上下文['chat'],
            'user':勾选['user'],
            'bot':勾选['bot'],
            'time':勾选['time'],
            'raw':勾选,
        }
        if 勾选.get('data') is not None:
            事件['data']=勾选['data']
        if 交互上下文.get('message') is not None:
            事件['message']=交互上下文['message']
        if 交互上下文.get('session') is not None:
            事件['session']=交互上下文['session']
        自身.上下文.广播('im/check',事件)

    def 反应(自身,会话:dict,动作:str):
        '反应事件：消息从耐久存储里查（平台在反应事件上不给 chat_id），再走准入与去重'
        #缺表情、缺用户，或是机器人自己的工作反应，不当成外部事件
        反应=会话.get('reaction')
        if 反应 is None or not 反应.get('emoji'):
            return
        用户=反应.get('user')
        if 用户 is None or not 用户.get('id'):
            return
        if 会话['bot'].get('selfId') and 用户['id']==会话['bot']['selfId']:
            return
        #同一事件 id 只发一次，超过上限再腾位置
        事件标识=None
        if 会话.get('event') is not None and 会话['event'].get('id'):
            事件标识=会话['event']['id']
        if 事件标识 is not None:
            去重键=会话['bot']['id']+'|'+事件标识
            with 自身.锁:
                if 去重键 in 自身.见过的反应:
                    return
                if len(自身.见过的反应)>=最大反应事件数:
                    #集合按插入顺序迭代，第一个就是最旧的事件 id
                    for 最旧 in 自身.见过的反应:
                        自身.见过的反应.discard(最旧)
                        break
                自身.见过的反应.add(去重键)
        #从存储找回消息，聊天、来源或发送者不过就不发
        消息=自身.输入.历史.获取(键工具.消息键(会话['bot']['id'],反应['message']['id']))
        if 消息 is None:
            return
        如果=反应['message'].get('chat')
        if 如果 is not None and 消息['chat']['ref']['id']!=如果['id']:
            return
        聊天=自身.输入.聊天(消息['chat']['key'])
        if 聊天 is None:
            return
        来源=自身.输入.来源(聊天['source'])
        if 来源 is None:
            return
        if not 准入工具.准入聊天(来源,会话['bot']['id'],聊天['ref']):
            return
        if not 准入工具.允许发送者(来源.用户,用户['id']):
            return
        #拼好再广播 im/reaction，找得到发布会话就带上
        事件={
            'action':动作,
            'emoji':反应['emoji'],
            'chat':聊天,
            'user':用户,
            'bot':会话['bot'],
            'message':消息,
            'time':会话['timestamp'],
        }
        所有者=自身.发送.会话之(消息['key'])
        if 所有者 is not None:
            事件['session']=所有者
        if 事件标识 is not None:
            事件['id']=事件标识
        自身.上下文.广播('im/reaction',事件)

    def 交互(自身,交互:dict)->dict|None:
        '一次交互所在的已准入聊天、携带该控件的自有消息与产生它的会话'
        聊天=自身.输入.聊天(交互['bot']['id']+'|'+交互['chat']['id'])
        if 聊天 is None:
            return None
        来源=自身.输入.来源(聊天['source'])
        #准入这个聊天的规则没了（配置改动删掉了它），而它的记录还留在 im_messages 里。
        #这时必须拒绝这次交互：跳过允许名单会让旧聊天里的每个人都能按会话还持有的控件，/stop 也算
        if 来源 is None:
            return None
        #规则也可能还在、只是列表里已经没有这个聊天了，运营方就是这样收窄一条来源的。
        #下一帧入站会按当前规则重新准入，控件也得一样
        if not 准入工具.准入聊天(来源,交互['bot']['id'],交互['chat']):
            return None
        if not 准入工具.允许发送者(来源.用户,交互['user']['id']):
            return None
        候选=None
        if 交互.get('message') is not None:
            候选=自身.输入.历史.获取(键工具.消息键(交互['bot']['id'],交互['message']['id']))
        消息=None if 候选 is None or 候选['chat']['key']!=聊天['key'] else 候选
        结果={'chat':聊天}
        if 消息 is not None:
            结果['message']=消息
            所有者=自身.发送.会话之(消息['key'])
            if 所有者 is not None:
                结果['session']=所有者
        return 结果

    def 活动(自身,活动:dict,变化:str):
        '把一次活动变化排到该会话的链上，让一轮的步骤保持追踪器给出的顺序'
        会话标识=活动['session']['sessionId']
        with 自身.锁:
            上一条=自身.链.get(会话标识)
        完成=threading.Event()
        with 自身.锁:
            自身.链[会话标识]=完成

        def 跑():
            '在链上执行一次；失败只记日志'
            try:
                if 上一条 is not None:
                    上一条.wait()
                自身.应用(活动,变化)
            except Exception as 错误:
                自身.上下文.日志.警告(f'即时通讯会话 {会话标识} 的输出失败：{错误}')
            finally:
                with 自身.锁:
                    if 自身.链.get(会话标识) is 完成:
                        del 自身.链[会话标识]
                完成.set()
        try:
            线程调度器.启动线程('D4',跑,'即时通讯输出')
        except 线程调度错误 as 错误:
            完成.set()
            自身.上下文.日志.警告(f'即时通讯输出线程启动失败：{错误}')

    def 应用(自身,活动:dict,变化:str):
        '开始、更新或结束一轮的输出'
        会话标识=活动['session']['sessionId']
        with 自身.锁:
            条目=自身.开着的轮次.get(会话标识)
        if 条目 is not None and 条目['turn']!=活动['turn']:
            #上一轮没报 end（重启或崩溃）：下一轮开始之前先结掉它
            自身.关闭(条目)
            条目=None
        if 条目 is None:
            #本进程从没开始过的一轮变化，没有可驱动的东西
            if 变化!='start':
                return
            标识=活动['session'].get('output')
            if 标识 is None or 标识==无输出:
                return
            with 自身.锁:
                自身.开着的轮次[会话标识]={'turn':活动['turn'],'activity':活动,'output':自身.开始(活动,标识)}
            return
        条目['activity']=活动
        if 变化!='end':
            if 条目['output'] is not None:
                条目['output']['update'](活动,变化)
            return
        with 自身.锁:
            自身.开着的轮次.pop(会话标识,None)
        自身.关闭(条目)

    def 开始(自身,活动:dict,标识:str)->dict|None:
        '解析渲染器与家聊天并开始一轮；不合格就是 None'
        记录=活动['session']
        渲染器=自身.获取(标识)
        if 渲染器 is None:
            自身.上下文.日志.警告(f'即时通讯会话 {记录["sessionId"]} 点名了未知的输出渲染器 {标识}')
            return None
        绑定=活动['session']['bindings']
        触发器=活动.get('trigger')
        聊天=None if 触发器 is None else 触发器['chat']['key']
        目标=None
        #触发器的聊天决定这一轮往哪渲染：退回家绑定会把一个聊天的活发到另一个聊天，那个聊天的读者既没要也认不出来
        if 聊天 is not None:
            for 项 in 绑定:
                if 项['chat']==聊天 and 项['writable']:
                    目标=项
                    break
        else:
            for 项 in 绑定:
                if 项.get('home') is True and 项['writable']:
                    目标=项
                    break
        if 目标 is None:
            return None
        try:
            return 渲染器['begin'](活动,自身.输出通道(活动,目标))
        except Exception as 错误:
            自身.上下文.日志.警告(f'即时通讯输出 {标识} 无法为会话 {记录["sessionId"]} 开始：{错误}')
            return None

    def 关闭(自身,条目:dict):
        '结束一轮的渲染器输出；失败的渲染器不打断这个会话的其它轮'
        会话标识=条目['activity']['session']['sessionId']
        if 条目['output'] is None:
            自身.上下文.日志.警告(
                f'即时通讯会话 {会话标识} 的第 {条目["turn"]} 轮没有渲染器；什么都没发')
            return
        try:
            条目['output']['end'](条目['activity'])
        except Exception as 错误:
            自身.上下文.日志.警告(
                f'即时通讯输出渲染器无法结束 {会话标识} 的第 {条目["turn"]} 轮：{错误}')

    def 输出通道(自身,活动:dict,目标:dict)->dict:
        '每轮的出口：归属到会话；只有触发器属于目标聊天且仍在 im_messages 里时才引用它'
        聊天=目标['chat']

        def 发送选项()->dict:
            '引用触发器的那套选项'
            触发器=活动.get('trigger')
            引用=None
            线程=None
            if 触发器 is not None and 触发器['chat']['key']==聊天:
                if 自身.输入.历史.获取(触发器['key']) is not None:
                    引用=触发器['key']
                if 触发器.get('thread') is not None:
                    线程=触发器['thread']['id']
            if 线程 is None:
                线程=目标.get('thread')
            选项={'session':活动['session']['sessionId']}
            if 引用 is not None:
                选项['quote']=引用
            if 线程 is not None:
                选项['thread']=线程
            return 选项

        def 流(流选项:dict|None=None)->object:
            '开一条流'
            合并=发送选项()
            if 流选项 is not None:
                合并.update(流选项)
            return 自身.发送.流(聊天,合并)

        def 发送(内容:dict)->object:
            '发一条'
            return 自身.发送.发送(聊天,内容,发送选项())
        return {'chat':聊天,'stream':流,'send':发送}

    def 拆除(自身):
        '结束每一个还开着的轮次输出（服务停机）'
        with 自身.锁:
            链=list(自身.链.values())
        for 完成 in 链:
            完成.wait()
        with 自身.锁:
            开着=list(自身.开着的轮次.values())
            自身.开着的轮次.clear()
            自身.见过的反应.clear()
        for 条目 in 开着:
            自身.关闭(条目)


