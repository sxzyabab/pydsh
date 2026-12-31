'查看页自己读这份分享：谁在分享，以及读者还能做什么'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy import threading
lazy import urllib.error
lazy import urllib.request
lazy from urllib.parse import quote
lazy from ..读取预算 import 查看者读取超时毫秒
lazy from ..所有者.所有者展示 import 记住所有者展示
lazy from ..所有者分享 import 所有者分享工具
__all__=['读查看者上下文','取模型目录读取器','后台读目录']

读取代=0
代锁=threading.Lock()


def 读文本(来源:object,字段名:str)->str|None:
    '非空字符串才算数'
    if not isinstance(来源,dict):
        return None
    文本=来源.get(字段名)
    if isinstance(文本,str) and 文本!='':
        return 文本
    return None


def 记下事实(查看者页:object,事实:object):
    '没提到的字段保持原样'
    if not isinstance(事实,dict) or len(事实)==0:
        return
    查看者页.记下上下文事实(事实)


def 绝对地址(窗口:object,网址:str)->str:
    '相对地址补上这一页的来源'
    if 网址.startswith('http://') or 网址.startswith('https://'):
        return 网址
    位置=getattr(窗口,'location',None)
    来源=''
    if isinstance(位置,dict):
        来源=位置.get('origin') or ''
    elif 位置 is not None:
        来源=getattr(位置,'origin','') or ''
    if 网址.startswith('/'):
        return 来源+网址
    if 来源=='':
        return 网址
    return 来源+'/'+网址


def 收体(状态:int,原始:object)->dict:
    'HTTP 拒绝、读不懂、或一个对象'
    if 状态<200 or 状态>=300:
        return {'kind':'refused','status':状态}
    if not 原始:
        return {'kind':'unreadable'}
    try:
        文本=原始.decode('utf-8') if isinstance(原始,bytes) else 原始
        应答正文=json.loads(文本)
    except Exception:
        return {'kind':'unreadable'}
    if isinstance(应答正文,dict):
        return {'kind':'readable','body':应答正文}
    return {'kind':'unreadable'}


def 读库(窗口:object,网址:str)->dict:
    '用截止时间读这一页自己的地址'
    要求=urllib.request.Request(绝对地址(窗口,网址),headers={'accept':'application/json'},method='GET')
    try:
        应答=urllib.request.urlopen(要求,timeout=查看者读取超时毫秒/1000)
    except urllib.error.HTTPError as 拒绝:
        return {'kind':'refused','status':拒绝.code}
    except Exception:
        return {'kind':'unreadable'}
    状态=getattr(应答,'status',200)
    原始=应答.read()
    应答.close()
    return 收体(状态,原始)


def 收应答(应答:object)->dict|None:
    '同步 fetch 的结果。协程不在这里等'
    if hasattr(应答,'__await__'):
        return None
    if isinstance(应答,dict):
        状态=应答.get('status',200)
        if 应答.get('ok') is False:
            return {'kind':'refused','status':状态}
        应答正文=应答.get('body')
        if 应答正文 is None and callable(应答.get('json')):
            应答正文=应答['json']()
        if isinstance(应答正文,(bytes,str)):
            return 收体(状态,应答正文)
        if isinstance(应答正文,dict):
            return {'kind':'readable','body':应答正文}
        return {'kind':'unreadable'}
    状态=getattr(应答,'status',200)
    if getattr(应答,'ok',True) is False:
        return {'kind':'refused','status':状态}
    解析=getattr(应答,'json',None)
    应答正文=解析() if callable(解析) else getattr(应答,'body',None)
    if hasattr(应答正文,'__await__'):
        return None
    if isinstance(应答正文,(bytes,str)):
        return 收体(状态,应答正文)
    if isinstance(应答正文,dict):
        return {'kind':'readable','body':应答正文}
    return {'kind':'unreadable'}


def 读json(窗口:object,网址:str,信号:object=None)->dict:
    '截止时间内读 JSON。失败不发布页面状态'
    if 信号 is not None and getattr(信号,'aborted',False) is True:
        return {'kind':'unreadable'}
    try:
        取=getattr(窗口,'fetch',None)
        if callable(取):
            应答=取(网址,{
                'credentials':'same-origin',
                'headers':{'accept':'application/json'},
            })
            收=收应答(应答)
            if 收 is not None:
                return 收
        return 读库(窗口,网址)
    except Exception:
        return {'kind':'unreadable'}


def 读查看者上下文(窗口:object,基路径:str,分享标识:str,查看者页:object,信号:object=None):
    '只有最新而且没取消的那一次可以发布'
    global 读取代
    with 代锁:
        读取代=读取代+1
        当前代=读取代

    def 仍是()->bool:
        '后来的读或取消都会把这一次作废'
        if 当前代!=读取代:
            return False
        if 信号 is not None and getattr(信号,'aborted',False) is True:
            return False
        return True

    def 读分享():
        'context 决定能力和页面状态。读不懂就保持未确认'
        #过时或已取消就不再发布
        结果=读json(窗口,基路径+'/__liveshare/context?shareId='+quote(分享标识,safe=''),信号)
        if 仍是() is not True:
            return

        #发布能力，并按 HTTP 结果写状态
        回答=结果['body'] if 结果.get('kind')=='readable' else None
        原始能力=None if not isinstance(回答,dict) else 回答.get('capabilities')
        能力=原始能力 if isinstance(原始能力,dict) else None
        可读=能力 is not None
        查看者页.发布能力(回答 if 可读 else None)
        事实={'unconfirmed':可读 is not True}
        if isinstance(能力,dict) and isinstance(能力.get('online'),bool):
            事实['ownerOnline']=能力['online']
        if 可读:
            事实['reason']=读文本(能力,'sessionModeReason')
            事实['feedFailed']=False
            事实['unauthenticated']=False
            事实['notFound']=False
            事实['unreachable']=False
        if 结果.get('kind')=='refused' and 结果.get('status')==404:
            事实['notFound']=True
        if 结果.get('kind')=='refused' and 结果.get('status')==401:
            事实['unauthenticated']=True
        if 结果.get('kind')=='unreadable':
            事实['unreachable']=True
        查看者页.记下状态事实(事实)

        #显示名和版本另记一笔
        所有者=读文本(回答,'ownerDisplayName')
        if 所有者 is None:
            所有者=读文本(能力,'ownerDisplayName')
        主体=读文本(回答,'ownerSubjectId')
        版本=读文本(回答,'dshVersion')
        原始读者=None if not isinstance(回答,dict) else 回答.get('viewer')
        读者=原始读者 if isinstance(原始读者,dict) else None
        读者主体=读文本(读者,'subjectId')
        读者名=读文本(读者,'displayName')
        记下={}
        if 所有者 is not None:
            记下['owner']=所有者
        if 主体 is not None:
            记下['ownerSubjectId']=主体
        if 版本 is not None:
            记下['dshVersion']=版本
        if 读者主体 is not None:
            记下['viewerSubjectId']=读者主体
        if 读者名 is not None:
            记下['viewerDisplayName']=读者名
        记下事实(查看者页,记下)
        if 读者主体 is not None and 读者名 is not None:
            记住所有者展示({'subjectId':读者主体,'displayName':读者名})

    def 读构建():
        '构建号只补 relay。失败不影响分享状态'
        结果=读json(窗口,基路径+'/health',信号)
        if 仍是() is not True or 结果.get('kind')!='readable':
            return
        中继=读文本(结果.get('body'),'release_id')
        if 中继 is None:
            中继=读文本(结果.get('body'),'git_sha')
        if 中继 is not None:
            记下事实(查看者页,{'relay':中继})

    分享线=threading.Thread(target=读分享)
    构建线=threading.Thread(target=读构建)
    分享线.daemon=True
    构建线.daemon=True
    分享线.start()
    构建线.start()
    分享线.join()
    构建线.join()


def 取模型目录读取器(范围:object)->可调用:
    '按这一份服务读宿主目录。不成功就没有'
    def 读()->dict|None:
        响应=范围.sessionController.模型名录()
        成功,数据,_=所有者分享工具.读远程(响应)
        if 成功 is not True:
            return None
        return {'default':所有者分享工具.字段(数据,'default'),'groups':所有者分享工具.字段(数据,'groups')}
    return 读


def 后台读目录(读取函数:可调用,收下:可调用):
    '目录读不到就继续用模型标识。读取和线程都在业务文件里'
    def 读取目录():
        '不挡住这一席'
        try:
            数据=读取函数()
        except Exception:
            return
        if 数据 is None:
            return
        收下(数据)

    线程=threading.Thread(target=读取目录)
    线程.daemon=True
    线程.start()
