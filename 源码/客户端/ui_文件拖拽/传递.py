'一次插件激活里的文件传递。调用方只拿到已经备好的起拖和释放'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .异常 import 文件拖拽错误
lazy import hashlib
lazy import threading
lazy import urllib.request
lazy from uuid import uuid4 as 随机标识
lazy from ...工具.文件拖拽 import 文件拖拽令牌类型,拖拽文件名工具
__all__=['文件拖拽令牌类型','拖拽文件名工具','文件传递']

class 字节工具:
    '把页面或本进程里的文件内容收成 bytes'

    @staticmethod
    def 读字节(内容:object)->bytes:
        'Blob、字节或带 arrayBuffer 的对象都收成 bytes'
        if isinstance(内容,(bytes,bytearray)):
            return bytes(内容)
        if hasattr(内容,'arrayBuffer'):
            缓冲=内容.arrayBuffer()
            if isinstance(缓冲,(bytes,bytearray)):
                return bytes(缓冲)
            if hasattr(缓冲,'tobytes'):
                return 缓冲.tobytes()
            return bytes(缓冲)
        if hasattr(内容,'read'):
            return 内容.read()
        raise RuntimeError('File read failed')

class 简易文件:
    '当前页没有 File 时，自己保住字节、名字和媒体类型'
    def __init__(自身,数据:bytes,名称:str,媒体:str):
        自身.数据=数据
        自身.name=名称
        自身.type=媒体
        自身.size=len(数据)

    def arrayBuffer(自身)->bytes:
        '把字节交回去'
        return 自身.数据

class 文件传递:
    '这一次激活拥有的浏览器传递。源节点卸掉之后，拖放结束仍由这里收口'
    def __init__(自身,桌面:object,报告失败:可调用):
        '桌面桥可以没有。失败回调由插件词典提供'
        自身.桌面=桌面
        自身.页面=None
        自身.报告失败=报告失败
        自身.活动=None
        自身.已备=set()
        自身.已拆除=False

    def 读取(自身,传递:object)->object|None:
        '只有当前令牌对得上才交还原文件'
        活动=自身.活动
        if 活动 is None:
            return None
        if 活动['token']==传递.getData(文件拖拽令牌类型):
            return 活动['file']
        return None

    def 准备(自身,来源:dict,信号:object)->dict:
        '准备字节，或向桌面借用已授权的原文件。返回可以起拖和释放的操作'
        return 自身.备好(来源,None)#调用线程里直接备好，失败抛出

    def 准备原生(自身,桌面:object,源:dict,信号:object)->object:
        '向桌面借用这一次原文件'
        请求标识=str(随机标识())
        return 桌面.prepare(源,请求标识)

    def 备好(自身,来源:dict,信号:object)->dict:
        '浏览器直接读内容。桌面先试借用，借用失败再用字节'
        桌面=自身.桌面
        if 桌面 is None:
            文件=自身.读来源(来源,信号)
            return 自身.浏览器(文件)
        句柄=None
        #资源地址先借给桌面；借不到再把读到的字节交过去
        try:
            if 来源.get('resourceAddress') is not None:
                字节=None
                if 来源.get('kind')=='blob':
                    字节=字节工具.读字节(来源['blob'])
                摘要=None if 字节 is None else hashlib.sha256(字节).hexdigest()
                try:
                    源={
                        'kind':'resource',
                        'address':来源['resourceAddress'],
                        'name':来源.get('name'),
                        'mediaType':来源.get('mediaType'),
                        'outputExtension':来源.get('outputExtension'),
                    }
                    if 摘要 is not None:
                        源['sha256']=摘要
                    if 来源.get('kind')=='blob':
                        大小=getattr(来源['blob'],'size',None)
                        if 大小 is None and 字节 is not None:
                            大小=len(字节)
                        if 大小 is not None:
                            源['size']=大小
                    句柄=自身.准备原生(桌面,源,信号)
                except Exception:
                    句柄=None
            if 句柄 is None:
                文件=自身.读来源(来源,信号)
                字节=字节工具.读字节(文件)
                句柄=自身.准备原生(桌面,{
                    'kind':'bytes',
                    'bytes':字节,
                    'name':getattr(文件,'name','file'),
                    'mediaType':getattr(文件,'type',''),
                    'outputExtension':来源.get('outputExtension'),
                },信号)
                if 句柄 is None:
                    raise RuntimeError('File preparation unavailable')
            return 自身.原生(桌面,句柄)
        except Exception:
            if 句柄 is not None:
                桌面.release(句柄)
            raise

    def 读来源(自身,来源:dict,信号:object)->object:
        '网址先取回字节。Blob 直接用。名字按导出规则收干净'
        if 来源.get('kind')=='url':
            数据,类型=自身.读网址(来源['url'],信号)
        else:
            数据=字节工具.读字节(来源['blob'])
            类型=getattr(来源['blob'],'type','') or ''
        媒体=来源.get('mediaType') or 类型
        名称=拖拽文件名工具.解析拖拽文件名({
            'name':来源.get('name'),
            'mediaType':媒体,
            'outputExtension':来源.get('outputExtension'),
        })
        页面=自身.页面
        if 页面 is None:
            raise 文件拖拽错误('调用方没有传入页面')
        窗口=页面
        文件类=getattr(窗口,'File',None)
        if 文件类 is not None:
            return 文件类([数据],名称,{'type':媒体})
        二进制类=getattr(窗口,'Blob',None)
        if 二进制类 is not None:
            体=二进制类([数据],{'type':媒体})
            体.name=名称
            return 体
        return 简易文件(数据,名称,媒体)

    def 读网址(自身,网址:str,信号:object)->tuple:
        '不带引用页。非成功状态拒绝'
        请求=urllib.request.Request(网址,method='GET')
        响应=urllib.request.urlopen(请求)
        try:
            状态=getattr(响应,'status',None)
            if 状态 is None:
                状态=响应.getcode()
            if 状态<200 or 状态>=300:
                raise RuntimeError('File read failed')
            数据=响应.read()
            类型=''
            头=getattr(响应,'headers',None)
            if 头 is not None:
                类型=头.get('Content-Type') or ''
        finally:
            响应.close()
        return 数据,类型

    def 原生(自身,桌面:object,句柄:object)->dict:
        '起拖交给桌面。没开始就释放；已经开始则等启动结束再释放'
        启动线={'线':None}
        def 释放():
            '这一次准备只释放一次'
            if 释放 not in 自身.已备:
                return
            自身.已备.discard(释放)
            线=启动线['线']
            if 线 is not None:
                线.join()
            桌面.release(句柄)
        自身.已备.add(释放)
        def 启动(传递:object=None,源节点:object=None)->bool:
            '桌面接管拖放，浏览器这次不起拖'
            if 释放 not in 自身.已备:
                return False
            def 跑():
                '系统没有接受这次拖放，或启动失败，都提示重试'
                try:
                    已启动=桌面.start(句柄)
                except Exception:
                    自身.报告失败()
                    return
                if 已启动 is not True:
                    自身.报告失败()
            线=threading.Thread(target=跑,daemon=True)
            启动线['线']=线
            线.start()
            return False
        return {'start':启动,'release':释放}

    def 浏览器(自身,文件:object)->dict:
        '用一次性令牌和 Blob 地址起拖。外部只看到 DownloadURL'
        if 自身.页面 is None:
            raise 文件拖拽错误('调用方没有传入页面')
        窗口=自身.页面
        地址=窗口.URL.createObjectURL(文件)
        盒={'已放':False,'已起':False}
        def 放地址():
            '撤销这次准备的对象地址'
            自身.已备.discard(释放)
            窗口.URL.revokeObjectURL(地址)
        def 释放():
            '还没起拖就马上撤销。已经起拖则等拖放结束'
            盒['已放']=True
            if 盒['已起'] is not True:
                放地址()
        自身.已备.add(释放)
        def 启动(传递:object,源节点:object)->bool:
            '写下令牌和 DownloadURL。拖放结束或投放后清掉'
            if 盒['已放'] or 自身.已拆除:
                return False
            if 自身.活动 is not None:
                自身.活动['end']()
            盒['已起']=True
            令牌=str(随机标识())
            结束盒={'过':False}
            def 结束():
                '拖放结束只收一次'
                if 结束盒['过']:
                    return
                结束盒['过']=True
                源节点.removeEventListener('dragend',结束)
                窗口.removeEventListener('drop',放下)
                自身.活动=None
                盒['已起']=False
                if 盒['已放']:
                    放地址()
            #投放后的收口排到下一拍；页面没有 queueMicrotask 就用线程定时器
            def 放下():
                '投放后的微任务里收口，让投放处理先读到文件'
                def 微():
                    '收口'
                    结束()
                微任务=窗口.queueMicrotask#页面没有这个方法时是 undefined
                if 微任务 != None:
                    微任务(微)
                    return
                定时=threading.Timer(0,微)
                定时.daemon=True
                定时.start()
            自身.活动={'token':令牌,'file':文件,'end':结束}
            源节点.addEventListener('dragend',结束,{'once':True})
            窗口.addEventListener('drop',放下,{'once':True})
            传递.items.clear()
            传递.effectAllowed='copy'
            传递.setData(文件拖拽令牌类型,令牌)
            类型=getattr(文件,'type',None) or 'application/octet-stream'
            名=getattr(文件,'name',None) or 'file'
            传递.setData('DownloadURL',类型+':'+名+':'+地址)
            return True
        return {'start':启动,'release':释放}

    def 拆除(自身):
        '结束还在进行的传递，并释放每一次准备'
        自身.已拆除=True
        if 自身.活动 is not None:
            自身.活动['end']()
        for 释放 in list(自身.已备):
            释放()
