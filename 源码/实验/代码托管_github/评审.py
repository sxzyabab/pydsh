'向 GitHub 提交评审。先核对提交，写出去之后不再重试'
from __future__ import annotations
from collections.abc import Callable as 可调用
import json,re
from urllib.parse import urlparse
from ..代码托管 import 托管已变,托管未定,托管被拒,成结果
from .命令行 import 命令不可用错误
from .网址 import 核对仓库

__all__=['提交github评审']

已知状态=re.compile(r'\(HTTP (?:400|401|403|404|409|422)\)')
事件表={'comment':'COMMENT','approve':'APPROVE','request-changes':'REQUEST_CHANGES'}

def 行内(评论:dict)->dict:
    '把一行或一段评论收成 GitHub 要的 side 和行号。单行不带起点'
    侧='LEFT' if 评论['side']=='L' else 'RIGHT'
    结果={'path':评论['path'],'side':侧,'line':评论['endLine'],'body':评论['body']}
    if 评论['startLine']!=评论['endLine']:
        结果['start_line']=评论['startLine']
        结果['start_side']=侧
    return 结果

def 评审失败(输出:dict,正在写:bool)->dict:
    '非零退出收成 failed。写出去之后，不认识的状态算结果不明'
    消息=输出['stderr'].strip() or 输出['stdout'].strip() or 'GitHub 请求失败'
    认识=已知状态.search(输出['stderr']) is not None
    种类=托管未定 if 正在写 and not 认识 else 托管被拒
    return 成结果(种类(消息))

def 解析当前(文本:str)->dict:
    '读出当前 head 与开关状态。字段不全则抛出'
    体=json.loads(文本)
    if not isinstance(体,dict):
        raise ValueError('拉取请求不是对象')
    请求头=体.get('head')
    if not isinstance(请求头,dict) or not isinstance(请求头.get('sha'),str):
        raise ValueError('拉取请求缺少 head')
    if not isinstance(体.get('state'),str):
        raise ValueError('拉取请求缺少状态')
    return {'sha':请求头['sha'],'state':体['state']}

def 核对回执(网址:str,宿主:str):
    '回执必须是该宿主上的 https 网页'
    地址=urlparse(网址)
    主机=地址.hostname.lower() if isinstance(地址.hostname,str) else ''
    if 地址.scheme=='https' and 地址.port not in (None,443):
        主机=主机+':'+str(地址.port)
    if 地址.scheme!='https' or 主机!=宿主:
        raise RuntimeError('GitHub 返回了无效的评审网址')

def 错误文本(错误:object)->str:
    '异常用它的消息，其他值用字符串'
    if isinstance(错误,BaseException):
        return str(错误)
    return str(错误)

def 提交github评审(运行:可调用,引用:dict,请求:dict,信号:object)->dict:
    """先读当前 head，再经标准输入提交一条评论或一次评审。
    头变了返回 stale。写出去之后的超时、异常响应或服务端错误返回 unknown，不重试"""
    #先读当前 head；变了或已关闭就不再写
    仓库=核对仓库(引用)
    宿主=仓库['host']
    端点='repos/'+仓库['owner']+'/'+仓库['name']+'/pulls/'+str(int(引用['number']))
    正在写=False
    try:
        读出=运行(['api','--hostname',宿主,端点],信号)
        if 读出['exitCode']!=0:
            return 评审失败(读出,False)
        当前=解析当前(读出['stdout'])
        if 当前['sha']!=请求['headSha']:
            return 成结果(托管已变('拉取请求的 head 已改变'))
        if 当前['state']!='open':
            return 成结果(托管被拒('拉取请求不是打开状态'))
        if 请求['kind']=='comment':
            正文={'commit_id':请求['headSha']}
            正文.update(行内(请求['comment']))
            后缀='comments'
        else:
            正文={
                'commit_id':请求['headSha'],
                'event':事件表[请求['event']],
                'body':请求['body'],
                'comments':[行内(评论项) for 评论项 in 请求['comments']],
            }
            后缀='reviews'
        #写出去之后不再重试；超时和认不出的回执算 unknown
        正在写=True
        输出=运行(
            ['api','--hostname',宿主,'--method','POST',端点+'/'+后缀,'--input','-'],
            信号,
            json.dumps(正文,ensure_ascii=False,separators=(',',':')),
        )
        if 输出['exitCode']!=0:
            return 评审失败(输出,True)
        回执=json.loads(输出['stdout'])
        if not isinstance(回执,dict) or not isinstance(回执.get('html_url'),str):
            raise ValueError('GitHub 返回了无效的评审网址')
        核对回执(回执['html_url'],宿主)
        return {'ok':True,'url':回执['html_url']}
    except Exception as 错误:
        不明=正在写 and not isinstance(错误,命令不可用错误)
        种类=托管未定 if 不明 else 托管被拒
        return 成结果(种类(错误文本(错误)))
