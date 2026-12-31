'''模拟 LLM 服务器的实现：行为表、选项解析与可启动的 HTTP/SSE 服务。

放在这里而不是包根，是因为 命令行.py 与 入口.py 都要从本模块取符号；
实现住在包根时，包根导入它们会撞上「包根还没定义完」的真回边。
'''
from __future__ import annotations
lazy import json,os,threading,time
lazy from collections.abc import Callable as 可调用
lazy from http.server import BaseHTTPRequestHandler as 基处理器,ThreadingHTTPServer as 线程HTTP服务器
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .异常 import 模拟服务器错误

__all__=[
    '模拟LLM行为名表','默认模拟LLM随机权重','模拟LLM定时器延迟上限毫秒',
    '启动模拟LLM服务器',
]

模拟LLM行为名表=(
    'connection_reset','stream_disconnect','empty','empty_body','stream_eof',
    'partial_eof','partial_disconnect','stall','malformed_json','malformed_event',
    'wrong_content_type','rate_limit','server_error','service_unavailable',
    'auth_error','invalid_request','context_overflow','quota_exceeded',
    'success','reasoning_success','tool_call_success','max_tokens','slow_success','random',
)
默认模拟LLM随机权重={
    'success':48,'slow_success':10,'max_tokens':2,'connection_reset':5,
    'stream_disconnect':5,'partial_disconnect':10,'empty':5,'stall':2,
    'rate_limit':5,'server_error':4,'service_unavailable':2,'partial_eof':1,'malformed_json':1,
}
模拟LLM定时器延迟上限毫秒=2_147_483_647#2**31-1，threading 定时器的毫秒上限
默认成功文本='mock response recovered'
默认部分文本='discarded partial response'
默认推理文本='mock reasoning'
具体行为集=frozenset(名 for 名 in 模拟LLM行为名表 if 名!='random')


def 有界整数(名称:str,值:object,最小:int,最大:int|None=None)->int:
    '校验有界整数'
    if not isinstance(值,int) or isinstance(值,bool) or 值<最小 or (最大 is not None and 值>最大):
        if 最大 is None:
            raise 模拟服务器错误(f'llm-mock-server：{名称} 必须是至少 {最小} 的整数')
        raise 模拟服务器错误(f'llm-mock-server：{名称} 必须是 {最小} 到 {最大} 之间的整数')
    return 值


def 解析选项(选项:dict)->dict:
    '解析并校验服务器选项'
    # 数值先卡在端口、分片和定时器允许的范围内
    主机=选项.get('host') or '127.0.0.1'
    端口=有界整数('port',选项.get('port',0),0,65_535)
    分片大小=有界整数('chunkSize',选项.get('chunkSize',8),1)
    分片延迟=有界整数('chunkDelayMs',选项.get('chunkDelayMs',25),0,模拟LLM定时器延迟上限毫秒)
    断开延迟=有界整数('disconnectDelayMs',选项.get('disconnectDelayMs',10),0,模拟LLM定时器延迟上限毫秒)
    重试等待=有界整数('retryAfterMs',选项.get('retryAfterMs',1_000),1,模拟LLM定时器延迟上限毫秒)
    if 'randomSeed' not in 选项:
        种子源=int.from_bytes(os.urandom(4),'little')
    else:
        种子源=选项['randomSeed']
    随机种子=有界整数('randomSeed',种子源,0,0xffff_ffff)

    # 主机、序列、密钥和文案都不能是空的
    成功文本=选项.get('successText') or 默认成功文本
    部分文本=选项.get('partialText') or 默认部分文本
    推理文本=选项.get('reasoningText') or 默认推理文本
    工具名=选项.get('toolName') or 'mock_tool'
    工具参数=选项.get('toolArguments') or '{"value":"mock"}'
    序列=选项.get('sequence')
    if 主机=='':
        raise 模拟服务器错误('llm-mock-server: host 不能为空')
    if not 序列:
        raise 模拟服务器错误('llm-mock-server: sequence 不能为空')
    末项=序列[-1]
    if 选项.get('apiKey')=='':
        raise 模拟服务器错误('llm-mock-server: apiKey 不能为空')
    if 成功文本=='' or 部分文本=='' or 推理文本=='' or 工具名=='':
        raise 模拟服务器错误('llm-mock-server: successText/partialText/reasoningText/toolName 不能为空')
    if 选项.get('requestId')=='':
        raise 模拟服务器错误('llm-mock-server: requestId 不能为空')
    try:
        json.loads(工具参数)
    except json.JSONDecodeError:
        raise 模拟服务器错误('llm-mock-server: toolArguments 必须是合法 JSON')

    # 随机权重只留下已知行为里的正数，再收成启动用的选项
    配置权重=选项.get('randomWeights') or 默认模拟LLM随机权重
    随机权重=[]
    for 行为,权重 in 配置权重.items():
        if 行为 not in 具体行为集:
            raise 模拟服务器错误(f'llm-mock-server：randomWeights 含有未知的具体行为 {行为!r}')
        if not isinstance(权重,(int,float)) or isinstance(权重,bool) or 权重<0:
            raise 模拟服务器错误(f'llm-mock-server: random weight for {行为} must be a non-negative finite number')
        if 权重>0:
            随机权重.append((行为,权重))
    if len(随机权重)==0:
        raise 模拟服务器错误('llm-mock-server: randomWeights 必须至少有一个正权重')
    已解析={
        'host':主机,'port':端口,'sequence':list(序列),'lastBehavior':末项,
        'repeatLast':选项.get('repeatLast') or False,'randomSeed':随机种子,
        'randomWeights':随机权重,'successText':成功文本,'partialText':部分文本,
        'reasoningText':推理文本,'chunkSize':分片大小,'chunkDelayMs':分片延迟,
        'disconnectDelayMs':断开延迟,'retryAfterMs':重试等待,'toolName':工具名,
        'toolArguments':工具参数,
    }
    if 'apiKey' in 选项 and 选项['apiKey'] is not None:
        已解析['apiKey']=选项['apiKey']
    if 'requestId' in 选项 and 选项['requestId'] is not None:
        已解析['requestId']=选项['requestId']
    if 'onEvent' in 选项 and 选项['onEvent'] is not None:
        已解析['onEvent']=选项['onEvent']
    return 已解析


def 发出(选项:dict,事件:dict):
    '通知观察者；观察者失败不改线上行为'
    if 'onEvent' not in 选项:
        return
    观察=选项['onEvent']
    try:
        观察(事件)
    except Exception:
        return


def 切分文本(文本:str,码点数:int)->list:
    '按 Unicode 码点切分文本'
    码点列表=list(文本)
    return [''.join(码点列表[索引:索引+码点数]) for 索引 in range(0,len(码点列表),码点数)]


def 结束记录(选项:dict,记录:dict,结局:str):
    '写入结局并发出 result 事件'
    if 记录.get('outcome') is not None:
        return
    记录['outcome']=结局
    发出(选项,{
        'type':'result','attempt':记录['attempt'],'scriptBehavior':记录['scriptBehavior'],
        'behavior':记录['behavior'],'outcome':结局,'chunksSent':记录['chunksSent'],
    })


def 写入SSE(记录:dict,写出:可调用,载荷:object):
    '写一条 data 事件'
    正文=载荷 if isinstance(载荷,str) else 紧凑json编码(载荷)
    写出(f'data: {正文}\n\n'.encode('utf-8'))
    记录['chunksSent']+=1


def 写入完成哨兵(记录:dict,写出:可调用):
    '写结束哨兵'
    写入SSE(记录,写出,'[DONE]')


def 终止分片(原因:str,输出令牌:int)->dict:
    '构造终止分片载荷'
    return {
        'choices':[{'index':0,'delta':{'content':''},'finish_reason':原因}],
        'usage':{'prompt_tokens':3,'completion_tokens':输出令牌},
    }


def 带种子随机(种子:int)->可调用:
    '返回 [0,1) 随机函数'
    状态=[种子&0xffffffff]
    def 抽()->float:
        '一步混合'
        状态[0]=(状态[0]+0x6d2b79f5)&0xffffffff
        混合=状态[0]
        混合=(混合^(混合>>15))*(混合|1)&0xffffffff
        混合^=(混合+((混合^(混合>>7))*(混合|61)&0xffffffff))&0xffffffff
        return ((混合^(混合>>14))&0xffffffff)/0x100000000
    return 抽


def 按权重抽行为(权重表:list,随机:可调用)->str:
    '按相对权重抽取具体行为'
    总=sum(项[1] for 项 in 权重表)
    抽签=随机()*总
    for 行为,权重 in 权重表:
        if 抽签<权重:
            return 行为
        抽签-=权重
    return 权重表[-1][0]


def 工具调用分片(选项:dict)->list:
    '构造两段工具调用增量'
    中点=max(1,len(选项['toolArguments'])//2)
    return [
        {'choices':[{'index':0,'delta':{'tool_calls':[{
            'index':0,'id':'mock-call-1','type':'function',
            'function':{'name':选项['toolName'],'arguments':选项['toolArguments'][:中点]},
        }]},'finish_reason':None}]},
        {'choices':[{'index':0,'delta':{'tool_calls':[{
            'index':0,'function':{'arguments':选项['toolArguments'][中点:]},
        }]},'finish_reason':None}]},
    ]


def 启动模拟LLM服务器(选项:dict)->dict:
    '启动本地 chat-completions 服务器，每个已接受请求消费一个配置行为'
    已解析=解析选项(选项)
    请求列表=[]
    随机=带种子随机(已解析['randomSeed'])
    游标=[0]
    活动连接=set()

    def 选行为()->dict:
        '消费脚本并解析具体行为'
        索引=游标[0]
        游标[0]=索引+1
        选中=已解析['sequence'][索引] if 索引<len(已解析['sequence']) else None
        if 选中 is None:
            脚本行为=已解析['lastBehavior'] if 已解析['repeatLast'] else 'script_exhausted'
        else:
            脚本行为=选中
        行为=按权重抽行为(已解析['randomWeights'],随机) if 脚本行为=='random' else 脚本行为
        return {'scriptBehavior':脚本行为,'behavior':行为}

    class 处理器(基处理器):
        '处理单个 HTTP 请求'
        def log_message(自身,_格式:object,*_参数:object):
            '抑制默认访问日志'
            return

        def do_POST(自身):
            '处理 chat-completions POST'
            自身._处理()

        def do_GET(自身):
            '非 POST 一律 405'
            自身.send_response(405)
            自身.send_header('Allow','POST')
            自身.end_headers()

        def _写头(自身,状态:int,头表:dict|None=None,内容类型:str|None=None):
            '写状态与头'
            自身.send_response(状态)
            if 内容类型 is not None:
                自身.send_header('Content-Type',内容类型)
            for 键,值 in (头表 or {}).items():
                自身.send_header(键,值)
            自身.end_headers()

        def _开SSE(自身,内容类型:str='text/event-stream; charset=utf-8'):
            '写 SSE 头'
            自身._写头(200,{'Cache-Control':'no-cache','Connection':'keep-alive'},内容类型)

        def _写出(自身,数据:bytes):
            '写响应体'
            自身.wfile.write(数据)
            自身.wfile.flush()

        def _HTTP错误(自身,记录:dict,状态:int,消息:str,码:str,类型名:str='mock_error'):
            '写 JSON 错误并结束记录'
            头表={'Content-Type':'application/json'}
            if 记录['behavior']=='rate_limit':
                头表['Retry-After']=str((已解析['retryAfterMs']+999)//1000)
            if 'requestId' in 已解析:
                头表['X-Request-Id']=已解析['requestId']
            正文=紧凑json编码({'error':{'message':消息,'type':类型名,'code':码}})
            自身._写头(状态,头表)
            自身._写出(正文.encode('utf-8'))
            结束记录(已解析,记录,'completed')

        def _流文本(自身,记录:dict,文本:str,延迟毫秒:int):
            '流式发出文本'
            for 片 in 切分文本(文本,已解析['chunkSize']):
                写入SSE(记录,自身._写出,{'choices':[{'index':0,'delta':{'content':片},'finish_reason':None}]})
                if 延迟毫秒>0:
                    time.sleep(延迟毫秒/1000)

        def _完成文本(自身,记录:dict,原因:str,延迟毫秒:int):
            '完成文本流并结束'
            自身._流文本(记录,已解析['successText'],延迟毫秒)
            写入SSE(记录,自身._写出,终止分片(原因,len(list(已解析['successText']))))
            写入完成哨兵(记录,自身._写出)
            结束记录(已解析,记录,'completed')

        def _断开(自身,记录:dict):
            '延迟后销毁连接'
            if 已解析['disconnectDelayMs']>0:
                time.sleep(已解析['disconnectDelayMs']/1000)
            结束记录(已解析,记录,'reset')
            自身.close_connection=True
            try:
                自身.connection.close()
            except Exception:
                return

        def _执行行为(自身,记录:dict):
            '按行为分支执行'
            # 脚本耗尽或连接重置时，响应头还没写就结束
            行为=记录['behavior']
            if 行为=='script_exhausted':
                自身._HTTP错误(记录,500,'mock script exhausted','MOCK_SCRIPT_EXHAUSTED')
            elif 行为=='connection_reset':
                结束记录(已解析,记录,'reset')
                自身.close_connection=True
                try:
                    自身.connection.close()
                except Exception:
                    return

            # 这些行为先打开 SSE，再把流写残、写空或写坏
            elif 行为=='stream_disconnect':
                自身._开SSE()
                自身._断开(记录)
            elif 行为=='empty':
                自身._开SSE()
                写入SSE(记录,自身._写出,终止分片('stop',0))
                写入完成哨兵(记录,自身._写出)
                结束记录(已解析,记录,'completed')
            elif 行为=='empty_body':
                自身._开SSE()
                结束记录(已解析,记录,'completed')
            elif 行为=='stream_eof':
                自身._开SSE()
                写入SSE(记录,自身._写出,{'choices':[{'index':0,'delta':{'role':'assistant'},'finish_reason':None}]})
                结束记录(已解析,记录,'completed')
            elif 行为=='partial_eof':
                自身._开SSE()
                自身._流文本(记录,已解析['partialText'],0)
                结束记录(已解析,记录,'completed')
            elif 行为=='partial_disconnect':
                自身._开SSE()
                自身._流文本(记录,已解析['partialText'],已解析['chunkDelayMs'])
                自身._断开(记录)
            elif 行为=='stall':
                自身._开SSE()
                结束记录(已解析,记录,'stalled')
                活动连接.add(自身)
            elif 行为=='malformed_json':
                自身._开SSE()
                写入SSE(记录,自身._写出,'{not-json')
                写入完成哨兵(记录,自身._写出)
                结束记录(已解析,记录,'completed')
            elif 行为=='malformed_event':
                自身._开SSE()
                写入SSE(记录,自身._写出,{'choices':[None]})
                写入完成哨兵(记录,自身._写出)
                结束记录(已解析,记录,'completed')
            elif 行为=='wrong_content_type':
                自身._开SSE('application/json')
                自身._完成文本(记录,'stop',0)

            # 限流、鉴权、配额和上下文溢出走 HTTP 错误状态
            elif 行为=='rate_limit':
                自身._HTTP错误(记录,429,'mock rate limit','rate_limit')
            elif 行为=='server_error':
                自身._HTTP错误(记录,500,'mock server error','server_error')
            elif 行为=='service_unavailable':
                自身._HTTP错误(记录,503,'mock service unavailable','service_unavailable')
            elif 行为=='auth_error':
                自身._HTTP错误(记录,401,'mock authentication failed','invalid_api_key')
            elif 行为=='invalid_request':
                自身._HTTP错误(记录,400,'mock invalid request','invalid_request')
            elif 行为=='context_overflow':
                自身._HTTP错误(记录,400,'模拟输入超过模型上下文窗口','context_length_exceeded','invalid_request_error')
            elif 行为=='quota_exceeded':
                自身._HTTP错误(记录,429,'mock insufficient quota','insufficient_quota')

            # 成功时补完正文。推理和工具调用在正文前先写自己的增量
            elif 行为=='success':
                自身._开SSE()
                自身._完成文本(记录,'stop',0)
            elif 行为=='reasoning_success':
                自身._开SSE()
                for 片 in 切分文本(已解析['reasoningText'],已解析['chunkSize']):
                    写入SSE(记录,自身._写出,{'choices':[{'index':0,'delta':{'reasoning_content':片},'finish_reason':None}]})
                自身._完成文本(记录,'stop',0)
            elif 行为=='tool_call_success':
                自身._开SSE()
                for 片 in 工具调用分片(已解析):
                    写入SSE(记录,自身._写出,片)
                写入SSE(记录,自身._写出,终止分片('tool_calls',2))
                写入完成哨兵(记录,自身._写出)
                结束记录(已解析,记录,'completed')
            elif 行为=='max_tokens':
                自身._开SSE()
                自身._完成文本(记录,'length',0)
            elif 行为=='slow_success':
                自身._开SSE()
                自身._完成文本(记录,'stop',已解析['chunkDelayMs'])

        def _处理(自身):
            '鉴权、读体、选行为并执行'
            # 路径不是补全，或 Bearer 不对，就直接回错
            路径=自身.path.split('?',1)[0]
            if not 路径.endswith('/chat/completions'):
                自身.send_response(404)
                自身.end_headers()
                return
            授权=自身.headers.get('Authorization')
            if 'apiKey' in 已解析 and 授权!=f"Bearer {已解析['apiKey']}":
                自身._写头(401,内容类型='application/json')
                自身._写出(紧凑json编码({'error':{'message':'无效的模拟 Bearer 令牌','code':'invalid_api_key'}}).encode('utf-8'))
                return

            # 正文读完才消费脚本里的下一种行为
            长度=int(自身.headers.get('Content-Length') or 0)
            原始=自身.rfile.read(长度) if 长度>0 else b''
            try:
                体=json.loads(原始.decode('utf-8')) if 原始 else None
            except (json.JSONDecodeError,UnicodeDecodeError):
                自身._写头(400,内容类型='application/json')
                自身._写出(紧凑json编码({'error':{'message':'请求正文必须是合法 JSON','code':'invalid_json'}}).encode('utf-8'))
                return
            选中=选行为()
            记录={
                'attempt':len(请求列表)+1,'scriptBehavior':选中['scriptBehavior'],
                'behavior':选中['behavior'],'path':路径,
                'headers':dict(自身.headers.items()),'body':体,'chunksSent':0,
            }
            请求列表.append(记录)
            发出(已解析,{
                'type':'request','attempt':记录['attempt'],
                'scriptBehavior':记录['scriptBehavior'],'behavior':记录['behavior'],'path':路径,
            })

            # 行为自己抛错时，头已经发出就拆连接，否则回 500
            try:
                自身._执行行为(记录)
            except Exception as 错误:
                结束记录(已解析,记录,'server_error')
                if 自身.headers_sent:
                    try:
                        自身.connection.close()
                    except OSError:
                        return
                    return
                自身._写头(500,内容类型='application/json')
                自身._写出(紧凑json编码({'error':{'message':'模拟服务器处理器失败','code':'MOCK_HANDLER_FAILED'}}).encode('utf-8'))
                raise 错误

    服务器=线程HTTP服务器((已解析['host'],已解析['port']),处理器)
    线程=threading.Thread(target=服务器.serve_forever,daemon=True)
    线程.start()
    主机,端口号=服务器.server_address[:2]
    广告主机=f'[{主机}]' if ':' in str(主机) and not str(主机).startswith('[') else 主机#IPv6 括号
    关闭锁=threading.Lock()
    已关闭=False

    def 关闭():
        '停止接受并强制关闭停滞连接'
        nonlocal 已关闭
        with 关闭锁:
            if 已关闭:
                return
            已关闭=True
            for 连接 in list(活动连接):
                try:
                    连接.connection.close()
                except OSError:#客户端已经断开，收尾失败不影响服务器关闭
                    pass
            活动连接.clear()
            服务器.shutdown()
            服务器.server_close()
            线程.join(timeout=5)

    return {
        'baseURL':f'http://{广告主机}:{端口号}',
        'port':端口号,
        'randomSeed':已解析['randomSeed'],
        'requests':请求列表,
        'close':关闭,
    }
