from __future__ import annotations
lazy import argparse
lazy from dataclasses import dataclass as 数据类
lazy from .服务器 import (
    模拟LLM行为名表,模拟LLM定时器延迟上限毫秒,
)
lazy from .异常 import 模拟服务器错误

__all__=[#仅中文公开名
    '连接拒绝行为','模拟LLM命令用法','解析模拟LLM命令参数',
]

连接拒绝行为='connection_refused'
行为集合=set(模拟LLM行为名表)
默认监听延迟毫秒=750
模拟LLM命令用法="""用法：dsh-llm-mock-server [选项]

必填：
  --sequence <a,b,...>       有序行为；connection_refused 只允许放在首位

监听：
  --host <host>              默认 127.0.0.1
  --port <port>              默认 8000；connection_refused 时必填且非零
  --api-key <token>          给出时校验精确的 Bearer 令牌
  --listen-delay-ms <ms>     不可用间隔（配合 connection_refused 时默认 750）
  --repeat-last              耗尽后重复最后一次请求行为
  --seed <uint32>            复现随机选择
  --random-weights <a=n,...> 具体行为的相对权重

响应：
  --success-text <text>
  --partial-text <text>
  --reasoning-text <text>
  --chunk-size <count>
  --chunk-delay-ms <ms>
  --disconnect-delay-ms <ms>
  --retry-after-ms <ms>
  --request-id <id>
  --tool-name <name>
  --tool-arguments <json>

其他：
  --help
"""
def 数值(选项:str,值:object)->float:
    '解析有限数'
    try:
        解析=float(值)
    except (TypeError,ValueError):
        raise 模拟服务器错误(f'dsh-llm-mock-server：{选项} 必须是有限数')
    if 解析!=解析 or 解析 in (float('inf'),float('-inf')):#非有限
        raise 模拟服务器错误(f'dsh-llm-mock-server：{选项} 必须是有限数')
    return 解析

def 有界整数(选项:str,值:object,最小:int,最大:int)->int:
    '解析有界整数'
    解析=数值(选项,值)
    if 解析!=int(解析) or 解析<最小 or 解析>最大:
        raise 模拟服务器错误(f'dsh-llm-mock-server：{选项} 必须是 {最小} 到 {最大} 之间的整数')
    return int(解析)

@数据类(frozen=True)
class 行为序列:
    '命令行拆开的请求行为。首位 connection_refused 记在先不可用'
    先不可用:bool
    序列:list

@数据类(frozen=True)
class 命令帮助:
    '只打印用法，不启动监听'

@数据类(frozen=True)
class 命令运行:
    '交给模拟服务器的配置。服务器字典保持启动函数的原键'
    服务器:dict
    监听延迟毫秒:object
    先不可用:bool

def 解析序列(原始:str)->行为序列:
    '解析行为序列，允许首项 connection_refused'
    条目=[项.strip() for 项 in 原始.split(',')]
    if any(项=='' for 项 in 条目):
        raise 模拟服务器错误('dsh-llm-mock-server: --sequence 必须包含非空的逗号分隔行为')
    先不可用=条目[0]==连接拒绝行为
    if 连接拒绝行为 in 条目[1:]:
        raise 模拟服务器错误('dsh-llm-mock-server: connection_refused 只允许作为第一个行为')
    请求条目=条目[1:] if 先不可用 else 条目
    if len(请求条目)==0:
        raise 模拟服务器错误('dsh-llm-mock-server: connection_refused 后面必须跟一个请求行为')
    for 项 in 请求条目:
        if 项 not in 行为集合:
            raise 模拟服务器错误(f'dsh-llm-mock-server：未知行为 {项!r}')
    return 行为序列(先不可用,请求条目)

def 解析随机权重(原始:str)->dict:
    '解析 behavior=weight 逗号表'
    权重={}
    for 项 in 原始.split(','):
        段=项.split('=')
        if len(段)!=2 or 段[0]=='' or 段[1]=='':
            raise 模拟服务器错误('dsh-llm-mock-server: --random-weights 需要 behavior=weight 的逗号分隔条目')
        行为,原始权重=段
        if 行为 not in 行为集合 or 行为=='random':
            raise 模拟服务器错误(f'dsh-llm-mock-server: random weight requires a concrete behavior, got {行为!r}')
        if 行为 in 权重:
            raise 模拟服务器错误(f'dsh-llm-mock-server：行为 {行为!r} 的随机权重重复')
        权重[行为]=数值('--random-weights',原始权重)
    return 权重

def 解析模拟LLM命令参数(参数向量:list)->命令帮助|命令运行:
    '解析独立服务器参数，不启动进程或监听器'
    #--help 直接返回，其余旗标交给关闭自带帮助的解析器
    if '--help' in 参数向量:
        return 命令帮助()
    解析器=argparse.ArgumentParser(add_help=False)
    解析器.add_argument('--sequence')
    解析器.add_argument('--host')
    解析器.add_argument('--port')
    解析器.add_argument('--api-key')
    解析器.add_argument('--listen-delay-ms')
    解析器.add_argument('--repeat-last',action='store_true')
    解析器.add_argument('--seed')
    解析器.add_argument('--random-weights')
    解析器.add_argument('--success-text')
    解析器.add_argument('--partial-text')
    解析器.add_argument('--reasoning-text')
    解析器.add_argument('--chunk-size')
    解析器.add_argument('--chunk-delay-ms')
    解析器.add_argument('--disconnect-delay-ms')
    解析器.add_argument('--retry-after-ms')
    解析器.add_argument('--request-id')
    解析器.add_argument('--tool-name')
    解析器.add_argument('--tool-arguments')
    值=解析器.parse_args(list(参数向量))
    #数字旗标先换成数，再解析行为序列
    端口=8000 if 值.port is None else 数值('--port',值.port)
    监听延迟=None if 值.listen_delay_ms is None else 有界整数('--listen-delay-ms',值.listen_delay_ms,0,模拟LLM定时器延迟上限毫秒)
    随机种子=None if 值.seed is None else 数值('--seed',值.seed)
    随机权重=None if 值.random_weights is None else 解析随机权重(值.random_weights)
    分片大小=None if 值.chunk_size is None else 数值('--chunk-size',值.chunk_size)
    分片延迟=None if 值.chunk_delay_ms is None else 数值('--chunk-delay-ms',值.chunk_delay_ms)
    断开延迟=None if 值.disconnect_delay_ms is None else 数值('--disconnect-delay-ms',值.disconnect_delay_ms)
    重试等待=None if 值.retry_after_ms is None else 数值('--retry-after-ms',值.retry_after_ms)
    if 值.sequence is None:
        raise 模拟服务器错误('dsh-llm-mock-server: 必须提供 --sequence')
    解析序列结果=解析序列(值.sequence)
    #先拒绝、监听延迟和随机选项必须和序列对得上
    if 解析序列结果.先不可用 and 端口==0:
        raise 模拟服务器错误('dsh-llm-mock-server: connection_refused 需要显式的非零 --port')
    if not 解析序列结果.先不可用 and 监听延迟 is not None:
        raise 模拟服务器错误('dsh-llm-mock-server: --listen-delay-ms 要求 --sequence 以 connection_refused 开头')
    if 'random' not in 解析序列结果.序列 and (随机种子 is not None or 随机权重 is not None):
        raise 模拟服务器错误('dsh-llm-mock-server: --seed 与 --random-weights 要求 --sequence 含 random')
    #有值的可选旗标才写进服务器配置
    服务器={
        'sequence':解析序列结果.序列,
        'port':端口,
        'repeatLast':bool(值.repeat_last),
    }
    if 随机种子 is not None:
        服务器['randomSeed']=随机种子
    if 随机权重 is not None:
        服务器['randomWeights']=随机权重
    if 值.host is not None:
        服务器['host']=值.host
    if 值.api_key is not None:
        服务器['apiKey']=值.api_key
    if 值.success_text is not None:
        服务器['successText']=值.success_text
    if 值.partial_text is not None:
        服务器['partialText']=值.partial_text
    if 值.reasoning_text is not None:
        服务器['reasoningText']=值.reasoning_text
    if 分片大小 is not None:
        服务器['chunkSize']=分片大小
    if 分片延迟 is not None:
        服务器['chunkDelayMs']=分片延迟
    if 断开延迟 is not None:
        服务器['disconnectDelayMs']=断开延迟
    if 重试等待 is not None:
        服务器['retryAfterMs']=重试等待
    if 值.request_id is not None:
        服务器['requestId']=值.request_id
    if 值.tool_name is not None:
        服务器['toolName']=值.tool_name
    if 值.tool_arguments is not None:
        服务器['toolArguments']=值.tool_arguments
    监听延迟毫秒=(监听延迟 if 监听延迟 is not None else 默认监听延迟毫秒) if 解析序列结果.先不可用 else 0
    return 命令运行(服务器,监听延迟毫秒,解析序列结果.先不可用)
