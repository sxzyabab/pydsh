'分叉孩子的持久记录。改动在跨进程写锁里重读再提交'
from __future__ import annotations
lazy import json
lazy import os
lazy import threading
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 替换
lazy from .....工具.原子写入 import 写锁工具,原子替换工具
lazy from .....基础设施.通用工具 import 是否整值数
lazy from .分叉策略 import 分叉决定
__all__=['分叉孩子','分叉操作','注册表差量','分叉注册表']

孩子键=('childSessionId','shareId','sourceSessionId','boundary','creator','createdAt','revokedAt')

@数据类(frozen=True)
class 分叉孩子:
    '一条已创建的分叉孩子。文件里多出来的键留在其余，写回时还在'
    childSessionId:str
    shareId:str
    sourceSessionId:str
    boundary:object
    creator:dict
    createdAt:str
    revokedAt:object=None
    其余:dict=None

@数据类(frozen=True)
class 分叉操作:
    '一次分叉请求对应的孩子和回答'
    key:str
    childSessionId:str
    boundary:object
    ready:bool
    status:object
    body:object

@数据类(frozen=True)
class 注册表差量:
    '这一批还没写进文件的孩子、操作和撤回'
    待定孩子:dict
    待定操作:dict
    待定撤回:dict

def 是记录(候选:object)->bool:
    '普通对象'
    return isinstance(候选,dict)

def 同一创建者(左侧:dict,右侧:dict)->bool:
    '提供方、租户和主体都相同'
    return 左侧['providerId']==右侧['providerId'] and 左侧['tenantId']==右侧['tenantId'] and 左侧['subjectId']==右侧['subjectId']

def 是创建者(候选:object)->bool:
    '三条身份都是字符串，主体和提供方不能空'
    return 是记录(候选) and isinstance(候选.get('providerId'),str) and 候选['providerId']!='' and isinstance(候选.get('tenantId'),str) and isinstance(候选.get('subjectId'),str) and 候选['subjectId']!=''

def 是分叉记录(候选:object)->bool:
    '能认成一条孩子记录'
    if not 是记录(候选):
        return False
    return isinstance(候选.get('childSessionId'),str) and 候选['childSessionId']!='' and isinstance(候选.get('shareId'),str) and 候选['shareId']!='' and isinstance(候选.get('sourceSessionId'),str) and 候选['sourceSessionId']!='' and 是否整值数(候选.get('boundary')) and 是创建者(候选.get('creator')) and isinstance(候选.get('createdAt'),str) and ('revokedAt' not in 候选 or isinstance(候选.get('revokedAt'),str))

def 读分叉操作(候选:object)->分叉操作|None:
    '认得出请求和孩子就留下。认不出就丢掉'
    if not 是记录(候选) or not isinstance(候选.get('key'),str) or 候选['key']=='' or not isinstance(候选.get('childSessionId'),str) or not 是否整值数(候选.get('boundary')):
        return None
    return 分叉操作(
        候选['key'],
        候选['childSessionId'],
        int(候选['boundary']),
        候选.get('ready') is True,
        候选['status'] if isinstance(候选.get('status'),(int,float)) and not isinstance(候选.get('status'),bool) else 0,
        候选.get('body'),
    )

def 装分叉孩子(候选:dict)->分叉孩子:
    '文件里认过的孩子收成记录'
    其余={键:值 for 键,值 in 候选.items() if 键 not in 孩子键}
    return 分叉孩子(
        候选['childSessionId'],
        候选['shareId'],
        候选['sourceSessionId'],
        候选['boundary'],
        候选['creator'],
        候选['createdAt'],
        候选.get('revokedAt'),
        其余 or None,
    )

def 孩子字典(记录:分叉孩子)->dict:
    '写文件时按原键组回去。没有撤回就不写这个键'
    结果={} if 记录.其余 is None else dict(记录.其余)
    结果['childSessionId']=记录.childSessionId
    结果['shareId']=记录.shareId
    结果['sourceSessionId']=记录.sourceSessionId
    结果['boundary']=记录.boundary
    结果['creator']=记录.creator
    结果['createdAt']=记录.createdAt
    if 记录.revokedAt is not None:
        结果['revokedAt']=记录.revokedAt
    else:
        结果.pop('revokedAt',None)
    return 结果

def 操作字典(记录:分叉操作)->dict:
    '写文件时按原键组回去'
    return {
        'key':记录.key,
        'childSessionId':记录.childSessionId,
        'boundary':记录.boundary,
        'ready':记录.ready,
        'status':记录.status,
        'body':记录.body,
    }

def 不是注册表(文件:str)->RuntimeError:
    '读不懂就不能覆盖'
    return RuntimeError('liveshare: refusing to rewrite '+文件+': not a version 1 fork registry document')

def 读注册表(文件:str)->dict:
    '没有文件是还没分叉过。坏文件抛出，单条坏记录丢掉'
    try:
        with open(文件,'r',encoding='utf-8') as 句柄:
            原文=句柄.read()
    except FileNotFoundError:
        return {'forks':[],'operations':[]}
    解析=json.loads(原文)
    if not 是记录(解析) or 解析.get('version')!=1 or not isinstance(解析.get('forks'),list):
        raise 不是注册表(文件)
    操作=[]
    if isinstance(解析.get('operations'),list):
        for 记录项 in 解析['operations']:
            读到=读分叉操作(记录项)
            if 读到 is not None:
                操作.append(读到)
    return {'forks':[装分叉孩子(记录项) for 记录项 in 解析['forks'] if 是分叉记录(记录项)],'operations':操作}

class 分叉注册表:
    '内存里的孩子和操作。每次变更都把文件重读一遍再原子替换'
    def __init__(自身,文件:str):
        '读文件。读不懂就当空的，写的时候仍会拒绝覆盖读不懂的文件'
        自身.文件=文件
        自身.记录={}
        自身.操作={}
        自身.待定孩子={}
        自身.待定操作={}
        自身.撤回表={}
        自身.待定撤回={}
        自身.上限表={}
        自身.链=threading.Lock()
        try:
            文档=读注册表(文件)
        except Exception:
            文档={'forks':[],'operations':[]}
        for 记录项 in 文档['forks']:
            自身.记录[记录项.childSessionId]=记录项
        for 记录项 in 文档['operations']:
            自身.操作[记录项.key]=记录项

    def 查找操作(自身,操作键:str)->分叉操作|None:
        '这个请求已经产生的操作。没服务过就没有'
        return 自身.操作.get(操作键)

    def 记录操作(自身,操作:分叉操作):
        '记下已服务的请求，重试回到同一个孩子'
        自身.操作[操作.key]=操作
        自身.待定操作[操作.key]=操作
        自身._持久()

    def 预留操作(自身,操作键:str,边界:object):
        '孩子还不存在时先绑住边界'
        if 操作键 in 自身.操作:
            return
        操作=分叉操作(操作键,'',边界,False,0,None)
        自身.操作[操作键]=操作
        自身.待定操作[操作键]=操作
        自身._持久()

    def 安装执行(自身,孩子会话标识:str,上限:object)->bool:
        '守卫装上之后才记。没记录过这个孩子就返回否'
        if 孩子会话标识 not in 自身.记录:
            return False
        自身.上限表[孩子会话标识]=上限
        return True

    def 释放执行(自身,孩子会话标识:str):
        '守卫拆了，提示再拒绝'
        自身.上限表.pop(孩子会话标识,None)

    def 执行已装(自身,孩子会话标识:str)->bool:
        '这个孩子自己的守卫还在，而且没有被撤回'
        记录=自身.记录.get(孩子会话标识)
        return 记录 is not None and 记录.revokedAt is None and 孩子会话标识 in 自身.上限表

    def 记录孩子(自身,记录:分叉孩子):
        '记下一条孩子。新孩子不继承先前的撤回'
        if 记录.childSessionId not in 自身.记录:
            自身.撤回表.pop(记录.shareId,None)
        自身.记录[记录.childSessionId]=记录
        自身.待定孩子[记录.childSessionId]=记录
        自身._持久()

    def 查找孩子(自身,孩子会话标识:str)->分叉孩子|None:
        '这个宿主创建过的孩子'
        return 自身.记录.get(孩子会话标识)

    def 列出创建者(自身,创建者:dict)->list:
        '这个查看者自己的孩子，旧的在前'
        return [记录项 for 记录项 in 自身.记录.values() if 同一创建者(记录项.creator,创建者)]

    def 列出分享(自身,分享标识:str)->list:
        '这份分享产生的全部孩子'
        return [记录项 for 记录项 in 自身.记录.values() if 记录项.shareId==分享标识]

    def 撤回分享(自身,分享标识:str,现在:str):
        '孩子留下，标上撤回时间。第一次即使本进程还没有孩子也要写文件'
        变了=False
        for 标识,记录 in list(自身.记录.items()):
            if 记录.shareId!=分享标识 or 记录.revokedAt is not None:
                continue
            撤回=替换(记录,revokedAt=现在)
            自身.记录[标识]=撤回
            自身.待定孩子[标识]=撤回
            变了=True
        if not 变了 and 分享标识 in 自身.撤回表 and 分享标识 not in 自身.待定撤回:
            return
        自身.撤回表[分享标识]=现在
        自身.待定撤回[分享标识]=现在
        自身._持久()

    def 允许提示(自身,孩子会话标识:str,查看者:dict)->object:
        '只有创建者、来源还活着、而且上限已装上才允许'
        记录=自身.记录.get(孩子会话标识)
        if 记录 is None:
            return 分叉决定(False,'fork-unknown-child','这个会话不是某个分享的分叉')
        if not 同一创建者(记录.creator,查看者):
            return 分叉决定(False,'fork-viewer-mismatch','这个分叉属于另一个查看者')
        if 记录.revokedAt is not None:
            return 分叉决定(False,'fork-source-revoked','这个分叉所来自的分享已不再活动')
        if 孩子会话标识 not in 自身.上限表:
            return 分叉决定(False,'fork-ceiling-uninstalled','此宿主没有安装只读执行限制')
        return 分叉决定(True)

    def 执行上限(自身,孩子会话标识:str)->object:
        '提示还被拒绝时没有上限'
        if not 自身.执行已装(孩子会话标识):
            return None
        return 自身.上限表.get(孩子会话标识)

    def _持久(自身):
        '这一批拿走待定变更再提交。失败放回去，下一次再写'
        差量=注册表差量(dict(自身.待定孩子),dict(自身.待定操作),dict(自身.待定撤回))
        自身.待定孩子.clear()
        自身.待定操作.clear()
        自身.待定撤回.clear()
        with 自身.链:
            try:
                自身._提交(差量)
            except Exception:
                自身._留住(差量)
                raise

    def _提交(自身,差量:注册表差量):
        '锁内重读文件，再把这一批叠上去'
        父=os.path.dirname(自身.文件)
        if 父!='':
            os.makedirs(父,exist_ok=True)
        def 在锁内():
            底=读注册表(自身.文件)
            孩子={记录项.childSessionId:记录项 for 记录项 in 底['forks']}
            for 分享标识,撤回于 in 差量.待定撤回.items():
                for 标识,记录项 in list(孩子.items()):
                    if 记录项.shareId!=分享标识 or 记录项.revokedAt is not None:
                        continue
                    孩子[标识]=替换(记录项,revokedAt=撤回于)
            for 标识,记录项 in 差量.待定孩子.items():
                原孩子=孩子.get(标识)
                撤回于=None if 原孩子 is None else 原孩子.revokedAt
                if 撤回于 is None:
                    撤回于=记录项.revokedAt
                if 撤回于 is None:
                    孩子[标识]=记录项
                else:
                    孩子[标识]=替换(记录项,revokedAt=撤回于)
            操作={记录项.key:记录项 for 记录项 in 底['operations']}
            操作.update(差量.待定操作)
            文档={
                'version':1,
                'forks':[孩子字典(记录项) for 记录项 in 孩子.values()],
                'operations':[操作字典(记录项) for 记录项 in 操作.values()],
            }
            原子替换工具.原子写文件(自身.文件,json.dumps(文档,ensure_ascii=False,indent=2))
        写锁工具.带文件锁(自身.文件,在锁内)

    def _留住(自身,差量:注册表差量):
        '失败的那一批，只要后面没有改过同一条，就放回待定'
        for 标识,记录项 in 差量.待定孩子.items():
            if 标识 in 自身.待定孩子 or 自身.记录.get(标识) is not 记录项:
                continue
            自身.待定孩子[标识]=记录项
        for 操作键,记录项 in 差量.待定操作.items():
            if 操作键 in 自身.待定操作 or 自身.操作.get(操作键) is not 记录项:
                continue
            自身.待定操作[操作键]=记录项
        for 分享标识,撤回于 in 差量.待定撤回.items():
            if 自身.撤回表.get(分享标识)==撤回于:
                自身.待定撤回[分享标识]=撤回于
