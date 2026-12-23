'im_ 系列工具的执行体工厂：读、历史、成员、读图、读文件、发送、回复'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from .异常 import 即时通讯错误
if 仅类型检查:
    from .协议 import 即时通讯配置
    from .工具 import 工具宿主
from .工具共用 import (
    调用方,归属聊天,允许线程集,线程判定,机器人自身标识,解析消息,视图,发送视图,
    花名册,操作标识,错误值,
)

__all__=[
    '执行读取之','执行历史之','执行成员之','执行读图之','执行读文件之','执行发送之','执行回复之',
]

def 执行读取之(宿主:工具宿主)->可调用:
    'im_read 的执行体工厂'
    def 执行(参数:dict,执行上下文:object)->dict:
        '读一条消息'
        try:
            记录=调用方(宿主,执行上下文)
            聊天=归属聊天(宿主,记录,参数.get('chat'))
            允许=允许线程集(宿主,记录,聊天)
            消息=解析消息(宿主,聊天,参数['message'],允许)
            return {'message':视图(消息,机器人自身标识(宿主,聊天))}
        except 即时通讯错误 as 错误:
            return 错误值(错误)
    return 执行

def 执行历史之(宿主:工具宿主,配置:即时通讯配置)->可调用:
    'im_history 的执行体工厂'
    def 执行(参数:dict,执行上下文:object)->dict:
        '读一页消息'
        try:
            记录=调用方(宿主,执行上下文)
            聊天=归属聊天(宿主,记录,参数.get('chat'))
            保留=线程判定(宿主,记录,聊天)
            上限=配置.工具.最大历史项
            条数=上限 if 参数.get('limit') is None else 参数['limit']
            条数=max(1,min(条数,上限))
            if 参数.get('after') is None:
                消息列表=宿主.历史.之前(聊天,float('inf') if 参数.get('before') is None else 参数['before'],条数,保留)
            else:
                消息列表=宿主.历史.之后(聊天,参数['after'],条数,保留)
            自身标识=机器人自身标识(宿主,聊天)
            return {'chat':聊天,'messages':[视图(消息,自身标识) for 消息 in 消息列表],'total':len(消息列表)}
        except 即时通讯错误 as 错误:
            return 错误值(错误)
    return 执行

def 执行成员之(宿主:工具宿主,配置:即时通讯配置)->可调用:
    'im_members 的执行体工厂'
    def 执行(参数:dict,执行上下文:object)->dict:
        '翻页列出成员'
        try:
            记录=调用方(宿主,执行上下文)
            聊天=归属聊天(宿主,记录,参数.get('chat'))
            return 花名册(宿主,聊天,参数.get('query'),配置)
        except 即时通讯错误 as 错误:
            return 错误值(错误)
    return 执行

def 执行读图之(宿主:工具宿主)->可调用:
    'im_read_image 的执行体工厂'
    def 执行(参数:dict,执行上下文:object)->dict:
        '按媒体标识读图'
        try:
            记录=调用方(宿主,执行上下文)
            聊天=归属聊天(宿主,记录,参数.get('chat'))
            项=宿主.媒体.读取图片(聊天,参数['id'],线程判定(宿主,记录,聊天))
            if 项.get('image') is None:
                结果={'id':参数['id'],'chat':聊天}
                if 项.get('skipped') is not None:
                    结果['skipped']=项['skipped']
                return 结果
            return {'id':参数['id'],'chat':聊天,'image':dict(项['image'])}
        except 即时通讯错误 as 错误:
            return 错误值(错误)
    return 执行

def 执行读文件之(宿主:工具宿主)->可调用:
    'im_read_file 的执行体工厂'

    def 执行(参数:dict,执行上下文:object)->dict:
        '按媒体标识取文件'
        try:
            记录=调用方(宿主,执行上下文)
            聊天=归属聊天(宿主,记录,参数.get('chat'))
            项=宿主.媒体.读取文件(聊天,参数['id'],线程判定(宿主,记录,聊天))
            附件=项.get('file')
            if 附件 is None:
                结果={'id':参数['id'],'chat':聊天}
                if 项.get('skipped') is not None:
                    结果['skipped']=项['skipped']
                return 结果
            引用=附件['attachment']
            结果={
                'id':参数['id'],
                'chat':聊天,
                'file':{'name':引用['名称'],'bytes':引用['字节数'],'attachmentId':引用['附件标识']},
            }
            宿主路径=宿主.媒体.文件宿主路径(引用)
            if 宿主路径 is not None:
                结果['path']=宿主路径
            return 结果
        except 即时通讯错误 as 错误:
            return 错误值(错误)
    return 执行

def 执行发送之(宿主:工具宿主)->可调用:
    'im_send 的执行体工厂'
    def 执行(参数:dict,执行上下文:object)->dict:
        '发一条 markdown 消息'
        try:
            记录=调用方(宿主,执行上下文)
            聊天=归属聊天(宿主,记录,参数.get('chat'))
            选项={
                'operationId':操作标识(执行上下文.智能体.session.id,执行上下文.调用号),
                'session':记录['sessionId'],
            }
            if 参数.get('thread') is not None:
                选项['thread']=参数['thread']
            return 发送视图(宿主.发送(聊天,{'type':'message','children':[
                {'type':'text','attrs':{'content':参数['text']}}]},选项))
        except 即时通讯错误 as 错误:
            return 错误值(错误)
    return 执行

def 执行回复之(宿主:工具宿主)->可调用:
    'im_reply 的执行体工厂'
    def 执行(参数:dict,执行上下文:object)->dict:
        '引用一条消息作答'
        try:
            记录=调用方(宿主,执行上下文)
            聊天=归属聊天(宿主,记录,参数.get('chat'))
            被引用=解析消息(宿主,聊天,参数['message'],允许线程集(宿主,记录,聊天))
            选项={
                'operationId':操作标识(执行上下文.智能体.session.id,执行上下文.调用号),
                'session':记录['sessionId'],
                'quote':被引用['key'],
            }
            if 参数.get('thread') is True:
                选项['thread']=True
            return 发送视图(宿主.发送(聊天,{'type':'message','children':[
                {'type':'text','attrs':{'content':参数['text']}}]},选项))
        except 即时通讯错误 as 错误:
            return 错误值(错误)
    return 执行
