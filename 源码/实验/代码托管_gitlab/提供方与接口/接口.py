'经 glab api 读写 GitLab REST 与 GraphQL，失败收成代码托管错误码'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,re
lazy from ...代码托管 import (
    托管失败,托管要登录,托管过大,托管找不到,托管不可用,托管未定,托管被拒,
)
lazy from ..写入与评审.命令行 import 命令不可用错误,命令超时错误,命令输出超限错误

__all__=['查询超限','gitlab接口','接口工具']

HTTP状态=re.compile(r'\(HTTP ([0-9]{3})\)')
认证=re.compile(r'\bUnauthenticated\b|glab auth login|401 Unauthorized|\(HTTP 401\)|invalid_token',re.I)
查询超限=re.compile(r'exceeds max complexity|Query too large|exceeds max depth',re.I)

class 接口工具:
    'glab 输出解析与失败映射'
    @staticmethod
    def 解析json(文本:object)->object|None:
        '解析 JSON；不是则 None'
        try:
            return json.loads(文本)
        except (TypeError,ValueError,json.JSONDecodeError):
            return None

    @staticmethod
    def 末行(文本:object)->str|None:
        '去掉 glab:/ERROR 前缀后的最后一行非空诊断'
        if not isinstance(文本,str):
            return None
        行表=[]
        for 文本行 in 文本.split('\n'):
            清洗=re.sub(r'^\s*(?:glab:|ERROR)\s*','',文本行).strip()
            if len(清洗)>0:
                行表.append(清洗)
        if len(行表)==0:
            return None
        return 行表[-1]

    @staticmethod
    def 映射失败(输出:dict)->托管失败:
        '失败的 glab api：404 是 not-found，认证是 unauthenticated，406/413 是 too-large'
        消息=接口工具.末行(输出['stderr'])
        if 消息 is None:
            消息=接口工具.末行(输出['stdout'])
        if 消息 is None:
            消息='glab 以状态 '+str(输出['exitCode'])+' 退出'
        匹配=HTTP状态.search(输出['stderr'])
        状态=None if 匹配 is None else 匹配.group(1)
        if 状态=='404':
            return 托管找不到(消息)
        if 认证.search(输出['stderr']) or 状态=='401':
            return 托管要登录(消息)
        if 状态 in ('406','413'):
            return 托管过大(消息)
        return 托管不可用(消息)

    @staticmethod
    def 解析应答(输出:dict)->dict:
        '退出码 0 且是 JSON 则 ok，否则失败'
        if 输出['exitCode']!=0:
            return {'ok':False,'failure':接口工具.映射失败(输出)}
        体=接口工具.解析json(输出['stdout'])
        if 体 is None:
            return {'ok':False,'failure':托管不可用('GitLab 返回的输出不是 JSON')}
        return {'ok':True,'body':体}

class gitlab接口:
    '每个请求都点名宿主，glab 不从检出或环境推断'
    def __init__(自身,运行:可调用):
        '记下 glab 运行器'
        自身.运行=运行

    def 尝试(自身,参数:list,信号:object=None,输入:str|bytes|None=None)->dict|托管失败:
        '跑 glab；无法完成收成失败 dict'
        try:
            return 自身.运行(参数,信号,输入)
        except 命令输出超限错误 as 错误:
            return 托管过大(str(错误))
        except (命令不可用错误,命令超时错误) as 错误:
            return 托管不可用(str(错误))

    def rest(自身,宿主:str,路径:str,信号:object=None)->dict:
        '读一条 REST，返回 {ok,body} 或 {ok:False,failure}'
        输出=自身.尝试(['api','--hostname',宿主,路径],信号)
        if isinstance(输出,托管失败):
            return {'ok':False,'failure':输出}
        return 接口工具.解析应答(输出)

    def rest页(自身,宿主:str,路径:str,信号:object=None)->dict:
        '带 -i 读一页，附带 X-Total'
        输出=自身.尝试(['api','-i','--hostname',宿主,路径],信号)
        if isinstance(输出,托管失败):
            return {'ok':False,'failure':输出}
        if 输出['exitCode']!=0:
            return {'ok':False,'failure':接口工具.映射失败(输出)}
        分割=re.search(r'\r?\n\r?\n',输出['stdout'])
        头='' if 分割 is None else 输出['stdout'][:分割.start()]
        总数匹配=re.search(r'^x-total:\s*(\d+)\s*$',头,re.I|re.M)
        正文=输出['stdout'] if 分割 is None else 输出['stdout'][分割.end():]
        页=接口工具.解析应答({'exitCode':0,'stdout':正文,'stderr':输出['stderr']})
        if not 页['ok']:
            return 页
        页['total']=None if 总数匹配 is None else int(总数匹配.group(1))
        return 页

    def rest文本(自身,宿主:str,路径:str,信号:object=None)->str|托管失败:
        '读原始文本；失败返回失败 dict'
        输出=自身.尝试(['api','--hostname',宿主,路径],信号)
        if isinstance(输出,托管失败):
            return 输出
        if 输出['exitCode']==0:
            return 输出['stdout']
        return 接口工具.映射失败(输出)

    def graphql(自身,宿主:str,查询:str,变量:dict,信号:object=None)->dict:
        'GraphQL 查询；超限是 too-large'
        输入=json.dumps({'query':查询,'variables':变量},ensure_ascii=False,separators=(',',':'))
        输出=自身.尝试(
            ['api','graphql','--hostname',宿主,'--input','-','-H','Content-Type: application/json'],
            信号,输入,
        )
        if isinstance(输出,托管失败):
            return {'ok':False,'failure':输出}
        体=接口工具.解析json(输出['stdout'])
        if not isinstance(体,dict) or not isinstance(体.get('errors'),list):
            错误=[]
        else:
            错误=[]
            for 项 in 体['errors']:
                if isinstance(项,dict) and isinstance(项.get('message'),str):
                    错误.append(项['message'])
                else:
                    错误.append('GitLab reported a GraphQL error')
        if 错误:
            消息='; '.join(错误)
            if 查询超限.search(消息):
                种类=托管过大
            elif 认证.search(消息):
                种类=托管要登录
            else:
                种类=托管不可用
            return {'ok':False,'failure':种类(消息)}
        if 输出['exitCode']!=0:
            return {'ok':False,'failure':接口工具.映射失败(输出)}
        数据=体.get('data') if isinstance(体,dict) else None
        if isinstance(数据,dict):
            return {'ok':True,'body':数据}
        return {'ok':False,'failure':托管不可用('GitLab 没有返回 GraphQL 数据')}

    def 写入(自身,宿主:str,参数:list,信号:object=None,输入:str|None=None)->dict:
        """一次写入不重试。
        401/认证是 unauthenticated，其他 4xx 是 failed，超时超限与 5xx 是 unknown"""
        try:
            输出=自身.运行(['api','--hostname',宿主,*参数],信号,输入)
        except (命令超时错误,命令输出超限错误) as 错误:
            return {'ok':False,'status':None,'body':None,'failure':托管未定(str(错误))}
        except 命令不可用错误 as 错误:
            return {'ok':False,'status':None,'body':None,'failure':托管被拒(str(错误))}
        体=接口工具.解析json(输出['stdout'])
        if 输出['exitCode']==0:
            return {'ok':True,'body':体}
        失败=接口工具.映射失败(输出)
        匹配=HTTP状态.search(输出['stderr'])
        状态=None if 匹配 is None else int(匹配.group(1))
        if 状态==401 or (状态 is None and 认证.search(输出['stderr'])):
            种类=托管要登录
        elif 状态 is not None and 状态<500:
            种类=托管被拒
        else:
            种类=托管未定
        return {'ok':False,'status':状态,'body':体,'failure':种类(失败.消息)}

    def 变更(自身,宿主:str,查询:str,变量:dict,字段:str,信号:object=None)->dict|托管失败:
        '一次 GraphQL mutation；载荷带 errors 则 failed'
        输入=json.dumps({'query':查询,'variables':变量},ensure_ascii=False,separators=(',',':'))
        写出=自身.写入(宿主,['graphql','--input','-','-H','Content-Type: application/json'],信号,输入)
        体=写出.get('body')
        数据=None
        if isinstance(体,dict) and isinstance(体.get('data'),dict):
            数据=体['data'].get(字段)
        if isinstance(数据,dict):
            错误表=数据.get('errors')
            if isinstance(错误表,list) and len(错误表)>0 and all(isinstance(项,str) for 项 in 错误表):
                return 托管被拒('; '.join(错误表))
            if 写出['ok']:
                return {'ok':True,'payload':数据}
        消息表=[]
        if isinstance(体,dict) and isinstance(体.get('errors'),list):
            for 项 in 体['errors']:
                if isinstance(项,dict) and isinstance(项.get('message'),str):
                    消息表.append(项['message'])
        if 消息表:
            消息='; '.join(消息表)
            种类=托管要登录 if 认证.search(消息) else 托管被拒
            return 种类(消息)
        if 写出['ok']:
            return 托管未定('GitLab 对以下内容的响应不符合预期：'+字段)
        return 写出['failure']
