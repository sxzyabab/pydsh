'可选的请求时钟上下文。读数是写入会话的采样时间文本，投影记下上次消息时刻与上次注入时刻'
from zoneinfo import ZoneInfoNotFoundError as 时区未找到
from ...基础设施.通用工具 import 当前毫秒
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 是否非负安全整数
from ...依赖.schemastery import 字符串字段,数字字段
from ...模型后端.llm import 创建用户消息
from .请求时区 import 推导浏览器时区上下文,渲染浏览器时区上下文,唯一浏览器时区
from .时间戳 import 创建时间戳格式化器,格式化时间戳
from .异常 import 时间戳错误,时间上下文错误

包名='@deepseek-ai/dsh-time-context'
配置={
    'timeZone':字符串字段(),
    'refreshIntervalMs':数字字段(),
}

def 格式化时长(经过毫秒):
    '模型看到的时长原文：非负经过毫秒，收成紧凑的整秒单位'
    秒数=int(max(0,经过毫秒)//1000)
    天数=秒数//86400
    秒数%=86400
    小时=秒数//3600
    秒数%=3600
    分钟=秒数//60
    秒数%=60
    片段=[]
    if 天数>0:
        片段.append(str(天数)+'d')
    if 小时>0:
        片段.append(str(小时)+'h')
    if 分钟>0:
        片段.append(str(分钟)+'m')
    片段.append(str(秒数)+'s')
    return ' '.join(片段)

def 渲染文本(此刻,回合,步骤,先前,格式化器,时区,浏览器上下文):
    '持久读数。时长直接用格式化时长的原文'
    经过='不可用' if 先前 is None else 格式化时长(此刻-先前)
    基线='模型可见消息' if 步骤==1 else '步骤上下文'
    浏览器文本=渲染浏览器时区上下文(浏览器上下文)
    return ('准备回合 '+str(回合)+'、步骤 '+str(步骤)+' 时采样的时间：'+格式化时间戳(此刻,格式化器,时区)+'\n'
        +浏览器文本+'\n'
        +'距前一次'+基线+'已过去：'+经过+'。')

def 创建初始状态(会话头=None):
    '投影初始读数'
    return {'lastMessageTime':None,'lastInjectionTime':None,'lastTurnInjectionTime':None}

def 重放状态(状态,事件):
    '按事件推进时钟投影。turn/start 与 turn/end 清掉本回合注入时刻'
    种类=事件['type']
    if 种类=='turn/start' or 种类=='turn/end':
        if 状态['lastTurnInjectionTime'] is None:
            return 状态
        下一=dict(状态)
        下一['lastTurnInjectionTime']=None
        return 下一
    if 种类=='user/message':
        出处=事件['data']['source'] if 'source' in 事件['data'] else None
        本插件=isinstance(出处,dict) and 出处['kind']=='time-context'
        if 状态['lastMessageTime']==事件['time']:
            if not 本插件:
                return 状态
            下一=dict(状态)
        else:
            下一=dict(状态,lastMessageTime=事件['time'])
            if not 本插件:
                return 下一
            下一=dict(下一)
        下一['lastInjectionTime']=事件['time']
        下一['lastTurnInjectionTime']=事件['time']
        return 下一
    if 种类=='assistant/message' or 种类=='tool/result':
        if 状态['lastMessageTime']==事件['time']:
            return 状态
        return dict(状态,lastMessageTime=事件['time'])
    return 状态

class 时间上下文插件:
    '读 timeZone 与 refreshIntervalMs，登记投影，并在预步骤追加时钟读数'
    依赖=['agents','sessionProjections']
    Config=配置

    def __init__(自身,上下文,配置值):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        时区=配置值['timeZone'] if 'timeZone' in 配置值 else None
        刷新间隔毫秒=配置值['refreshIntervalMs'] if 'refreshIntervalMs' in 配置值 else None
        if 刷新间隔毫秒 is not None and not 是否非负安全整数(刷新间隔毫秒):
            raise TypeError('time-context：refreshIntervalMs 必须是非负整数，实际得到 '+str(刷新间隔毫秒))
        try:
            回退格式化器=创建时间戳格式化器(时区)
        except (时区未找到,时间戳错误,ValueError,KeyError,OSError) as 错误:
            if 时区 is None:
                消息='time-context：无法解析系统时区'
            else:
                消息='time-context：非法的 IANA timeZone '+紧凑json编码(时区)
            raise 时间上下文错误(消息) from 错误
        回退时区=回退格式化器.时区名
        格式化器表={回退时区:回退格式化器}
        上下文.sessionProjections.登记({
            'key':'timeContext',
            'stateVersion':2,
            'init':创建初始状态,
            'apply':重放状态,
        })

        def 监听预步骤(派发对象,载荷,下一步):
            '先让后续监听器决定。进入且未中止时，按本回合用户消息追加时钟读数'
            决策=下一步()
            if 决策['kind']=='reject':
                return 决策
            此刻=当前毫秒()
            智能体=载荷['agent']
            状态=上下文.sessionProjections.状态(智能体.session,'timeContext')
            if 状态 is None:
                状态=创建初始状态()
            if 刷新间隔毫秒 is not None and 刷新间隔毫秒>0:
                上次注入=状态['lastInjectionTime']
                if 上次注入 is not None and 此刻>=上次注入 and 此刻-上次注入<刷新间隔毫秒:
                    return 决策
            #过了刷新间隔才采样；步骤 1 用上次消息时刻，其后用本回合注入时刻
            步骤=载荷['step']
            回合=载荷['turn']
            if 步骤==1:
                先前=状态['lastMessageTime']
            else:
                先前=状态['lastTurnInjectionTime']
            拟议=决策['messages'] if 'messages' in 决策 and 决策['messages'] is not None else []
            事件列表=list(智能体.session.events)
            起点=-1
            for 下标 in range(len(事件列表)-1,-1,-1):
                事件=事件列表[下标]
                数据=事件['data'] if 'data' in 事件 else {}
                if 事件['type']=='turn/start' and 数据['turn']==回合:
                    起点=下标
                    break
            进入用户消息=[]
            #从本回合 turn/start 往后收集用户消息，用来选浏览器时区
            if 起点>=0:
                for 事件 in 事件列表[起点+1:]:
                    if 事件['type']=='user/message':
                        进入用户消息.append(事件['data'])
            浏览器=推导浏览器时区上下文(list(进入用户消息)+list(拟议))
            if isinstance(浏览器,唯一浏览器时区):
                选中时区=浏览器.时区
            else:
                选中时区=回退时区
            if 选中时区 in 格式化器表:
                格式化器=格式化器表[选中时区]
            else:
                格式化器=创建时间戳格式化器(选中时区)
                格式化器表[选中时区]=格式化器
            文本=渲染文本(此刻,回合,步骤,先前,格式化器,选中时区,浏览器)
            送出=list(拟议)
            送出.append(创建用户消息({
                'content':[{'type':'text','text':文本}],
                'source':{'kind':'time-context','form':'snapshot','sections':[{'name':'time-context','text':文本}]},
            }))
            return {'kind':'enter','messages':送出}

        上下文.监听('agent/pre-step',监听预步骤,{'前置':True})

__all__=['包名','时间上下文插件','配置']

default=时间上下文插件
