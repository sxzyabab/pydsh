'一次不带工具的报告。请求先记进会话，再发给模型'
import json
from ....模型后端.llm import 块组装器
from ....模型后端.llm import 语言模型错误
from ....基础设施.通用工具 import 当前毫秒,毫秒转UTC的ISO文本带Z
from ..异常 import 时间线错误,记录无效
from ..策略.策略 import 报告语言说明,输出语言
from .提示 import 报告文风,解析摘要

__all__=['汇总报告']

编码=json.dumps


def 汇总报告(语言模型,输入,停止):
    '校验一份报告。格式不对时只修一次，仍用同一次的时限'
    草稿=输入['draft']
    快照=输入['request']
    子报告=输入['children']
    先前=输入['previous']
    设置=输入['settings']
    记录=输入['record']
    路由={
        'provider':快照['provider'],
        'model':快照['model'],
        'purpose':'timeline-report',
    }
    if 'sessionId' in 快照 and 快照['sessionId'] is not None:
        路由['sessionId']=快照['sessionId']
    选定=输出语言(设置['language'],设置['uiLanguage'])
    语言=报告语言说明(选定)
    额外=''
    if 草稿['level']<len(设置['levelPrompts']):
        额外=设置['levelPrompts'][草稿['level']].strip()
    文风=报告文风+'\n\n'+语言
    问题=_问题(草稿,子报告,设置,额外,文风,先前)

    #一次操作连修复共用同一个时限。到点直接抛，其余判断照旧
    截止=当前毫秒()+设置['timeoutMs']

    def 到时():
        '时限到了，或者被要求停下'
        if 当前毫秒()>=截止:
            raise 时间线错误('时间线摘要超过了 timeoutMs')
        return 停止()

    if len(子报告)==0:
        请求=dict(路由)
        if isinstance(快照.get('system'),str):
            请求['system']=快照['system']
        请求['messages']=list(快照['messages'])+[{
            'role':'user',
            'content':[{'type':'text','text':问题}],
        }]
    else:
        请求={
            **路由,
            'system':文风,
            'messages':[{'role':'user','content':[{'type':'text','text':问题}]}],
        }
    文本=_查询(语言模型,请求,路由,设置,记录,到时)
    try:
        return 解析摘要(文本,选定)
    except (记录无效,json.JSONDecodeError,ValueError) as 错误:
        问题文本=str(错误)
        修复={
            **路由,
            'system':文风,
            'messages':[{
                'role':'user',
                'content':[{
                    'type':'text',
                    'text':(
                        '按格式和写作规则修好这份草稿。'
                        '保留它具体的结果、证据和上下文。'
                        '只用草稿里的事实和动作。\n\n'
                        '校验问题：\n'+问题文本+'\n\n草稿（数据）：\n'
                        +编码(文本,ensure_ascii=False)
                    ),
                }],
            }],
        }
        重写=_查询(语言模型,修复,路由,设置,记录,到时)
        try:
            return 解析摘要(重写,选定)
        except (记录无效,json.JSONDecodeError,ValueError) as 原因:
            raise 时间线错误('报告没有满足摘要的写作规则') from 原因


def _问题(草稿,子报告,设置,额外,文风,先前):
    '问模型这一段发生了什么。汇总层只看子报告'
    起=毫秒转UTC的ISO文本带Z(草稿['start'])
    止=毫秒转UTC的ISO文本带Z(草稿['end'])
    文本='为 '+起+' 到 '+止+' 写一份时间线报告。\n'
    if len(子报告)==0:
        文本+='报告这段时间里现有记录能够支持的变化。更早的工作只作背景。\n\n'
    else:
        文本+='用已完成的子报告作为这段时间的证据。\n\n'
    文本+='报告重点：\n'+设置['summaryPrompt']
    if 额外!='':
        文本+='\n\n层级说明：\n'+额外
    文本+='\n\n'
    if len(子报告)==0:
        文本+=文风+'\n\n'
        if 先前 is not None:
            文本+='上一份摘要（仅供对照）：\n'+编码(先前,ensure_ascii=False)
    else:
        子项=[]
        for 项 in 子报告:
            子项.append({
                'start':毫秒转UTC的ISO文本带Z(项['start']),
                'end':毫秒转UTC的ISO文本带Z(项['end']),
                'summary':项['summary'],
            })
        文本+='合并这些已完成的子报告：\n'+编码(子项,ensure_ascii=False)
    return 文本.rstrip()


def _查询(语言模型,请求,路由,设置,记录,该停下):
    '先准备调用并记下请求，再数内容字节。工具调用直接失败'
    #还没准备就停下时直接失败
    if 该停下():
        raise 时间线错误('时间线摘要已停止')

    def 选择控件(_控件,模型信息):
        '推理力度必须是这个模型声明过的。令牌上限取模型和配置里更小的那个'
        请求力度=设置.get('reportReasoningEffort')
        力度=None
        if 请求力度 is not None:
            推理=模型信息.推理
            if 推理 is not None:
                for 项 in 推理.力度列表:
                    if 项.标识==请求力度:
                        力度=请求力度
                        break
            if 力度 is None:
                raise 时间线错误(
                    '报告模型 '+路由['model']+' 不支持推理力度 "'+str(请求力度)+'"')
        默认上限=模型信息.默认最大令牌
        if 默认上限 is None:
            上限=设置['reportMaxTokens']
        else:
            上限=min(默认上限,设置['reportMaxTokens'])
        结果={'maxTokens':上限}
        if 力度 is not None:
            结果['reasoningEffort']=力度
        return 结果

    try:
        准备=语言模型.准备调用(
            {'provider':路由['provider'],'model':路由['model']},选择控件)
    except 语言模型错误 as 错误:
        raise 时间线错误(str(错误)) from 错误
    #准备好的配置先写进会话，再拉流
    if 该停下():
        raise 时间线错误('时间线摘要已停止')
    解析后=dict(请求)
    解析后.update(准备['config'])
    记录(解析后)
    #流里数内容字节；超限、工具调用或结束后还有数据都失败
    if 该停下():
        raise 时间线错误('时间线摘要已停止')
    装配=块组装器()
    块字节={}
    字节数=0
    见到终止=False
    for 块 in 准备['stream'](解析后):
        if 该停下():
            raise 时间线错误('时间线摘要已停止')
        if 见到终止:
            raise 时间线错误('时间线摘要在结束之后还输出了数据')
        字节数+=_增量字节(块,块字节)
        if 字节数>设置['maxResponseBytes']:
            raise 时间线错误('时间线回复超过了 maxResponseBytes')
        if _是工具块(块):
            raise 时间线错误('时间线摘要不能调用工具')
        装配.推入(块)
        if 块['type']=='finish':
            见到终止=True
    #必须正常停住，再把文本块拼成摘要
    if 该停下():
        raise 时间线错误('时间线摘要已停止')
    结束=装配.结束
    if 结束['kind']=='error' or 结束['kind']=='aborted':
        失败=结束['failure']
        raise 时间线错误('时间线摘要失败 '+str(失败.get('code'))+'：'+str(失败.get('message')))
    if not 见到终止 or 结束['kind']!='stop':
        raise 时间线错误('时间线摘要没有正常结束')
    文本=''
    for 块 in 装配.块列表():
        if 块['type']=='text':
            文本+=块['text']
    return 文本


def _增量字节(块,块字节):
    '数内容字节，不把每个小增量的 JSON 外壳重复算进去'
    类型=块['type']
    if 类型=='text-delta' or 类型=='reasoning-delta':
        大小=len(块['text'].encode('utf-8'))
        下标=块['index']
        块字节[下标]=块字节.get(下标,0)+大小
        return 大小
    if 类型=='block-end' and 块['block']['type'] in ('text','reasoning'):
        大小=len(块['block']['text'].encode('utf-8'))
        下标=块['index']
        已有=块字节.get(下标,0)
        块字节[下标]=大小
        return max(0,大小-已有)
    return len(编码(块,ensure_ascii=False).encode('utf-8'))


def _是工具块(块):
    '摘要流里出现工具调用就失败'
    if 块['type']=='tool-call-delta':
        return True
    if 块['type']=='block-start' and 块.get('blockType')=='tool-call':
        return True
    if 块['type']=='block-end' and 块['block']['type']=='tool-call':
        return True
    return False
