'宿主与平台适配器之间的契约：适配器要实现的成员、瀑布参数、消息草稿与其文本/命令解析'
from __future__ import annotations
from collections.abc import Callable as 可调用
import re
from .异常 import 即时通讯不可用
from .协议 import 聊天键,消息键

__all__=['机器人协议','会话协议','消息事件之','活动片段表','草稿之','含未读转发','是否卡片','取文本']

活动片段表=('reasoning','text','tool')
命令形态=re.compile(r'^/([A-Za-z0-9][A-Za-z0-9_.-]*)(?=\Z|[\s])',re.ASCII)


class 机器人协议:
    '已挂载的平台机器人：适配器实现这些成员，宿主只调它们'

    def 读一条消息(自身,聊天引用:object,消息标识:object)->object:
        '读一条平台消息；不支持的适配器不实现这个成员'
        raise 即时通讯不可用('机器人 '+str(自身.id)+' 不能按 id 读单条消息')

    def 列成员(自身,聊天引用:object,游标:object,每页:object)->object:
        '列举成员；不支持的适配器不实现这个成员'
        raise 即时通讯不可用('机器人 '+str(自身.id)+' 不能列聊天成员')


class 会话协议:
    '适配器收到的一帧平台会话：type、message、bot、event'


################################ 瀑布参数 ################################

def 消息事件之(消息:dict,来源:object,机器人:dict,回复:可调用,发送:可调用,投递:可调用)->dict:
    '一条已准入消息的 im/message 瀑布参数。跨包交给别的插件，所以是 dict，键名保持上游原文'
    return {
        'message':消息,
        'source':来源,
        'bot':机器人,
        'reply':回复,
        'send':发送,
        'deliver':投递,
    }


################################ 草稿 ################################

def 草稿之(机器人:dict,平台消息:dict,来源:object,经由:str)->dict:
    '把一条收到的平台消息做成存储草稿：正文、是否点名、命令、引用与适配器回复上下文'
    #引用：这条消息带 quote 时，收成存储用的引用
    引用=None
    if 平台消息.get('quote') is not None:
        引用={'key':消息键(机器人['id'],平台消息['quote']['id'])}
        if 平台消息['quote'].get('sender') is not None:
            引用['sender']=平台消息['quote']['sender']
        if 平台消息['quote'].get('content') is not None:
            引用['text']=取文本(平台消息['quote']['content'])
    #主体：发送者、正文和是否点名，这时还没写可选字段
    发送者=dict(平台消息['sender'])
    发送者['self']=平台消息['sender']['id']==机器人['selfId']
    草稿={
        'key':消息键(机器人['id'],平台消息['id']),
        'chat':{
            'key':聊天键(机器人['id'],平台消息['chat']['id']),
            'bot':机器人['id'],
            'ref':平台消息['chat'],
            'source':来源.标识,
        },
        'sender':发送者,
        'content':平台消息['content'],
        'text':取文本(平台消息['content']),
        'mentions':平台消息['mentions'],
        'addressed':平台消息['chat']['type']=='direct' or 平台消息['mentions']['self'],
        'time':平台消息['time'],
        'via':经由,
    }
    #可选：别名、线程、引用、命令和引荐，有才写上
    别名=平台消息.get('aliases')
    if 别名 is not None and len(别名)>0:
        草稿['aliases']=list(别名)
    if 平台消息.get('thread') is not None:
        草稿['thread']=平台消息['thread']
    if 引用 is not None:
        草稿['quote']=引用
    命令=解析命令(平台消息['content'],机器人['selfId'])
    if 命令 is not None:
        草稿['command']=命令
    if 平台消息.get('referrer') is not None:
        草稿['referrer']=平台消息['referrer']
    return 草稿


################################ 内容判定 ################################

def 含未读转发(内容:dict)->bool:
    '内容里有没有条目还没到的合并转发。事件只给容器，内容要靠一次平台读取才补上'
    子节点列表=内容.get('children')
    if 子节点列表 is None:
        return False
    for 子节点 in 子节点列表:
        if 有未读转发(子节点):
            return True
    return False


def 有未读转发(节点:dict)->bool:
    '转发里套转发也要找到'
    if 节点.get('type')=='forward':
        return len(节点.get('children') or [])==0
    for 子节点 in (节点.get('children') or []):
        if 有未读转发(子节点):
            return True
    return False


def 是否卡片(内容:dict)->bool:
    '平台是不是把这条消息当卡片交来的：卡片只是它愿意描述的那一层投影，原样要一次平台读取'
    for 子节点 in (内容.get('children') or []):
        if 子节点.get('type')=='raw' and (子节点.get('attrs') or {}).get('type')=='interactive':
            return True
    return False


################################ 命令 ################################

def 解析命令(内容:dict,自身标识:object)->dict|None:
    '剥掉开头的自我点名后再认 /名字：命令名之后的一切都算 rawInput，前导空白保留'
    子节点列表=list(内容.get('children') or [])
    下标=0
    while 下标<len(子节点列表) and 是开头装饰(子节点列表[下标],自身标识):
        下标=下标+1
    if 下标>=len(子节点列表):
        return None
    首个=子节点列表[下标]
    if 首个.get('type')!='text':
        return None
    文本=(首个.get('attrs') or {}).get('content','').lstrip()
    匹配=命令形态.match(文本)
    if 匹配 is None:
        return None
    名字=匹配.group(1)
    剩余=文本[匹配.end(0):]+取文本({'children':子节点列表[下标+1:]})
    return {'name':名字,'rawInput':剩余}


def 是开头装饰(子节点:dict,自身标识:object)->bool:
    '开头的自我点名与空白文本在找命令之前剥掉'
    if 子节点.get('type')=='at':
        return (子节点.get('attrs') or {}).get('id')==自身标识
    return 子节点.get('type')=='text' and (子节点.get('attrs') or {}).get('content','').strip()==''


################################ 文本 ################################

def 取文本(内容:dict)->str:
    '内容树的纯文本：@ 写成 @名字，媒体写成占位'
    片段=[]
    收集文本(内容,片段)
    return ''.join(片段)


def 收集文本(节点:dict,片段:list):
    '深度优先把 text 节点拼起来，@ 与媒体保留占位'
    种类=节点.get('type')
    属性=节点.get('attrs') or {}
    if 种类=='text':
        片段.append(属性.get('content',''))
    elif 种类=='at':
        名字=属性.get('name')
        if isinstance(名字,str) and len(名字)>0:
            片段.append('@'+名字)
        else:
            片段.append('@'+str(属性.get('id','')))
    elif 种类 in ('img','file','audio','video'):
        显示=属性.get('alt') or 属性.get('name') or 种类
        片段.append('['+str(显示)+']')
    for 子节点 in (节点.get('children') or []):
        收集文本(子节点,片段)
