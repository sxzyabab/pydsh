'上传路由。整包留在内存里导入，回答是一行一行的 ndjson'
import json
from queue import Queue as 队列
from threading import Thread as 线程
from urllib.parse import parse_qs as 解析查询,urlsplit as 拆网址
from ...宿主.web服务器 import 桥接响应
from .异常 import 导出来源错误,导入已停止
from .协议 import 上传路径
__all__=['创建上传处理','上传路径','应答头']

应答头={
    'content-type':'application/x-ndjson; charset=utf-8',
    #压缩中间层认 no-transform，进度行才不会被攒住
    'cache-control':'no-store, no-transform',
    'x-content-type-options':'nosniff',
}

def 创建上传处理(服务):
    '一次只占一个导入槽。正文类型不对或缺少工作区时不占槽'
    def 处理(请求):
        '校验这一次 POST，通过后按进度行再加一行结果往外写'
        媒体=媒体类型(请求)
        if 媒体!='application/octet-stream':
            return 桥接响应('content type must be application/octet-stream',415,{})
        工作区标识=查询值(请求,'workspaceId')
        if 工作区标识=='':
            return 桥接响应('workspaceId is required',400,{})
        占位=服务.认领()
        if 占位 is None:
            return 失败('busy','已有一次导入在进行')
        流式=False
        try:
            工作区=服务.上下文.workspaceRegistry.获取(工作区标识)
            if 工作区 is None:
                return 失败('workspace-not-found','工作区 '+工作区标识+' 不存在')
            正文=读取有界(请求,服务.配置['maxUploadBytes'])
            if 正文 is None:
                return 失败('too-large','压缩包超过 '+str(服务.配置['maxUploadBytes'])+' 字节')
            生成器=开流(服务,正文,工作区,占位)
            流式=True
            return 桥接响应(生成器,200,应答头)
        finally:
            if 流式 is not True:
                服务.释放(占位)
    return 处理

def 开流(服务,正文,工作区,占位):
    '导入放在线程里。生成器把队列里的行交给网页服务'
    队=队列()
    结束=object()

    def 进度(已完成,总数):
        '每写完一份会话送一行进度'
        队.put({'type':'progress','done':已完成,'total':总数})

    def 跑():
        '写完、被停掉或整包失败后放开槽'
        try:
            值=服务.导入归档(正文,工作区,进度,占位)
            队.put({'type':'outcome','outcome':{'ok':True,'value':值}})
        except 导入已停止:
            队.put(None)
        except 导出来源错误 as 错误:
            队.put(结果行(错误.原因,str(错误)))
        except Exception as 错误:
            服务.上下文.日志.错误('deepseek-chat-import: 导入失败：'+str(错误))
            队.put(None)
        finally:
            服务.释放(占位)
            队.put(结束)

    线程(target=跑,daemon=True).start()

    def 生成():
        '客户端断开时置位停止，已经写过的会话留着'
        try:
            while True:
                项=队.get()
                if 项 is 结束 or 项 is None:
                    return
                yield 编码行(项)
        finally:
            占位.停止.set()
    return 生成()

def 读取有界(请求,上限):
    '先看声明长度，再看实际正文。超限时没有结果'
    瓶=请求._瓶
    声明=瓶.content_length
    if isinstance(声明,int) and not isinstance(声明,bool) and 声明>上限:
        return None
    正文=瓶.get_data()
    if len(正文)>上限:
        return None
    return bytes(正文)

def 媒体类型(请求):
    '去掉参数后的小写类型'
    头=请求.headers if isinstance(请求.headers,dict) else {}
    原文=''
    if 'content-type' in 头 and isinstance(头['content-type'],str):
        原文=头['content-type']
    return 原文.split(';',1)[0].strip().lower()

def 查询值(请求,键):
    '查询里的第一个值。没有就是空串'
    参数=解析查询(拆网址(请求.url).query,keep_blank_values=True)
    if 键 not in 参数 or len(参数[键])==0:
        return ''
    return 参数[键][0]

def 编码行(行):
    '一行 JSON 加换行'
    return (json.dumps(行,ensure_ascii=False,separators=(',',':'))+'\n').encode('utf-8')

def 结果行(原因,消息):
    '失败结果行'
    return {'type':'outcome','outcome':{'ok':False,'error':{'reason':原因,'message':消息}}}

def 失败(原因,消息):
    '还没开始写会话时的那一行结果，状态仍是 200'
    return 桥接响应(编码行(结果行(原因,消息)),200,应答头)
