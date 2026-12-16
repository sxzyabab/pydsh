'当前保留表面的启发式构成。状态只留幸存系统提示词和合计，不随消息数增长'
from ....基础设施.通用工具 import 是否非负安全整数
from ....内核.会话 import 归一请求头, 事件派生消息, 是否表面事件
from ..异常 import 计量错误
from ..计价.计价 import 计价工具令牌, 计价消息

__all__ = ['分解投影定义']


def 校验非负整数(待测值, 标签):
    '检查点里的非负整数'
    if not 是否非负安全整数(待测值):
        raise ValueError(f'{标签} 须为非负整数')


def 校验序号(待测值, 标签):
    '检查点里的事件序号'
    校验非负整数(待测值, 标签)


def 校验分解合计(待测值, 标签='breakdown'):
    '检查三个构成数字'
    if not isinstance(待测值, dict):
        raise TypeError(f'{标签} 须为对象')
    允许 = ('systemTokens', 'toolsTokens', 'messageTokens')
    for 字段名 in 待测值:
        if 字段名 not in 允许:
            raise ValueError(f'{标签} 含未知键 "{字段名}"')
    for 字段名 in 允许:
        if 字段名 not in 待测值:
            raise ValueError(f'{标签} 缺少 "{字段名}"')
        校验非负整数(待测值[字段名], f'{标签} 的 {字段名}')
    return 待测值


def 校验分解状态(状态):
    '校验分解投影的检查点'
    #键只能是系统列表、表面合计、构成和可选声明
    if not isinstance(状态, dict):
        raise TypeError('contextBreakdown 状态须为对象')
    允许 = {'systems', 'surfaceTokens', 'claim', 'breakdown'}
    for 字段名 in 状态:
        if 字段名 not in 允许:
            raise ValueError(f'contextBreakdown 状态含未知键 "{字段名}"')
    for 字段名 in ('systems', 'surfaceTokens', 'breakdown'):
        if 字段名 not in 状态:
            raise ValueError(f'contextBreakdown 状态缺少 "{字段名}"')
    #每个幸存系统只能有 seq 和 tokens
    if not isinstance(状态['systems'], list):
        raise TypeError('contextBreakdown 的 systems 须为数组')
    for 系统 in 状态['systems']:
        if not isinstance(系统, dict) or set(系统) != {'seq', 'tokens'}:
            raise ValueError('contextBreakdown 的系统节点只能有 seq 与 tokens')
        校验序号(系统['seq'], '系统节点 seq')
        校验非负整数(系统['tokens'], '系统节点 tokens')
    校验非负整数(状态['surfaceTokens'], 'surfaceTokens')
    校验分解合计(状态['breakdown'], 'breakdown')
    #有声明时，区间、令牌和被挡住的系统序号都要齐全
    if 'claim' in 状态:
        声明 = 状态['claim']
        if not isinstance(声明, dict) or set(声明) != {'start', 'end', 'tokens', 'systemSeqs'}:
            raise ValueError('contextBreakdown 的声明字段不完整')
        校验序号(声明['start'], '声明 start')
        校验序号(声明['end'], '声明 end')
        校验非负整数(声明['tokens'], '声明 tokens')
        if not isinstance(声明['systemSeqs'], list):
            raise TypeError('contextBreakdown 的 systemSeqs 须为数组')
        for 序号 in 声明['systemSeqs']:
            校验序号(序号, '声明 systemSeqs')
    return 状态


def 分解初态(会话头=None):
    'claim 不在初态里，第一条压缩才会放上'
    return {
        'systems': [],
        'surfaceTokens': 0,
        'breakdown': {'systemTokens': 0, 'toolsTokens': 0, 'messageTokens': 0},
    }


def 放置表面事件(状态, 声明, 事件, 令牌):
    '把一条表面事件放进系统列表和合计。无声明的未计量区间无法从有界状态定价，增量为零'
    操作 = 事件['surfaceOp']
    是系统 = 事件['type'] == 'system/message'
    节点 = {'seq': 事件['seq'], 'tokens': 令牌}
    #追加只加令牌。系统消息才写进幸存列表
    if 操作 == 'append':
        系统列表 = [*状态['systems'], 节点] if 是系统 else 状态['systems']
        return 系统列表, 状态['surfaceTokens'] + 令牌
    #声明对上这一段时按影子价格出增量，系统消息不能放进已计量区间
    if 声明 is not None:
        if 声明['start'] != 操作['startSeq'] or 声明['end'] != 操作['endSeq']:
            raise 计量错误(
                f'上下文分解：序号 {事件["seq"]} 替换 {操作["startSeq"]}-{操作["endSeq"]} 没有相邻影子价格'
                f'（已武装的声明覆盖 {声明["start"]}-{声明["end"]}）'
            )
        if 是系统:
            raise 计量错误(
                f'上下文分解：序号 {事件["seq"]} 的替换把系统消息放进已计量区间，幸存系统提示词之间的顺序未知'
            )
        遮蔽 = set(声明['systemSeqs'])
        系统列表 = [系统 for 系统 in 状态['systems'] if 系统['seq'] not in 遮蔽]
        return 系统列表, 状态['surfaceTokens'] + 令牌 - 声明['tokens']
    #没有声明时只替换对得上的一个系统节点
    下标 = -1
    if 操作['startSeq'] == 操作['endSeq']:
        for 序号, 系统 in enumerate(状态['systems']):
            if 系统['seq'] == 操作['startSeq']:
                下标 = 序号
                break
    if 下标 == -1:
        return 状态['systems'], 状态['surfaceTokens']
    被替换 = 状态['systems'][下标]
    if 是系统:
        系统列表 = list(状态['systems'])
        系统列表[下标] = 节点
    else:
        系统列表 = 状态['systems'][:下标] + 状态['systems'][下标 + 1:]
    return 系统列表, 状态['surfaceTokens'] + 令牌 - 被替换['tokens']


def 写回合计(状态, 系统列表, 表面令牌):
    '发布合计。数字没变时沿用原来的 breakdown 对象'
    表面令牌 = max(0, 表面令牌)
    系统令牌 = 0
    for 系统 in reversed(系统列表):
        if 系统['tokens'] > 0:
            系统令牌 = 系统['tokens']
            break
    消息令牌 = max(0, 表面令牌 - 系统令牌)
    旧合计 = 状态['breakdown']
    if 系统令牌 == 旧合计['systemTokens'] and 消息令牌 == 旧合计['messageTokens']:
        分解 = 旧合计
    else:
        分解 = {
            'systemTokens': 系统令牌,
            'toolsTokens': 旧合计['toolsTokens'],
            'messageTokens': 消息令牌,
        }
    return {'systems': 系统列表, 'surfaceTokens': 表面令牌, 'breakdown': 分解}


def 分解转移(状态, 事件):
    '折一条分解事件。声明只作用于紧挨着的下一条替换'
    种类 = 事件['type']
    #压缩和裁剪只记下被挡住的区间，先不改合计
    if 种类 == 'compaction/summary' or 种类 == 'compaction/prune':
        数据 = 事件['data']
        遮蔽 = set(数据['shadowedSeqs'])
        范围 = 数据['shadowedRange']
        下一 = dict(状态)
        下一['claim'] = {
            'start': 范围['start'],
            'end': 范围['end'],
            'tokens': 数据['shadowedTokenCount'],
            'systemSeqs': [系统['seq'] for 系统 in 状态['systems'] if 系统['seq'] in 遮蔽],
        }
        return 下一
    #下一条无论是不是替换，都不再继续带着这条声明
    if 'claim' in 状态:
        未声明 = {字段名: 字段值 for 字段名, 字段值 in 状态.items() if 字段名 != 'claim'}
    else:
        未声明 = 状态
    #请求头只改工具令牌，没变就沿用去掉声明后的状态
    if 种类 == 'request/header':
        工具令牌 = 计价工具令牌(归一请求头(事件['data']['header']))
        if 工具令牌 == 未声明['breakdown']['toolsTokens']:
            return 未声明
        分解 = dict(未声明['breakdown'])
        分解['toolsTokens'] = 工具令牌
        下一 = dict(未声明)
        下一['breakdown'] = 分解
        return 下一
    #表面事件用声明改系统和合计，其它事件在这里结束
    if not 是否表面事件(事件):
        return 未声明
    消息 = 事件派生消息(事件)
    令牌 = 0 if 消息 is None else 计价消息(消息)
    旧声明 = 状态['claim'] if 'claim' in 状态 else None
    系统列表, 表面令牌 = 放置表面事件(未声明, 旧声明, 事件, 令牌)
    return 写回合计(未声明, 系统列表, 表面令牌)


def 分解视图(状态):
    '线路上不带系统列表和声明'
    return 状态['breakdown']


分解投影定义 = {
    'key': 'contextBreakdown',
    'stateVersion': 6,
    'stateSchema': 校验分解状态,
    'init': 分解初态,
    'apply': 分解转移,
    'wire': {'viewSchema': 校验分解合计, 'view': 分解视图, 'summary': False},
}
