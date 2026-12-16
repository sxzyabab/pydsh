from ..卡片.令牌格式 import 格式化精确令牌,格式化缓存命中百分比
from ..卡片.消息铬 import 格式化每秒令牌
from ...约定.回合指标 import 助手步骤读数

__all__=['派生统计','格式化时长','缓存命中百分','计费输入令牌']


def 派生统计(节点列表):
    '''没有 sessionStats 投影时，按当前窗口里的助手和工具结果合计。
    节点来自线协议，缺字段按零计；返回的字典与投影同形。
    '''
    回合集=set()
    步数=0
    模型毫秒=0
    工具毫秒=0
    首令牌毫秒=0
    首令牌步=0
    解码毫秒=0
    解码令牌=0

    #工具结果只累计调用时长
    for 节点 in 节点列表 if type(节点列表) is list else []:
        if type(节点) is not dict:
            continue
        种类=节点.get('kind')
        if 种类=='tool-result':
            #callTime 是开始，time 是结束
            调用时刻=节点.get('callTime')
            结束=节点.get('time',0)
            if 调用时刻 is not None:
                工具毫秒+=max(0,(结束 if 结束 is not None else 0)-调用时刻)
            continue

        #助手步才记回合、模型用时、首 token 和解码
        if 种类!='assistant':
            continue
        if 'turn' in 节点:
            回合集.add(节点['turn'])
        步数+=1
        计时=节点.get('timing')
        if type(计时) is dict and 'stepStartTime' in 计时 and 计时['stepStartTime'] is not None:
            完成=计时.get('completedTime',0)
            模型毫秒+=max(0,(完成 if 完成 is not None else 0)-计时['stepStartTime'])
        读数=助手步骤读数(节点)
        if 读数['ttftMs'] is not None:
            首令牌毫秒+=读数['ttftMs']
            首令牌步+=1
        if 读数['decodeMs'] is not None and 读数['outputTokens'] is not None:
            解码毫秒+=读数['decodeMs']
            解码令牌+=读数['outputTokens']
    return {
        'turns':len(回合集),
        'steps':步数,
        'llmMs':模型毫秒,
        'toolMs':工具毫秒,
        'ttftMs':首令牌毫秒,
        'ttftSteps':首令牌步,
        'decodeMs':解码毫秒,
        'decodeTokens':解码令牌,
    }


def 格式化时长(毫秒):
    '不足一分钟带一位小数的秒，之后是分和秒'
    秒=毫秒/1000
    if 秒<60:
        return f'{round(秒*10)/10}秒'
    整=round(秒)
    return f'{整//60}分{整%60}秒'


def 计费输入令牌(用量):
    '未缓存、缓存读、缓存写三份互斥的提示侧计费'
    return (
        用量['uncachedInputTokens']
        +用量['cacheReadTokens']
        +用量['cacheWriteTokens']
    )


def 缓存命中百分(用量):
    '整份日志的缓存命中。没有计费输入时没有百分比'
    return 格式化缓存命中百分比(
        用量['cacheReadTokens'],计费输入令牌(用量))


def 取遗留节点(快照):
    '窗口折叠用的 legacy.nodes。不是记录或没有节点表时给空列表'
    if type(快照) is not dict:
        return []
    遗留=快照.get('legacy')
    if type(遗留) is not dict:
        return []
    节点=遗留.get('nodes')
    if type(节点) is not list:
        return []
    return 节点


def 会话统计(聊天目标,投影):
    '投影优先。没有投影才折当前窗口'
    投影快照=投影.面('sessionStats').取快照() if 投影 is not None else None
    if 投影快照 is not None:
        return 投影快照
    if 聊天目标 is None:
        return 派生统计([])
    return 派生统计(取遗留节点(聊天目标.取快照()))


def 解码速度(统计):
    '按有输出令牌的解码墙钟算每秒令牌'
    速率=格式化每秒令牌(统计['decodeTokens']/(统计['decodeMs']/1000))
    return f'{速率} tok/s'


def 精确计数(值):
    '精确分组再套计数单位'
    return f'{格式化精确令牌(值)} tok'
