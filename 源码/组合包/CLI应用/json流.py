'`--json` 运行投影：从一只智能体的耐久会话事件导出有界有序事件流'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import json,math,os
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 截断utf8字节 as 截断utf8#按码点边界截断
from ...模型后端.llm import 助手流工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话事件
__all__=['最大字符串字节','最大事件字节','约束json行','投影json运行']

最大字符串字节=8*1024#每串与每键默认上限
#单事件序列化上限含换行；终局 final 豁免
最大事件字节=32*1024
行终止字节=1#换行占用
最大深度=64

@数据类(eq=False)
class 截断旗:
    '约束字符串时原地抬起的截断旗。写出的线协议键仍是 truncated'
    已截断:bool=False

@数据类(eq=False)
class 非有限标记:
    '扫 JSON 数值时原地记下的非有限数'
    有非有限:bool=False

@数据类(frozen=True)
class 步用量:
    '一步里累加中的提供者用量，以及各次尝试是否都带了用量'
    用量:object
    完整:bool

@数据类(frozen=True)
class 投影选项:
    '投影的工作目录与单串字节上限。没给就用调用处默认'
    工作目录:object=None
    最大串字节:object=None

@数据类(frozen=True)
class 投影句柄:
    '一次 JSON 投影的收场与拆除'
    收场:object
    拆除:object

def 约束键(键:str,最大字节:int,状态:截断旗)->str:
    '约束一个对象键，超长则打截断旗'
    if len(键.encode('utf-8'))<=最大字节:
        return 键
    状态.已截断=True
    return 截断utf8(键,最大字节)

def 约束值(值:object,最大字节:int,状态:截断旗,深度:int=0)->object:
    '递归约束可 JSON 序列化值里的每个字符串，含键'
    if isinstance(值,str):
        if len(值.encode('utf-8'))<=最大字节:
            return 值
        状态.已截断=True
        return 截断utf8(值,最大字节)
    #容器超过深度上限就整支换成截断标记
    if isinstance(值,list):
        if 深度>=最大深度:
            状态.已截断=True
            return '[truncated: depth]'
        return [约束值(元素,最大字节,状态,深度+1) for 元素 in 值]
    if isinstance(值,dict):
        if 深度>=最大深度:
            状态.已截断=True
            return '[truncated: depth]'
        约束后={}
        for 键,元素 in 值.items():
            约束后[约束键(键,最大字节,状态)]=约束值(元素,最大字节,状态,深度+1)
        return 约束后
    return 值

def 约束json事件(事件:dict,最大串字节:int=最大字符串字节)->dict:
    '约束一条投影载荷的每个字符串与键，有截断则加 truncated'
    状态=截断旗()
    约束后=约束值(事件,最大串字节,状态)
    if 状态.已截断:
        约束后['truncated']=True
    return 约束后

def 编码行(值:object)->str:
    '按线协议锁死的 JSON 序列化'
    return 紧凑json编码(值)

def 约束json行(事件:dict,最大串字节:int=最大字符串字节,最大事件字节数:int=最大事件字节)->str:
    '在串上限与整行上限下序列化一条投影载荷，不含尾换行'
    #行上限先扣掉结尾换行
    限额=最大事件字节数-行终止字节
    约束后=约束json事件(事件,最大串字节)
    整行=编码行(约束后)
    if len(整行.encode('utf-8'))<=限额:
        return 整行
    #整行仍超限时只留标量；再超就只留 type
    标量={}
    for 键,值 in 约束后.items():
        if 值 is None or not isinstance(值,(dict,list)):
            标量[键]=值
    标量['truncated']=True
    短行=编码行(标量)
    if len(短行.encode('utf-8'))<=限额:
        return 短行
    return 编码行({'type':约束后['type'] if 'type' in 约束后 else None,'truncated':True})

def 解析参数(原文:str)->object:
    '按执行器解析工具调用参数：空输入是 {}，非法或不可往返 JSON 保持原文'
    if 原文=='':
        return {}
    见到=非有限标记()
    try:
        解析=json.loads(原文)
        def 扫(值:object):
            '扫非有限'
            if isinstance(值,float) and not math.isfinite(值):
                见到.有非有限=True
            elif isinstance(值,dict):
                for 元素 in 值.values():
                    扫(元素)
            elif isinstance(值,list):
                for 元素 in 值:
                    扫(元素)
        扫(解析)
        return 原文 if 见到.有非有限 else 解析
    except (json.JSONDecodeError,ValueError,TypeError):
        return 原文

def 拼接结果文本(块列表:list)->str:
    '拼接工具结果面向模型的文本块'
    文本=''
    for 内容块 in 块列表:
        if 内容块['type']=='text' and 'text' in 内容块 and isinstance(内容块['text'],str):
            文本=文本+内容块['text']
    return 文本

def 流用量(流:object)->object:
    '一次尝试流里提供者报告的用量'
    用量块=助手流工具.末条助手流块(流,'usage')
    if 用量块 is None:
        return None
    return 用量块['usage'] if 'usage' in 用量块 else None

def 相加可选(甲:object,乙:object)->object:
    '两边都有才求和'
    if 甲 is None or 乙 is None:
        return None
    return 甲+乙

def 累加用量(状态:步用量,下一次:object)->步用量:
    '跨尝试累加一步用量；任一次缺样本则整步省略'
    if 下一次 is None:
        return 步用量(状态.用量,False)
    if 状态.用量 is None:
        return 步用量(下一次,状态.完整)
    #输入输出必加；总量、缓存和推理任一侧缺了就整项省略
    总计=状态.用量
    总量=相加可选(总计['totalTokens'] if 'totalTokens' in 总计 else None,下一次['totalTokens'] if 'totalTokens' in 下一次 else None)
    缓存读=相加可选(总计['cacheReadTokens'] if 'cacheReadTokens' in 总计 else None,下一次['cacheReadTokens'] if 'cacheReadTokens' in 下一次 else None)
    缓存写=相加可选(总计['cacheWriteTokens'] if 'cacheWriteTokens' in 总计 else None,下一次['cacheWriteTokens'] if 'cacheWriteTokens' in 下一次 else None)
    推理=相加可选(总计['reasoningTokens'] if 'reasoningTokens' in 总计 else None,下一次['reasoningTokens'] if 'reasoningTokens' in 下一次 else None)
    用量={
        'inputTokens':总计['inputTokens']+下一次['inputTokens'],
        'outputTokens':总计['outputTokens']+下一次['outputTokens'],
    }
    if 总量 is not None:
        用量['totalTokens']=总量
    if 缓存读 is not None:
        用量['cacheReadTokens']=缓存读
    if 缓存写 is not None:
        用量['cacheWriteTokens']=缓存写
    if 推理 is not None:
        用量['reasoningTokens']=推理
    return 步用量(用量,状态.完整)

def 投影json运行(上下文:上下文,智能体:object,汇:object,选项:投影选项|None=None)->投影句柄:
    '把一只智能体的运行投影成汇上的换行分隔 JSON'
    if 选项 is None:
        选项=投影选项()
    最大串=最大字符串字节 if 选项.最大串字节 is None else 选项.最大串字节
    已拆除=False
    当前步=步用量(None,True)

    def 写入一行(事件:dict):
        '写一行约束后的事件'
        汇.write(约束json行(事件,最大串)+'\n')

    def 会话事件(派发对象:object,会话:object,事件:会话事件):
        '只投影本智能体会话上的已提交事件'
        nonlocal 当前步
        if 会话 is not 智能体.session:
            return
        种类=事件.类型
        数据=事件.数据
        #回合和步的开始只写状态行
        if 种类=='turn/start':
            写入一行({'type':'status','phase':'turn_start','turn':数据['turn']})
            return
        if 种类=='step/start':
            写入一行({'type':'status','phase':'step_start','turn':数据['turn'],'step':数据['step']})
            return
        #尝试和已提交消息都把用量累进当前步
        if 种类=='assistant/attempt':
            流=数据['stream'] if 'stream' in 数据 else None
            当前步=累加用量(当前步,流用量(流))
            return
        if 种类=='assistant/message':
            用量=数据['usage'] if 'usage' in 数据 else None#显式用量，含空对象
            if 用量 is None:
                用量=流用量(数据['stream'] if 'stream' in 数据 else None)#没有用量才看流
            当前步=累加用量(当前步,用量)
            内容=数据['message']['content'] if 'message' in 数据 and 'content' in 数据['message'] else []
            for 内容块 in 内容:
                if 内容块['type']=='reasoning':
                    写入一行({'type':'thinking','text':内容块['text']})
                elif 内容块['type']=='text':
                    写入一行({'type':'text','text':内容块['text']})
            return
        #步结束只在用量完整时公布，然后清零
        if 种类=='step/end':
            用量=当前步.用量
            完整=当前步.完整
            当前步=步用量(None,True)
            载荷={'type':'status','phase':'step_end','turn':数据['turn'],'step':数据['step']}
            if 完整 and 用量 is not None:
                载荷['usage']=用量
            写入一行(载荷)
            return
        if 种类=='turn/end':
            写入一行({'type':'status','phase':'turn_end','turn':数据['turn'],'reason':数据['reason']})
            return
        if 种类=='tool/call':
            写入一行({
                'type':'tool_call',
                'callId':数据['callId'],
                'tool':数据['name'],
                'input':解析参数(数据['arguments']),
            })
            return
        #非 append 是压缩替换过的历史，不投影
        if 种类=='tool/result':
            if 事件.表面操作!='append':
                return
            消息=数据['message']
            写入一行({
                'type':'tool_result',
                'callId':消息['toolCallId'],
                'status':'error' if 消息.get('isError') is True else 'completed',
                'result':拼接结果文本(消息['content']),
            })
            return

    工作目录=选项.工作目录#显式目录，含空串
    if 工作目录 is None:
        工作目录=os.getcwd()
    #先写 session 开场行，再订阅后续事件
    写入一行({'type':'session','sessionId':智能体.id,'cwd':工作目录})
    停止会话=上下文.监听('session/event',会话事件)

    def 收场(文本:str):
        '写入一行终局 final；答案不做截断'
        nonlocal 已拆除
        if 已拆除:
            return
        汇.write(编码行({'type':'final','text':文本})+'\n')

    def 拆除():
        '停止观察会话'
        nonlocal 已拆除
        已拆除=True
        停止会话()

    return 投影句柄(收场,拆除)
