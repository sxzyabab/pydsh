'ACP 线路内容准入与投影，由 ACP 适配器拥有'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from base64 import b64encode as 编码基64,b64decode as 解码基64
lazy from dataclasses import dataclass as 数据类
lazy from ...附件.附件 import 图像准入错误
lazy from ...附件.附件 import 保存图像附件,图像媒体类型
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .异常 import ACP内容错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['ACP内容错误','支持ACP图片提示','接纳ACP提示','ACP内容工具']

@数据类
class 文本提示:
    '入站文本块'
    文本:str

@数据类
class 资源链接提示:
    '入站资源链接'
    名称:object
    地址:object

@数据类
class 图像提示:
    '入站内联图。媒体类型与数据仍是线路上的原文'
    媒体类型:object
    数据:object

@数据类
class 音频提示:
    '入站音频块'

@数据类
class 嵌入资源提示:
    '入站嵌入资源块'

@数据类
class 未知提示:
    '入站无法识别的块'
    种类:str

@数据类
class 出站文本:
    '写出前的文本'
    文本:str

@数据类
class 出站图像:
    '写出前的内联图。数据是 base64 文本'
    数据:str
    媒体类型:str

@数据类
class 核心文本:
    '交给模型前的文本'
    文本:str

@数据类
class 核心图像:
    '交给模型前的耐久图像'
    附件:object

class ACP内容工具:
    '读取 ACP 提示块，并把资源链接写成模型文本'

    @staticmethod
    def 读取提示块(块:object)->文本提示|资源链接提示|图像提示|音频提示|嵌入资源提示|未知提示:
        '只在这里读取提示块字典'
        if not isinstance(块,dict):
            return 未知提示('')
        种类=块['type'] if 'type' in 块 else None
        if 种类=='text':
            文本=块['text'] if 'text' in 块 else None
            return 文本提示(文本 if isinstance(文本,str) else '')
        if 种类=='resource_link':
            名称=块['name'] if 'name' in 块 else None
            地址=块['uri'] if 'uri' in 块 else None
            return 资源链接提示(名称,地址)
        if 种类=='image':
            媒体=块['mimeType'] if 'mimeType' in 块 else None
            数据=块['data'] if 'data' in 块 else None
            return 图像提示(媒体,数据)
        if 种类=='audio':
            return 音频提示()
        if 种类=='resource':
            return 嵌入资源提示()
        return 未知提示(种类 if isinstance(种类,str) else '')

    @staticmethod
    def 资源链接文本(块:资源链接提示)->str:
        '资源链接在模型文本里只保留这一处写法'
        名称=紧凑json编码(块.名称)
        地址=紧凑json编码(块.地址)
        return '\n[resource_link name='+名称+' uri='+地址+']\n'

    @staticmethod
    def 助手块转ACP(上下文:上下文,块:object)->出站文本|出站图像|None:
        '把已提交助手块译成写出前的内容'
        种类=块['type'] if isinstance(块,dict) and 'type' in 块 else None
        if 种类=='text':
            文本=块['text'] if 'text' in 块 else ''
            if not isinstance(文本,str) or len(文本)==0:
                return None
            return 出站文本(文本)
        if 种类!='image':
            return None
        附件=上下文.获取服务('attachments')
        if 附件 is None:
            raise ACP内容错误('无法交付助手图片：没有挂载附件存储','internal')
        try:
            读出的图像=附件.读取图像(块['attachment'])
        except Exception as 错误:
            raise ACP内容错误('无法交付助手图片：附件不可用或已损坏','internal') from 错误
        数据=编码基64(bytes(读出的图像.数据)).decode('ascii')
        return 出站图像(数据,读出的图像.引用.媒体类型)


def 支持ACP图片提示(上下文:上下文,提供方:object,模型:object)->bool:
    '初始化是否可如实宣称内联图像提示。服务、路由或模态不明就是不能'
    附件=上下文.获取服务('attachments')
    大模型=上下文.获取服务('llm')
    if 附件 is None or 大模型 is None or 提供方 is None or 模型 is None:
        return False
    限额=附件.图像限额
    if not any(媒体名 in 图像媒体类型 for 媒体名 in 限额.媒体类型):
        return False
    try:
        信息=大模型.解析模型信息(提供方,模型)
    except Exception:
        return False
    模态=信息.输入模态
    return 模态 is not None and 'image' in 模态

def 接纳ACP提示(上下文:上下文,路由:object,提示:list,图像已启用:bool)->list:
    '把 ACP 提示收成有序耐久核心内容'
    #先校验每块并保存图像；不支持的种类直接拒绝
    读出的块=[ACP内容工具.读取提示块(块) for 块 in 提示]
    图像=[]
    for 块 in 读出的块:
        if isinstance(块,文本提示) or isinstance(块,资源链接提示):
            continue
        if isinstance(块,图像提示):
            if not 图像已启用:
                raise ACP内容错误('此连接未声明内联图片提示','invalid')
            if 块.媒体类型 not in 图像媒体类型:
                raise ACP内容错误('image 的 mimeType 必须是 image/png、image/jpeg、image/webp 或 image/gif','invalid')
            if not isinstance(块.数据,str):
                raise ACP内容错误('image 的 data 必须是规范 base64','invalid')
            try:
                字节=解码基64(块.数据,validate=True)
            except ValueError:
                raise ACP内容错误('image 的 data 必须是规范 base64','invalid')
            图像.append(保存图像附件(字节,块.媒体类型))
            continue
        if isinstance(块,音频提示):
            raise ACP内容错误('不支持音频提示内容','invalid')
        if isinstance(块,嵌入资源提示):
            raise ACP内容错误('不支持嵌入资源提示内容','invalid')
        raise ACP内容错误('不支持的 ACP 提示内容','invalid')
    引用表=[]
    if len(图像)>0:
        附件=上下文.获取服务('attachments')
        if 附件 is None:
            raise ACP内容错误('没有挂载附件存储','invalid')
        提供方=路由['provider'] if isinstance(路由,dict) and 'provider' in 路由 else None
        模型=路由['model'] if isinstance(路由,dict) and 'model' in 路由 else None
        大模型=上下文.获取服务('llm')
        if 提供方 is None or 模型 is None or 大模型 is None:
            raise ACP内容错误('无法解析当前模型路由以接收图片输入','invalid')
        try:
            信息=大模型.解析模型信息(提供方,模型)
        except Exception as 错误:
            raise ACP内容错误('无法核验当前模型路由是否接受图片输入','internal') from 错误
        模态=信息.输入模态
        if 模态 is None or 'image' not in 模态:
            raise ACP内容错误('模型 "'+str(模型)+'" 未声明图片输入','invalid')
        try:
            引用表=附件.保存图像批次(图像)
        except Exception as 错误:
            if isinstance(错误,图像准入错误):
                raise ACP内容错误(str(错误),'invalid') from 错误
            raise ACP内容错误('无法持久化这批提示图片','internal') from 错误

    #按原顺序收成核心内容，文本先累计，图像插在冲掉文本之后
    内容=[]
    待文本=''
    图下标=0
    def 冲文本():
        '把累计文本收成一块'
        nonlocal 待文本
        if len(待文本)==0:
            return
        内容.append(核心文本(待文本))
        待文本=''
    for 块 in 读出的块:
        if isinstance(块,文本提示):
            待文本+=块.文本
        elif isinstance(块,资源链接提示):
            待文本+=ACP内容工具.资源链接文本(块)
        elif isinstance(块,图像提示):
            冲文本()
            内容.append(核心图像(引用表[图下标].转字典()))
            图下标+=1
    冲文本()

    #没有可见文本或图像则拒绝，否则写成模型内容
    有内容=False
    for 块 in 内容:
        if isinstance(块,核心图像) or (isinstance(块,核心文本) and 块.文本.strip()!=''):
            有内容=True
            break
    if not 有内容:
        raise ACP内容错误('empty prompt','invalid')
    结果=[]
    for 块 in 内容:
        if isinstance(块,核心文本):
            结果.append({'type':'text','text':块.文本})
        else:
            结果.append({'type':'image','attachment':块.附件})
    return 结果

