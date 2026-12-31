'ctx.im.format：把已存消息渲染成给模型读的内容块。两种风格都带稳定的媒体标识'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .协议 import 转义工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 即时通讯配置
    from .存储 import 消息存储
    from .媒体 import 媒体存储
lazy from .媒体 import 媒体引用工具
lazy from ...基础设施.通用工具 import 重载运算符

__all__=['格式化器','格式文本','行上限','预览上限','引用行上限']

行上限=240
预览上限=60
引用行上限=500

################################ 单条消息 ################################

def 格式文本(消息:dict,风格:str)->str:
    '一条消息的正文文本，媒体元素写成稳定标签'
    引用={'id':消息['quote']['key'],'sender':消息['quote'].get('sender'),'text':消息['quote'].get('text')} if 消息.get('quote') is not None else None
    return 渲染工具.渲染一条(消息,风格,引用)

class 格式文本工具:
    '格式化用的内容树纯文本'
    @staticmethod
    def 取文本(节点:dict)->str:
        '内容树的纯文本；@ 写成 @名字，媒体写成占位'
        片段=[]
        def 收集(当前:dict):
            种类=当前.get('type')
            属性=当前.get('attrs') or {}
            if 种类=='text':
                片段.append(属性.get('content',''))
            elif 种类=='at':
                名字=属性.get('name')
                片段.append('@'+(名字 if isinstance(名字,str) and len(名字)>0 else str(属性.get('id',''))))
            elif 种类 in ('img','file','audio','video'):
                片段.append('['+str(属性.get('alt') or 属性.get('name') or 种类)+']')
            for 子 in (当前.get('children') or []):
                收集(子)
        收集(节点)
        return ''.join(片段)

class 发送者工具:
    '平台显示名'
    @staticmethod
    def 发送者名(用户:dict)->str:
        '平台显示名；平台没给名字就用 id'
        名字=用户.get('name')
        if isinstance(名字,str) and len(名字.strip())>0:
            return 名字.strip()
        return 用户['id']

class 时钟工具:
    '抄本上的本地时刻'
    @staticmethod
    def 时钟(毫秒:int|float)->str:
        '宿主本地时区的 HH:MM，抄本是在这个时区里被读的'
        from datetime import datetime
        return datetime.fromtimestamp(毫秒/1000).strftime('%H:%M')

class 渲染工具:
    '按风格渲染一条已存消息'
    @staticmethod
    def 渲染一条(消息:dict,风格:str,引用:dict|None)->str:
        '按请求的风格渲染一条'
        序号=[0]

        def 重新标注(节点:dict)->dict:
            种=媒体引用工具.媒体种类(节点)
            if 种 is not None:
                序号[0]=序号[0]+1
                return {'type':'text','attrs':{'content':媒体引用工具.媒体标签(媒体引用工具.媒体引用于(消息,节点,种,序号[0]))}}
            if 节点.get('type')=='forward':
                子节点=[重新标注(子) for 子 in (节点.get('children') or [])]
                属性=节点.get('attrs') or {}
                编号=属性['id'] if isinstance(属性.get('id'),str) else ''
                if len(子节点)==0:
                    预览文=f'[合并转发 #{编号}]'
                else:
                    预览=转义工具.一行的(格式文本工具.取文本({'children':子节点}),预览上限)
                    if len(预览)==0:
                        预览文=f'[合并转发 #{编号}]'
                    else:
                        预览文=f'[合并转发 #{编号}: {预览}]'
                return {'type':'text','attrs':{'content':预览文}}
            拷贝=dict(节点)
            拷贝['children']=[重新标注(子) for 子 in (节点.get('children') or [])]
            return 拷贝

        根=dict(消息['content'])
        根['children']=[重新标注(子) for 子 in (消息['content'].get('children') or [])]
        正文=格式文本工具.取文本(根)
        if 风格=='line':
            名字=转义工具.转义文本(转义工具.一行的(发送者工具.发送者名(消息['sender'])))
            标识=转义工具.转义文本(转义工具.一行的(消息['sender']['id']))
            自称='(你)' if 消息['sender']['self'] else ''
            头=['#'+str(消息['seq']),时钟工具.时钟(消息['time']),名字+自称+'('+标识+')']
            if 引用 is not None:
                片段='↩'+转义工具.转义文本(转义工具.一行的(引用['id']))
                if 引用.get('sender') is not None:
                    片段=片段+' '+转义工具.转义文本(转义工具.一行的(发送者工具.发送者名(引用['sender'])))
                if 引用.get('text') is not None:
                    片段=片段+': '+转义工具.转义文本(转义工具.一行的(引用['text'],预览上限))
                头.append(片段)
            文本=转义工具.转义文本(转义工具.一行的(正文))
            return ' '.join(头)+':'+(' '+文本 if len(文本)>0 else '')
        属性=['seq="'+str(消息['seq'])+'"']
        属性.append('from="'+转义工具.转义属性(发送者工具.发送者名(消息['sender']))+'"')
        属性.append('time="'+时钟工具.时钟(消息['time'])+'"')
        if 消息['sender']['self']:
            属性.append('self="true"')
        if 引用 is not None:
            属性.append('quote="'+转义工具.转义属性(引用['id'])+'"')
            if 引用.get('sender') is not None:
                属性.append('quote-from="'+转义工具.转义属性(转义工具.一行的(发送者工具.发送者名(引用['sender'])))+'"')
            if 引用.get('text') is not None:
                预览=转义工具.一行的(引用['text'],引用行上限)
                if len(预览)>0:
                    属性.append('quote-text="'+转义工具.转义属性(预览)+'"')
        return '<im-message '+' '.join(属性)+'>'+转义工具.转义文本(正文)+'</im-message>'

################################ 格式化器 ################################

class 格式化器:
    '把已存消息渲染成给模型读的文本，引用解析成 #seq'

    def __init__(自身,上下文:上下文,配置:即时通讯配置,历史:消息存储,媒体:媒体存储):
        '历史用来把引用解析成 #seq，媒体用来准入消息里的媒体引用'
        自身.上下文=上下文
        自身.配置=配置
        自身.历史=历史
        自身.媒体=媒体

    @重载运算符('()')
    def 格式化(自身,消息列表:list,选项:dict|None=None)->list:
        '返回内容块：一块文本，其后是准入的图片与文件'
        选项={} if 选项 is None else 选项
        风格=选项['style'] if 选项.get('style') is not None else 'xml'
        行列表=[渲染工具.渲染一条(消息,风格,自身.引用于(消息)) for 消息 in 消息列表]
        头=选项['header'] if 选项.get('header') is not None else ''
        文本='\n'.join([项 for 项 in [头]+行列表 if len(项)>0])
        内容=[{'type':'text','text':文本}]
        if 选项.get('media') is True and len(消息列表)>0:
            引用表=[]
            for 消息 in 消息列表:
                引用表.extend(媒体引用工具.媒体引用表(消息))
            跳过=[]
            for 项 in 自身.媒体.准入(引用表):
                if 项.get('image') is not None:
                    内容.append(项['image'])
                elif 项.get('file') is not None:
                    内容.append(项['file'])
                elif 项.get('skipped') is not None:
                    跳过.append(转义工具.转义文本(媒体引用工具.媒体标签(项['ref']))+'：已跳过（'+转义工具.转义文本(项['skipped'])+'）')
            if len(跳过)>0:
                内容[0]={'type':'text','text':文本+'\n'+'\n'.join(跳过)}
        return 内容

    def 引用于(自身,消息:dict)->dict|None:
        '一条消息的引用；同一个聊天里还在存储中时解析成抄本显示的 #seq'
        引用=消息.get('quote')
        if 引用 is None:
            return None
        存储中=自身.历史.获取(引用['key'])
        if 存储中 is not None and 存储中['chat']['key']==消息['chat']['key']:
            标识='#'+str(存储中['seq'])
        else:
            标识=引用['key']
        return {'id':标识,'sender':引用.get('sender'),'text':引用.get('text')}
