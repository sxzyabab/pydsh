'把读者请求分到所有者自己的 Connection 和网关。资源记在查看者生命周期上'
from __future__ import annotations
import json
import os
import sys
from .....基础设施.通用工具 import 当前毫秒
from dataclasses import dataclass as 数据类
from urllib.parse import unquote,urlsplit,urlunsplit
from ...查看者通道 import 构造只读拒绝回答,获取查看者请求目标
from ...读取预算 import 流批量上限
from ..分叉.分叉策略 import 分叉决定
from ..线路json import 是记录
from .查看者生命周期 import 同一行动者
from .查看者访问策略 import 源写不可用

__all__=['请求的操作标识','请求的关联标识','请求的边界','请求的会话标识','请求的地址会话','创建查看者派发']

@数据类(frozen=True)
class 查看者流:
    '一条已经打开、还在往外吐帧的查看者流'
    分享号:str
    流标识:object
    行动者:object
    端点:object
    帧表:list
    下标:int
    上次轮询时刻:float
    迭代器:object=None

@数据类(frozen=True)
class 流预留:
    '还没打开的流占位'
    分享号:str
    行动者:object

@数据类(frozen=True)
class 查看者分派:
    '回答入口和内部调用'
    回答:object
    分派调用:object

顶层文件=('manifest.webmanifest','favicon.svg','favicon-dark.svg')

def 请求的操作标识(信封:object)->str|None:
    '显式 operationId 优先，否则用 rpcId。不读边界'
    请求=获取查看者请求目标(信封)
    显式=None if 请求 is None else 请求.get('operationId')
    if isinstance(显式,str) and 显式!='':
        return 显式
    if not 是记录(信封):
        return None
    关联=信封.get('rpcId')
    if isinstance(关联,str) and 关联!='':
        return 'rpc:'+关联
    return None

def 请求的关联标识(信封:object)->str|None:
    if not 是记录(信封):
        return None
    关联=信封.get('rpcId')
    if isinstance(关联,str) and 关联!='':
        return 关联
    return None

def 请求的边界(正文:object)->int|None:
    '非负整数。别的写法当成没写'
    请求=获取查看者请求目标(正文)
    if 请求 is None:
        return None
    边界值=请求.get('atSeq')
    if isinstance(边界值,bool) or not isinstance(边界值,int) or 边界值<0:
        return None
    return 边界值

def 请求的会话标识(信封:object)->str|None:
    请求=获取查看者请求目标(信封)
    会话=None if 请求 is None else 请求.get('sessionId')
    if isinstance(会话,str) and 会话!='':
        return 会话
    return None

def 请求的地址会话(信封:object)->str|None:
    请求=获取查看者请求目标(信封)
    地址=None if 请求 is None else 请求.get('address')
    if not 是记录(地址) or 地址.get('kind')!='session':
        return None
    会话=地址.get('sessionId')
    if isinstance(会话,str) and 会话!='':
        return 会话
    return None

def 规范化路径(路径:str)->tuple:
    '去掉 ./ 和查询之外的花样。解析不了就原样转发'
    try:
        分段=urlsplit('http://liveshare.invalid'+路径 if 路径.startswith('/') else 'http://liveshare.invalid/'+路径)
    except Exception:
        return 路径,路径
    目标=urlunsplit(('', '', 分段.path, 分段.query, ''))
    if not 目标.startswith('/'):
        目标='/'+目标
    端点=分段.path[len('/api/'):] if 分段.path.startswith('/api/') else ''
    return 目标,端点

def 是源图(路径:str)->bool:
    def 命中(文本:str)->bool:
        return '.map?' in 文本 or '.map&' in 文本 or 文本.endswith('.map')
    if 命中(路径):
        return True
    try:
        return 命中(unquote(路径))
    except Exception:
        return False

def 是页面资源(路径:str)->bool:
    if 是源图(路径):
        return False
    if 路径=='' or 路径=='index.html' or 路径.startswith('assets/') or 路径.startswith('plugins/'):
        return True
    文件名=路径.split('?',1)[0]
    return 文件名 in 顶层文件

def 去掉清单链接(回答:dict)->dict:
    体=回答.get('body')
    if 回答['status']!=200 or not 是记录(体) or not isinstance(体.get('base64'),str):
        return 回答
    import base64
    try:
        文本=base64.b64decode(体['base64']).decode('utf-8')
    except Exception:
        return 回答
    行列表=[一行 for 一行 in 文本.split('\n') if 'rel="manifest"' not in 一行]
    新文本='\n'.join(行列表)
    if 新文本==文本:
        return 回答
    return {'status':200,'body':{'contentType':体.get('contentType'),'base64':base64.b64encode(新文本.encode('utf-8')).decode('ascii')}}

def 调试开着()->bool:
    return os.environ.get('LIVESHARE_DEBUG_READS')=='1'

def 留痕(依赖:object,消息:str):
    '查看者管线里的诊断。宿主上下文在依赖里，没有就只能写标准错误'
    上下文=依赖.get('ctx') if isinstance(依赖,dict) else None
    if 上下文 is not None:
        上下文.日志.警告(消息)
        return
    sys.stderr.write(消息+'\n')

def 创建查看者派发(输入:dict)->查看者分派:
    '分类并回答。分叉调用晚绑定，避开和分叉编排的循环'
    依赖=输入['deps']
    分叉=输入['fork']
    寿命=输入['lifecycle']

    def 会话于(分享标识:str)->str|None:
        读取会话=依赖.get('sharedSessionId')
        if 读取会话 is None:
            return None
        return 读取会话(分享标识)

    def 分派调用(路径:str,正文:object,分享标识:str,行动者:dict)->dict:
        #没有连接或对等就 503
        连接=依赖.get('connection')
        处理=None if 连接 is None else getattr(连接,'createSharedFetchHandler',None)
        同伴=寿命.对等(分享标识,行动者)
        if 处理 is None or 同伴 is None:
            return {'status':503,'body':{'error':'viewer-read-unavailable'}}
        处理器=处理('/api')
        原始=正文 if isinstance(正文,(bytes,str)) else json.dumps(正文).encode('utf-8')
        if isinstance(原始,str):
            原始=原始.encode('utf-8')

        #装成所有者 Connection 能吃的请求
        请求=type('请求',(),{})()
        请求.method='POST'
        请求.url='http://liveshare.internal'+路径
        请求._正文=原始
        def json方法(自身:object=None)->object:
            return json.loads(原始.decode('utf-8'))
        请求.json=json方法
        请求.headers=type('头',(),{'get':lambda 自身,头名,默认=None: 'application/json' if str(头名).lower()=='content-type' else 默认})()
        请求.signal=None

        #取回状态和 JSON 体
        发起获取=处理器['fetch'] if isinstance(处理器,dict) else 处理器.fetch
        响应=发起获取(请求,同伴)
        状态=响应['status'] if isinstance(响应,dict) else 响应.status
        正文块=响应.get('body') if isinstance(响应,dict) else getattr(响应,'body',None)
        if isinstance(正文块,list):
            拼好=b''.join(片段 if isinstance(片段,bytes) else str(片段).encode('utf-8') for 片段 in 正文块)
            try:
                载荷=json.loads(拼好.decode('utf-8'))
            except Exception:
                载荷={'error':'invalid-owner-response'}
        elif isinstance(正文块,(bytes,str)):
            文本=正文块.decode('utf-8') if isinstance(正文块,bytes) else 正文块
            try:
                载荷=json.loads(文本)
            except Exception:
                载荷={'error':'invalid-owner-response'}
        else:
            载荷=正文块 if 正文块 is not None else {'error':'invalid-owner-response'}
        return {'status':状态,'body':载荷}

    def 源写(分享标识:str,动作:str,路径:str,正文:object,行动者:dict,信号:object)->dict:
        #没有源会话就是分享不存在
        源=会话于(分享标识)
        if 源 is None:
            return {'status':403,'body':{'error':'share-not-found'}}
        先前=寿命.分享拒绝(分享标识,行动者)
        if 先前 is not None:
            return 先前
        之前=寿命.访问拒绝(分享标识,行动者,动作,源,True)
        if 之前 is not None and not isinstance(之前.get('reason'),源写不可用):
            return 之前

        #关不住才准备源会话，然后再问一次
        if 之前 is not None:
            准备好=False
            try:
                准备=依赖.get('prepareSource')
                if 准备 is not None:
                    准备(源)
                    准备好=True
            except Exception:
                准备好=False
            中途=寿命.分享拒绝(分享标识,行动者)
            if 中途 is not None:
                return 中途
            之后=寿命.访问拒绝(分享标识,行动者,动作,源,True)
            if 之后 is not None and isinstance(之后.get('reason'),源写不可用):
                体={
                    'error':'source-write-unavailable',
                    'message':'此宿主无法限制共享会话，因此不能驱动它',
                    'prepared':准备好,'session':'known',
                }
                return {'status':403,'body':体}
            if 之后 is not None:
                return 之后

        #准入通过才真正调用，回来再看一次
        寿命.刷新准入(分享标识,信号)
        拒绝=寿命.可信状态(分享标识,行动者,动作,源)
        if 拒绝 is not None:
            return 拒绝
        回答=分派调用(路径,正文,分享标识,行动者)
        事后=寿命.分享拒绝(分享标识,行动者)
        if 事后 is not None:
            return 事后
        再看=寿命.访问拒绝(分享标识,行动者,动作,源,True)
        if 再看 is not None and isinstance(再看.get('reason'),源写不可用):
            return {'status':403,'body':{'error':'source-write-unavailable','message':'这个请求进行时，共享会话不再处于限制中'}}
        return 再看 or 回答

    def 孩子写(分享标识:str,端点:str,路径:str,正文:object,行动者:dict,信号:object)->dict:
        #分享拒绝，或没有目标会话就直接调用
        拒绝=寿命.分享拒绝(分享标识,行动者)
        if 拒绝 is not None:
            return 拒绝
        目标=请求的会话标识(正文)
        if 目标 is None:
            return 分派调用(路径,正文,分享标识,行动者)
        未归属=寿命.访问拒绝(分享标识,行动者,端点,目标,False)
        if 未归属 is not None:
            return 未归属

        #提示先问分叉上限。没装上就准备冷孩子
        if 端点=='session/prompt':
            分叉表=依赖.get('forks')
            if 分叉表 is None:
                决定=分叉决定(False,'fork-ceiling-uninstalled','此宿主没有分叉登记表')
            else:
                决定=分叉表.允许提示(目标,行动者)
            要准备=(not 决定.允许) and 决定.拒绝码=='fork-ceiling-uninstalled' and 依赖.get('prepareChild') is not None
            准备后=分叉().准备冷孩子(目标,行动者,决定) if 要准备 else 决定
            事后=寿命.分享拒绝(分享标识,行动者)
            if 事后 is not None:
                return 事后
            竞态=寿命.访问拒绝(分享标识,行动者,端点,目标,False)
            if 竞态 is not None:
                return 竞态
            if not 准备后.允许:
                留痕(依赖,'[liveshare] 子会话写入被拒绝 share='+分享标识+' child='+目标+' endpoint='+路径+' code='+准备后.拒绝码+' viewer='+行动者['subjectId'])
                return {'status':403,'body':{'error':准备后.拒绝码,'message':准备后.说明}}

        #准入还在才调用
        寿命.刷新准入(分享标识,信号)
        拒绝=寿命.分享拒绝(分享标识,行动者) or 寿命.访问拒绝(分享标识,行动者,端点,目标,True)
        if 拒绝 is not None:
            return 拒绝
        return 分派调用(路径,正文,分享标识,行动者)

    def 回答调用(分享标识:str,路径:str,正文:object,行动者:dict,信号:object)->dict:
        目标,端点=规范化路径(路径)
        if 端点=='session/fork':
            return 分叉().回答分叉(分享标识,目标,正文,行动者)
        if 端点=='session/prompt':
            源=会话于(分享标识)
            if 源 is not None and 请求的会话标识(正文)==源:
                return 源写(分享标识,端点,目标,正文,行动者,信号)
            return 孩子写(分享标识,端点,目标,正文,行动者,信号)
        if 端点=='session/cancel':
            return 构造只读拒绝回答(端点)
        if 会话于(分享标识) is None:
            return {'status':404,'body':{'error':'share-not-found'}}
        拒绝=寿命.分享拒绝(分享标识,行动者)
        if 拒绝 is not None:
            return 拒绝
        回答=分派调用(目标,正文,分享标识,行动者)
        事后=寿命.分享拒绝(分享标识,行动者)
        if 事后 is not None:
            return 事后
        if 端点=='session/list':
            return 分叉().标注会话列表(回答,分享标识,行动者)
        请求会话=请求的地址会话(正文) if 端点=='session/page' else None
        谱系=None if 请求会话 is None else 分叉().谱系于(分享标识,请求会话,行动者)
        if 谱系 is None:
            return 回答
        return 分叉().带谱系回答(回答,谱系)

    def 打开流(分享标识:str,标识:object,端点:str,载荷:object,行动者:dict)->dict:
        #分享没了或网关不能开流
        if 会话于(分享标识) is None:
            return {'status':404,'body':{'error':'share-not-found'}}
        拒绝=寿命.分享拒绝(分享标识,行动者)
        if 拒绝 is not None:
            return 拒绝
        网关=依赖.get('gateway')
        if 网关 is None or not hasattr(getattr(网关,'wireStream',None),'open'):
            return {'status':503,'body':{'error':'viewer-read-unavailable'}}

        #同一条流只能是同一个读者
        现有流=寿命.流于(分享标识,标识)
        if 现有流 is not None and not 同一行动者(现有流.行动者,行动者):
            return 构造只读拒绝回答(端点)
        预留=寿命.开流中(分享标识,标识)
        if 预留 is not None and not 同一行动者(预留.行动者,行动者):
            return 构造只读拒绝回答(端点)
        if 寿命.对等(分享标识,行动者) is None:
            return {'status':503,'body':{'error':'viewer-read-unavailable'}}

        #打开后给 follow 和 control 补谱系，再登记
        预留=流预留(分享标识,行动者)
        寿命.预留打开(分享标识,标识,预留)
        try:
            流结果=网关.wireStream.open(端点,载荷,(),寿命.对等(分享标识,行动者),None)
        except Exception as 错误:
            寿命.放开预留(分享标识,标识,预留)
            留痕(依赖,'[liveshare] 查看者流打开失败 share='+分享标识+' streamId='+str(标识)+' endpoint='+端点+' cause='+str(错误))
            return {'status':200,'body':{'failure':网关.wireStream.failure(错误)}}
        寿命.放开预留(分享标识,标识,预留)
        事后=寿命.分享拒绝(分享标识,行动者)
        if 事后 is not None:
            return 事后
        帧=流结果 if isinstance(流结果,list) else list(流结果) if hasattr(流结果,'__iter__') and not isinstance(流结果,(str,bytes,dict)) else [流结果]
        if 端点 in ('session/follow','session/control'):
            请求会话=请求的地址会话(载荷) if 端点=='session/follow' else None
            def 取谱系(目标:str)->object:
                '这一帧里某个会话的谱系'
                return 分叉().谱系于(分享标识,目标,行动者)
            帧=分叉().带谱系帧(帧,端点,请求会话,取谱系)
        寿命.登记流(查看者流(分享标识,标识,行动者,端点,帧,0,当前毫秒()))
        if 调试开着():
            留痕(依赖,'[liveshare] 查看者流已打开 share='+分享标识+' streamId='+str(标识)+' endpoint='+端点)
        return {'status':200,'body':{'opened':True}}

    def 下一帧(分享标识:str,标识:object,行动者:dict)->dict:
        流=寿命.流于(分享标识,标识)
        if 流 is None or 依赖.get('gateway') is None:
            if 调试开着():
                留痕(依赖,'[liveshare] 查看者流不存在 share='+分享标识+' streamId='+str(标识))
            return {'status':404,'body':{'error':'stream-not-found'}}
        if not 同一行动者(流.行动者,行动者):
            return 构造只读拒绝回答('stream-next')
        拒绝=寿命.分享拒绝(分享标识,行动者)
        if 拒绝 is not None:
            return 拒绝
        object.__setattr__(流,'上次轮询时刻',当前毫秒())#冻结记录按身份认这一条流
        帧列=流.帧表
        下标=流.下标
        if 下标>=len(帧列):
            寿命.释放(分享标识,标识)
            return {'status':200,'body':{'end':True}}
        批=帧列[下标:下标+流批量上限]
        object.__setattr__(流,'下标',下标+len(批))#冻结记录按身份认这一条流
        事后=寿命.分享拒绝(分享标识,行动者)
        if 事后 is not None or not 寿命.流仍是当前(分享标识,标识,流):
            return 事后 or {'status':404,'body':{'error':'stream-not-found'}}
        return {'status':200,'body':{'values':批}}

    def 回答(分享标识:str,请求:dict,行动者:dict,信号:object=None)->dict:
        #资源类请求先准备源会话
        寿命.刷新准入(分享标识,信号)
        操作=请求['op']
        if 操作 in ('asset','stream-open'):
            准备=依赖.get('prepareSourceForReader')
            if 准备 is not None:
                准备(分享标识)

        #调用和流交给各自的路径
        if 操作=='call':
            if 依赖.get('debug') is True:
                留痕(依赖,'[liveshare] 查看者读取 share='+分享标识+' path='+请求['path'])
            return 回答调用(分享标识,请求['path'],请求['body'],行动者,信号)
        if 操作=='stream-open':
            return 打开流(分享标识,请求['id'],请求['endpoint'],请求['payload'],行动者)
        if 操作=='stream-next':
            return 下一帧(分享标识,请求['id'],行动者)

        #页面资源。首页去掉清单链接
        if 操作=='asset':
            拒绝=寿命.分享拒绝(分享标识,行动者)
            if 拒绝 is not None:
                return 拒绝
            if not 是页面资源(请求['path']):
                return {'status':404,'body':{'error':'asset-not-found'}}
            读取资源=依赖.get('readAsset')
            if 读取资源 is None:
                return {'status':503,'body':{'error':'viewer-page-unavailable'}}
            同伴=寿命.对等(分享标识,行动者)
            if 同伴 is None:
                return {'status':503,'body':{'error':'viewer-page-unavailable'}}
            读到=读取资源(请求['path'],同伴)
            if 请求['path']=='':
                return 去掉清单链接(读到)
            return 读到
        raise RuntimeError('liveshare: unhandled viewer request '+json.dumps(请求,ensure_ascii=False))

    return 查看者分派(回答,分派调用)
