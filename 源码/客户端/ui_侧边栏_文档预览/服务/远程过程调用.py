'把标签上的文件地址译成会话和路径，并绑定分页读取'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import base64
lazy from ....工具.工作区路径 import 文件地址工具
lazy from ...资源 import 资源地址存储
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['宿主文件','创建分页读','文档文件字节','工作区文件作用域','资源变了']

资源变了=资源地址存储.事件名#资源注册表广播

def 宿主文件(地址:str)->dict:
    '一个 dsh-resource://file/… 地址所命名的会话与路径。不是会话地址就抛错'
    解析=文件地址工具.解析文件地址(地址)
    if not isinstance(解析,dict) or 解析.get('scope')!='session':
        raise ValueError('ui-sidebar-documentpreview: not a session file address "'+str(地址)+'"')
    return {'sessionId':解析['sessionId'],'path':解析['path']}

def 文档文件字节(文件:dict)->dict:
    '把 Remote 字节结果里的 base64 解成 bytes。已经是字节则原样留下'
    数据=文件['data']
    if isinstance(数据,str):
        数据=base64.b64decode(数据)
    elif isinstance(数据,bytearray):
        数据=bytes(数据)
    结果=dict(文件)
    结果['data']=数据
    return 结果

def 工作区文件作用域(上下文:上下文,会话标识:object)->dict:
    '会话标识收成 workspaceFiles 要的作用域'
    存活=上下文.sessions.获取(会话标识)
    头=None if 存活 is None else 存活.header
    if 头 is None:
        快照=上下文.sessionPersistence.观察(会话标识)
        头=快照['header']
    if isinstance(头,dict) and 头.get('cwd') is not None:
        根=头['cwd']
    else:
        根=上下文.sandboxPolicy.工作区根
    return {'sessionId':会话标识,'workspaceRoot':根}

def 创建分页读(上下文:上下文)->可调用:
    '把分页读取绑到 workspaceFiles。页长是 Host 配置上限，因此不传 limit'
    def 读页(会话标识:object,路径:str,偏移:int)->dict:
        '读一页。返回带 ok 的结果，失败在结果里'
        try:
            值=上下文.workspaceFiles.读取页(工作区文件作用域(上下文,会话标识),路径,{'offset':偏移},None)
        except Exception as 错误:
            if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                return {'ok':False,'error':{'code':错误.code,'message':错误.message}}
            return {'ok':False,'error':{'message':str(错误)}}
        return {'ok':True,'value':值}
    return 读页
