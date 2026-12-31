'工具桥接：发现 MCP 工具，以确定性的服务器限定公开名注册到框架工具运行时，并在服务器工具列表变化时再同步'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 紧凑json编码,摘要十六进制,严格解码base64
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ...内核.工具 import 工具定义,外部声明,工具定义工具
lazy from ...类型化远程调用.协议 import 线模式校验
lazy from ...附件.附件 import 图像准入错误
lazy from .异常 import MCP错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...附件.附件 import 附件插件

__all__=['公开工具名','同步工具']

公开名最大长度=64
非法名字符=re.compile(r'[^A-Za-z0-9_-]+',re.ASCII)
哈希长度=12
图像媒体类型=('image/png','image/jpeg','image/webp','image/gif')
规范base64=re.compile(r'^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?\Z')

def 公开工具名(服务器名:str,原始名:str)->str:
    '由服务器名与原始工具名生成确定性公开名；干净时为 mcp__<server>__<raw>'
    拼接='mcp__'+服务器名+'__'+原始名
    归一=非法名字符.sub('_',拼接,count=0)
    if 归一==拼接 and len(归一)<=公开名最大长度:
        return 归一
    摘要=摘要十六进制(服务器名+'\0'+原始名)[:哈希长度]
    前缀预算=公开名最大长度-哈希长度-1
    return 归一[:前缀预算]+'_'+摘要

def 无缓存列出工具(客户端:object,游标:object=None)->dict:
    '列出工具且不改动 SDK 每页输出校验器缓存。客户端为当前世代'
    if 游标 is None:
        return 客户端.请求({'method':'tools/list'})
    return 客户端.请求({'method':'tools/list','params':{'cursor':游标}})
def 无缓存调用工具(客户端:object,原始名:str,参数:object)->object:
    '调用工具且不让 SDK 预先校验桥接可能不支持的输出模式'
    return 客户端.请求({'method':'tools/call','params':{'name':原始名,'arguments':参数}})

def 服务器声明工具(客户端:object)->bool:
    '远程：capabilities.tools 缺席则不同步工具表'
    if 客户端.会话 is None:
        return True
    能力=客户端.会话.get_server_capabilities()
    if 能力 is None:
        return False
    return 能力.tools is not None

def 同步工具(客户端:object,上下文:上下文,选项:dict,上一代:dict)->dict:
    '两阶段交换：先获取并构建下一代定义，成功后再拆除上一代并注册本代'
    服务器名=选项['serverName']
    定义表={}

    # 没声明工具能力时，卸掉上一代后停住
    if not 服务器声明工具(客户端):
        for 注销 in 上一代.values():
            注销()
        return {}

    # 公开名撞车当时就失败，这时还不拆上一代
    for 工具 in 列出全部工具(客户端,服务器名):
        公开名=公开工具名(服务器名,工具['name'])
        if 公开名 in 定义表:
            raise MCP错误(f'mcp-client（{服务器名}）：服务器把工具「{工具["name"]}」列了多次，工具列表无效')
        执行块=工具['execution'] if 'execution' in 工具 else None
        执行支持=执行块['taskSupport'] if 执行块 is not None and 'taskSupport' in 执行块 else None
        原始名=工具['name']
        def 调(参数:object,执行上下文:object,原始:str=原始名)->object:
            '用原始名发出 tools/call'
            return 无缓存调用工具(客户端,原始,参数)
        定义表[公开名]=创建mcp工具定义(上下文,{
            'name':公开名,
            'rawName':原始名,
            'description':工具['description'] if 'description' in 工具 and 工具['description'] is not None else '',
            'inputSchema':工具['inputSchema'] if 'inputSchema' in 工具 else None,
            'outputSchema':工具['outputSchema'] if 'outputSchema' in 工具 else None,
            'taskRequired':执行支持=='required',
            'call':调,
        })

    # 本代登记失败就先撤掉刚挂上的，再按选项决定抛不抛
    for 注销 in 上一代.values():
        注销()
    本代={}
    try:
        for 公开名,定义 in 定义表.items():
            本代[公开名]=上下文.tools.登记定义(定义)
    except Exception as 错误:
        for 注销 in 本代.values():
            注销()
        上下文.日志.错误(f'mcp-client（{服务器名}）：工具登记失败，没有登记任何工具：{错误}')
        if 选项['registrationFailure']=='throw':
            raise 错误
        return {}
    return 本代


def 列出全部工具(客户端:object,服务器名:str)->list:
    '跟完 tools/list 的续页，返回去重后的全部工具'
    工具列表=[]
    见过的游标=set()
    游标=None
    while True:
        响应=无缓存列出工具(客户端,游标)
        工具列表.extend(响应['tools'] if 'tools' in 响应 else [])
        游标=响应['nextCursor'] if 'nextCursor' in 响应 else None
        if 游标 is None:
            return 工具列表
        if 游标 in 见过的游标:
            raise MCP错误(f'mcp-client（{服务器名}）：服务器重复了 tools/list 的续页游标，工具列表无效')
        见过的游标.add(游标)

def 受支持输出模式(候选:object)->object|None:
    '保留受支持的已声明模式；不受支持的 MCP 词表退回无模式'
    if 候选 is None:
        return None
    try:
        线模式校验.断言受支持(候选)
        return 候选
    except Exception:
        return None

def 构建输出(原始名:str,结构化模式:object)->dict:
    '构建规范结果模式以及现有 Native 文本投影'
    def 渲染(_参数:object,结果值:dict)->list:
        '抽出文本成单个文本块'
        内容=结果值['content'] if 'content' in 结果值 else []
        return [{'type':'text','text':内容投影工具.抽出文本(内容,原始名)}]
    必填=['content']
    if 结构化模式 is not None:
        必填.append('structuredContent')
    return {
        'schema':{
            'type':'object',
            'properties':{
                'content':{'type':'array','items':{}},
                'structuredContent':结构化模式 if 结构化模式 is not None else {},
            },
            'required':必填,
            'additionalProperties':False,
        },
        'render':渲染,
    }

def 创建mcp工具定义(上下文:上下文,选项:dict)->工具定义:
    '把上游 MCP 工具接到规范值与耐久图像内容。登记、寿命、期限与传输由调用方持有。'
    最终器=创建内容最终器()
    输入模式=选项['inputSchema']
    结构化模式=受支持输出模式(选项['outputSchema'] if 'outputSchema' in 选项 else None)
    输出=构建输出(选项['rawName'],结构化模式)
    输出模式=输出['schema']
    if 输入模式 is not None:
        线模式校验.断言受支持(输入模式)
    线模式校验.断言受支持(输出模式)
    执行=创建执行器(上下文,选项)
    定义=工具定义工具.构造外部定义(
        选项['name'],
        选项['description'],
        执行,
        外部声明(
            参数模式=输入模式 if 输入模式 is not None else {'type':'object'},
            校验参数=lambda 值: 线模式校验.校验值(输入模式,值,'') if 输入模式 is not None else (),
            校验输出=lambda 值: 线模式校验.校验值(输出模式,值,'value'),
        ),
        渲染=输出['render'],
        投影内容=最终器,
        最终化内容=最终器,
    )
    return 定义

def 创建内容最终器()->可调用:
    '仅在执行值与回退内容仍是本代投影时替换为图像富化内容'
    def 最终内容(执行:object,结果:dict)->object:
        '规范结果上的内容投影。执行是工具执行对象，结果为物化字典'
        投影=获取内部数据(执行,'工具桥接.投影',None)
        if 投影 is None:
            return None
        设置内部数据(执行,'工具桥接.投影',None)
        if 'isError' in 结果 and 结果['isError'] is True:
            return None
        if 'value' not in 结果 or 结果['value']!=投影['value']:
            return None
        if 'content' not in 结果 or 结果['content']!=投影['fallback']:
            return None
        return 投影['content']
    return 最终内容

def 创建执行器(上下文:上下文,选项:dict)->可调用:
    '调用方持有的原始结果回调，再准备规范内容'
    原始名=选项['rawName']
    要求任务式=选项['taskRequired'] if 'taskRequired' in 选项 else False
    def 执行(参数:object,执行上下文:object)->dict:
        '调用 MCP 工具并把结果规范成 content/structuredContent'
        if 要求任务式:
            raise MCP错误(f'工具「{原始名}」要求按任务执行，这个桥接不支持')
        参数对象=参数 if isinstance(参数,dict) else {}
        结果=选项['call'](参数对象,执行上下文)
        内容=结果['content'] if 'content' in 结果 else None
        if not isinstance(内容,list):
            if 'toolResult' in 结果:
                文本=紧凑json编码(结果['toolResult'])
            else:
                文本='(no output)'
            if 'isError' in 结果 and 结果['isError'] is True:
                raise MCP错误(文本)
            规范={'content':[{'type':'text','text':文本}]}
            if 'structuredContent' in 结果 and 结果['structuredContent'] is not None:
                规范['structuredContent']=结果['structuredContent']
            return 规范
        文本=内容投影工具.抽出文本(内容,原始名)
        if 'isError' in 结果 and 结果['isError'] is True:
            raise MCP错误(文本)
        规范={'content':内容}
        if 'structuredContent' in 结果 and 结果['structuredContent'] is not None:
            规范['structuredContent']=结果['structuredContent']
        if 含图像(内容):
            回退=[{'type':'text','text':内容投影工具.抽出文本(内容,原始名)}]
            设置内部数据(执行上下文,'工具桥接.投影',{'value':规范,'fallback':回退,'content':准备图像投影(上下文,执行上下文,内容,原始名)})
        return 规范
    return 执行

def 含图像(内容:list)->bool:
    '未信任的 MCP 内容数组是否含声明的图像块'
    for 内容块 in 内容:
        if isinstance(内容块,dict) and 'type' in 内容块 and 内容块['type']=='image':
            return True
    return False

def 解码图像(图像块:dict)->dict:
    '解码一帧投影图像，不接受 base64 别名。块为 dict'
    媒体=图像块['mimeType'] if 'mimeType' in 图像块 else None
    if 媒体 not in 图像媒体类型:
        raise MCP错误('声明的媒体类型不是 PNG、JPEG、WebP 或 GIF')
    数据=图像块['data'] if 'data' in 图像块 else None
    if not isinstance(数据,str) or 规范base64.match(数据) is None:
        raise MCP错误('图像数据不是规范的 base64')
    try:
        字节=严格解码base64(数据)
    except ValueError:
        raise MCP错误('图像数据不是规范的 base64')
    return {'data':字节,'mediaType':媒体}

def 解析图像准入(上下文:上下文,执行:object)->附件插件:
    '解析当前模型路由与耐久存储；需正向图像能力证明'
    附件=上下文.获取服务('attachments')
    if 附件 is None:
        raise MCP错误('没有挂载附件存储')
    智能体=执行.智能体
    头=智能体.session.请求头() if 智能体 is not None else None
    路由=头['config'] if 头 is not None and 'config' in 头 else None
    提供方=None
    模型=None
    if 路由 is not None:
        提供方=路由['provider'] if 'provider' in 路由 else None
        模型=路由['model'] if 'model' in 路由 else None
    if 提供方 is None and 智能体 is not None:
        提供方=智能体.options['provider'] if 'provider' in 智能体.options else None
    if 模型 is None and 智能体 is not None:
        模型=智能体.options['model'] if 'model' in 智能体.options else None
    语言模型=上下文.获取服务('llm')
    if 提供方 is None or 模型 is None or 语言模型 is None:
        raise MCP错误('当前模型路由无法确定')
    try:
        信息=语言模型.解析模型信息(提供方,模型)
    except Exception:
        raise MCP错误('当前模型路由无法核对')
    模态=信息.输入模态
    if 模态 is None or 'image' not in 模态:
        raise MCP错误(f'模型「{模型}」没有声明图像输入')
    return 附件

def 默认图像投影(图像块:dict,_下标:int)->dict:
    '未准入到耐久模型上下文的图像占位'
    return {'type':'text','text':内容投影工具.图像诊断(图像块,'此结果未进入持久的模型上下文')}

class 内容投影工具:
    'MCP 内容到核心内容词表的投影、文本抽出与图像诊断'
    @staticmethod
    def 图像诊断(图像块:dict,原因:str)->str:
        '未准入图像块的稳定诊断文本。块为 dict'
        媒体=图像块['mimeType'] if 'mimeType' in 图像块 and 图像块['mimeType'] is not None else '未知媒体类型'
        return f'[图像不可用：{媒体}；{原因}；原始图像数据仍可供程序调用方使用]'

    @staticmethod
    def 抽出文本(mcp内容:list,工具名:str)->str:
        '从 MCP 内容数组抽出文本成单个字符串'
        内容=内容投影工具.投影内容(mcp内容,工具名)
        return '\n'.join(文本块['text'] for 文本块 in 内容)

    @staticmethod
    def 投影内容(mcp内容:list,工具名:str,图像:可调用=默认图像投影)->list:
        '把有序 MCP 块投影到核心内容词表。文本游程按换行合并；图像在原位切开'
        投影结果=[]
        文本=[]
        def 冲文本():
            '把未冲刷的文本游程收成一块'
            if len(文本)==0:
                return
            投影结果.append({'type':'text','text':'\n'.join(文本)})
            文本.clear()

        # 音频、内嵌资源和未知类型收成占位，原始数据不进模型
        for 下标,值 in enumerate(mcp内容):
            if not isinstance(值,dict):
                文本.append('[unsupported MCP content block: expected an object]')
                continue
            类型=值['type'] if 'type' in 值 else None
            if 类型=='text':
                if 'text' in 值 and 值['text'] is not None:
                    文本.append(值['text'])
            elif 类型=='image':
                冲文本()
                投影结果.append(图像(值,下标))
            elif 类型=='resource_link':
                if 'name' not in 值 or 值['name'] is None or 'uri' not in 值 or 值['uri'] is None:
                    文本.append('[resource link unavailable: the MCP block is missing its name or URI]')
                else:
                    文本.append('资源链接：'+str(值['name'])+'（'+str(值['uri'])+'）')
            elif 类型=='audio':
                媒体=值['mimeType'] if 'mimeType' in 值 and 值['mimeType'] is not None else '未知媒体类型'
                文本.append('[audio result unsupported: '+str(媒体)+'; raw audio data remains available to programmatic callers]')
            elif 类型=='resource':
                文本.append('[embedded resource unsupported; raw resource data remains available to programmatic callers]')
            else:
                文本.append('[unsupported MCP content type: '+str(类型)+']')
        冲文本()
        if len(投影结果)>0:
            return 投影结果
        return [{'type':'text','text':'('+工具名+' returned no model-visible content)'}]

def 准备图像投影(上下文:上下文,执行:object,内容:list,工具名:str)->list:
    '解码、预检并耐久保存一次 MCP 结果的有序图像批次。任一拒绝则全部图像投影为文本'
    解码结果=[]
    校验错误={}
    图像下标=[]

    # 逐张解码并记下失败，这一轮不中途停下
    for 下标,值 in enumerate(内容):
        if not isinstance(值,dict) or 'type' not in 值 or 值['type']!='image':
            continue
        图像下标.append(下标)
        try:
            解码结果.append(解码图像(值))
        except MCP错误 as 错误:
            校验错误[下标]=str(错误)

    # 解码有失败就整批改成文本，准入通过后才整批保存
    if len(校验错误)>0:
        def 无效图(图像块:dict,下标:int)->dict:
            '校验失败时每张图都投影为文本'
            原因=校验错误[下标] if 下标 in 校验错误 else '同一结果中的另一张图片无效'
            return {'type':'text','text':内容投影工具.图像诊断(图像块,原因)}
        return 内容投影工具.投影内容(内容,工具名,无效图)
    try:
        附件=解析图像准入(上下文,执行)
    except MCP错误 as 错误:
        原因=str(错误)
        def 无准入(图像块:dict,_下标:int)->dict:
            '路由或存储未就绪时全部图像投影为文本'
            return {'type':'text','text':内容投影工具.图像诊断(图像块,原因)}
        return 内容投影工具.投影内容(内容,工具名,无准入)
    try:
        引用表=附件.保存图像批次(解码结果)
        按下标={}
        for 偏移,下标 in enumerate(图像下标):
            按下标[下标]=引用表[偏移]
        def 已保存(_图像块:dict,下标:int)->dict:
            '按原位插入耐久图像引用'
            return {'type':'image','attachment':按下标[下标].转字典()}
        return 内容投影工具.投影内容(内容,工具名,已保存)
    except Exception as 错误:
        if isinstance(错误,图像准入错误):
            原因='图像准入拒绝了该结果：'+str(错误)
        else:
            原因='持久图像存储拒绝了该结果'
        def 存储拒绝(图像块:dict,_下标:int)->dict:
            '耐久存储拒绝时全部图像投影为文本'
            return {'type':'text','text':内容投影工具.图像诊断(图像块,原因)}
        return 内容投影工具.投影内容(内容,工具名,存储拒绝)
