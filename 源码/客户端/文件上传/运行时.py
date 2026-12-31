'后台浏览器上传。Blob、页面字节流和页面字节留在页面直接传，只有本进程字节编码后在进程内交给上传服务'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 文件上传错误
lazy import base64
lazy import json
lazy import threading
lazy import weakref
lazy from urllib.parse import urlencode as 编码查询#与 URLSearchParams 相同的查询编码
lazy from pywebbridge import JavaScript对象
lazy from ...依赖.cordis import 服务
lazy from ..ui_入口 import 发起页,页面拆除时执行#上传属于发起的那一页
lazy from .协议 import 文件上传路由#文档相对上传路径
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

class 浏览器对象工具:
    '读页面对象上的构造名'

    @staticmethod
    def 浏览器类名(值:object)->str|None:
        '页面对象的 constructor.name。普通 Python 值没有'
        if type(值) is not JavaScript对象:#不是页面对象。桥对象的 isinstance 会读 __class__，那是一次远程往返
            return None
        构造=getattr(值,'constructor',None)
        if 构造 == None:#桥上缺属性时是 undefined，不是 None
            return None
        名称=getattr(构造,'name',None)
        if 名称 == None:
            return None
        return 名称


class 记录工具:
    '判断一个值是不是记录对象'

    @staticmethod
    def 是否记录(值:object)->bool:
        '非空且不是数组的对象'
        return isinstance(值,dict)

_工作体脚本=(
    'function fileUploadWorker(scope=self,createXhr=()=>new XMLHttpRequest(),'
    'doFetch=(input,init)=>fetch(input,init)){'
    'scope.onmessage=(event)=>{'
    'const request=event.data;'
    'if(request.body instanceof Blob||request.body instanceof Uint8Array){'
    'const xhr=createXhr();'
    'xhr.open("POST",request.url);'
    'xhr.withCredentials=true;'
    'for(const [name,value] of Object.entries(request.headers))xhr.setRequestHeader(name,value);'
    'xhr.upload.onprogress=(progress)=>{'
    'const message={kind:"progress",loaded:progress.loaded};'
    'if(progress.lengthComputable)message.total=progress.total;'
    'scope.postMessage(message);'
    '};'
    'xhr.onload=()=>{scope.postMessage({kind:"complete",status:xhr.status,body:xhr.responseText});};'
    'xhr.onerror=()=>{scope.postMessage({kind:"error",message:"后台上传传输失败"});};'
    'xhr.send(request.body);'
    'return;'
    '}'
    'if(!(request.body instanceof ReadableStream)){'
    'scope.postMessage({kind:"error",message:"后台上传工作线程收到了无效正文"});'
    'return;'
    '}'
    'const source=request.body;'
    'void (async()=>{'
    'const reader=source.getReader();'
    'let loaded=0;'
    'const body=new ReadableStream({'
    'async pull(controller){'
    'const item=await reader.read();'
    'if(item.done){controller.close();return;}'
    'if(!(item.value instanceof Uint8Array)){'
    'throw new TypeError("后台上传流产生了非 Uint8Array 的数据块");'
    '}'
    'loaded+=item.value.byteLength;'
    'scope.postMessage({kind:"progress",loaded});'
    'controller.enqueue(item.value);'
    '}'
    '});'
    'const response=await doFetch(request.url,{'
    'method:"POST",headers:request.headers,credentials:"include",body,duplex:"half"'
    '});'
    'scope.postMessage({kind:"complete",status:response.status,body:await response.text()});'
    '})().catch((error)=>{'
    'scope.postMessage({kind:"error",message:error instanceof Error?error.message:String(error)});'
    '});'
    '}'
    '}'
)

class 文件上传运行时(服务):
    '每次上传使用启动前选定的一个后台载体'
    def __init__(自身,上下文:上下文,配置:object=None):
        '没有页面钩子就用 Worker，有钩子就用页面自己的 fetch'
        super().__init__(上下文,'fileUpload')
        自身._载体表=weakref.WeakKeyDictionary()#页面对象到这一页的上传载体。键就是页面本身，页面死后条目自动消失

        def 装页面接入():
            '每页到达时定下这一页的上传载体'
            from ..ui_渲染器 import 挂载工具
            挂载工具.挂接上页面(上下文,自身.接上页面,'file-upload: 页面接上')
        装页面接入()

        def 订离开()->可调用:
            '页面注销时丢掉它的载体'
            def 走(页面:页面):
                自身._载体表.pop(页面,None)
            return 页面拆除时执行(走)
        上下文.副作用(订离开,'file-upload: page carriers')

    def 接上页面(自身,页面:页面|None):
        '挂载后选定 Worker 或页面 fetch'
        if 页面 is None:
            raise 文件上传错误('调用方没有传入页面')
        窗口=页面.窗口
        钩子=窗口['__DSH_FILE_UPLOAD__']#启动前注入的钩子
        if 钩子 == None:
            #这一页没有启动钩子，上传走 Worker
            def 投递(请求:dict)->dict:
                '为这一次上传开一个 Worker，等它回传后关掉'
                #脚本地址只用一次；流式正文要把所有权转给 Worker
                工作者类=窗口['Worker']
                if 工作者类 == None:
                    raise RuntimeError('后台上传需要 Web Worker')
                脚本='('+_工作体脚本+')()'#自调用，默认参数用 Worker 全局
                块=窗口.Blob([脚本],{'type':'text/javascript'})
                地址=窗口.URL.createObjectURL(块)
                工作者=窗口.Worker(地址,{'name':'dsh-file-upload'})
                窗口.URL.revokeObjectURL(地址)
                完成=threading.Event()
                盒子={'值':None,'错误':None,'已结算':False}
                锁=threading.Lock()
                def 结束(落实:可调用):
                    '关掉 Worker 并记下这一次的结果'
                    with 锁:
                        if 盒子['已结算']:
                            return
                        盒子['已结算']=True
                    落实()
                    完成.set()
                #回传只结算一次，进度在结算前转给观察者
                def 收到(事件:object):
                    '转发进度，或在完成和失败时结算'
                    输出=事件['data'] if isinstance(事件,dict) else 事件.data
                    if not isinstance(输出,dict):
                        输出={'kind':输出.kind,'loaded':getattr(输出,'loaded',None),'total':getattr(输出,'total',None),'status':getattr(输出,'status',None),'body':getattr(输出,'body',None),'message':getattr(输出,'message',None)}#收成映射
                    if 输出['kind']=='progress':
                        回调=请求.get('onProgress')
                        if 回调 is not None:
                            进度={'loaded':输出['loaded']}
                            if 'total' in 输出 and 输出['total'] != None:
                                进度['total']=输出['total']
                            回调(进度)
                    elif 输出['kind']=='complete':
                        def 兑现():
                            盒子['值']={'status':输出['status'],'body':输出['body']}
                        结束(兑现)
                    else:
                        def 拒绝():
                            盒子['错误']=RuntimeError(输出['message'])
                        结束(拒绝)
                def 工作失败(事件:object):
                    'Worker 自己报错'
                    消息=None
                    if isinstance(事件,dict):
                        消息=事件.get('message')
                    else:
                        消息=getattr(事件,'message',None)
                    if not isinstance(消息,str) or 消息=='':
                        消息='后台上传工作线程失败'#没有回传消息时的固定句
                    def 拒绝():
                        盒子['错误']=RuntimeError(消息)
                    结束(拒绝)
                工作者.onmessage=收到
                工作者.onerror=工作失败
                消息={'url':窗口.URL(请求['path'],窗口.document.baseURI).href,'body':请求['body'],'headers':请求['headers'] if 'headers' in 请求 and 请求['headers'] is not None else {}}#Worker 的地址必须是绝对的
                if 浏览器对象工具.浏览器类名(请求['body'])=='ReadableStream':
                    工作者.postMessage(消息,[请求['body']])
                else:
                    工作者.postMessage(消息)
                if not 盒子['已结算']:
                    完成.wait()
                if 盒子['错误'] is not None:
                    raise 盒子['错误']
                return 盒子['值']
            自身._载体表[页面]={'post':投递}
        else:
            #页面注入了 fetch，文档相对地址交给那个钩子
            自定义fetch=钩子['fetch'] if type(钩子) is dict else 钩子.fetch
            def 投递(请求:dict)->dict:
                '把文档相对地址交给页面自己的 fetch'
                初始化={'method':'POST','body':请求['body']}
                if 'headers' in 请求 and 请求['headers'] is not None:
                    初始化['headers']=请求['headers']
                if 浏览器对象工具.浏览器类名(请求['body'])=='ReadableStream':
                    初始化['duplex']='half'#fetch 收流式正文时要声明 duplex
                响应=自定义fetch(请求['path'],初始化)#文档相对地址，由钩子自己解析。不把取消信号交给 fetch
                文本=响应.text()
                return {'status':响应.status,'body':文本}
            自身._载体表[页面]={'post':投递}

    def 投递(自身,请求:dict)->dict:
        '用发起这一条调用的页的载体发出一次请求体'
        页面=发起页()
        项=None if 页面 is None else 自身._载体表.get(页面)
        if 项 is None and len(自身._载体表)==1:
            项=next(iter(自身._载体表.values()))
        if 项 is None:
            raise RuntimeError('文件上传没有发起页面')
        return 项['post'](请求)

    def 上传(自身,会话标识:object,数据:object,名:str|None=None,信号:object=None,进度回调:可调用|None=None)->dict:
        '为一个会话存储一个文件。页面里的字节、Blob 和流由后台载体直接传，本进程字节编码后交给上传服务'
        精确=isinstance(数据,(bytes,bytearray,memoryview))#只有本进程字节要读进 Python
        if not 精确:
            查询={'sessionId':str(会话标识)}
            if 名 is not None:
                查询['name']=名
            请求={'path':文件上传路由+'?'+编码查询(查询),'body':数据,'headers':{'content-type':'application/octet-stream'}}#不因信号停掉这次传输
            if 进度回调 is not None:
                请求['onProgress']=进度回调
            响应=自身.投递(请求)
            if 响应['status']!=200:
                raise RuntimeError('文件上传传输失败，HTTP '+str(响应['status']))
            值=json.loads(响应['body'])
            if not 记录工具.是否记录(值) or not isinstance(值.get('ok'),bool):
                raise TypeError('文件上传传输返回了无效结果')
            if not 值['ok']:
                错误=值.get('error')
                if (not 记录工具.是否记录(错误) or not isinstance(错误.get('code'),str)
                        or not isinstance(错误.get('message'),str) or not 记录工具.是否记录(错误.get('details'))):
                    raise TypeError('文件上传传输返回了无效失败')
                return {'ok':False,'error':{'code':错误['code'],'message':错误['message'],'details':错误['details']}}
            结果值=值.get('value')
            文件=结果值.get('file') if 记录工具.是否记录(结果值) else None
            字节数=文件.get('bytes') if 记录工具.是否记录(文件) else None
            凭证=结果值.get('receiptId') if 记录工具.是否记录(结果值) else None
            if (not 记录工具.是否记录(结果值) or not isinstance(凭证,str) or not 记录工具.是否记录(文件)
                    or not isinstance(文件.get('attachmentId'),str) or not isinstance(文件.get('name'),str)
                    or isinstance(字节数,bool) or not isinstance(字节数,int) or 字节数<0):
                raise TypeError('文件上传传输返回了无效回执')
            return {'ok':True,'value':{'receiptId':凭证,'file':{'attachmentId':文件['attachmentId'],'name':文件['name'],'bytes':字节数}}}
        #本进程字节编成规范 base64 后交给上传服务
        原始=bytes(数据)
        请求体={'data':base64.b64encode(原始).decode('ascii')}
        if 名 is not None:
            请求体['name']=名
        智能体=自身.ctx.agents.获取(会话标识)
        if 智能体 is None:
            raise RuntimeError('文件上传：会话 "'+str(会话标识)+'" 没有智能体')
        try:
            值=自身.ctx.fileUploads.上传(智能体,请求体)
        except Exception as 错误:
            码=getattr(错误,'code',None)#本包异常带的码
            return {'ok':False,'error':{'code':码 if isinstance(码,str) else 'gateway/internal','message':str(错误),'details':{}}}
        return {'ok':True,'value':值}
