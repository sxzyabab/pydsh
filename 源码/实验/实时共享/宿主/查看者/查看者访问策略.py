'share-viewer 的远程访问策略。绑定在内存里同步算，等待中继的事留在查看者读取里'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .....基础设施.通用工具 import 当前毫秒
lazy from ....liveshare协议 import 身份工具
lazy from ...端点分类 import 查看者端点分类,查看者转发事件,列出读者策略端点,断言相同查看者动作
lazy from ...查看者通道 import 只读拒绝码
lazy from ..分叉.分叉策略 import 判断已过期
__all__=['策略已决动作','判断读者写入拒绝','创建查看者访问策略','源写不可用']

@数据类(frozen=True)
class 访问策略绑定:
    '注册到远程访问前的绑定和解释'
    绑定表:object
    解释函数:object

@数据类(frozen=True)
class 分享或拒绝:
    '服务中的分享，或者一个拒绝码'
    拒绝码:object=None
    分享:object=None

全局角色={
    'name':'liveshare:viewer-global','resource':'global',
    'actions':[
        'commands/list','llm/listConfigurableProviders','llm/listProviders','session/canOpenWorkspacePath',
        'session/control','session/list','session/modelCatalog','workspace/follow',
    ],
}
会话读角色={
    'name':'liveshare:viewer-session-read','resource':'session',
    'actions':[
        'commands/list','fileUploads/upload','goals/get','session/attachment','session/control','session/events',
        'session/follow','session/list','session/observeEvent','session/observeProjections','session/observeState',
        'session/projections','session/state','session/wait','skills/list','toolResults/watch',
        'workspace/follow',
        'event:api-session/activity','event:api-session/added','event:api-session/error',
        'event:api-session/removed','event:api-session/status',
    ],
}
分叉角色={'name':'liveshare:viewer-fork','resource':'session','actions':['session/fork']}
源写角色={'name':'liveshare:viewer-source-write','resource':'session','actions':['session/prompt']}
孩子角色={'name':'liveshare:viewer-child','resource':'session','actions':['session/prompt','session/rename']}
工作区角色={'name':'liveshare:viewer-workspace','resource':'workspace','actions':['workspace/follow']}
角色表=(全局角色,会话读角色,分叉角色,源写角色,孩子角色,工作区角色)
策略已决动作=set(列出读者策略端点(查看者端点分类)+list(查看者转发事件))
断言相同查看者动作(策略已决动作,[动作 for 角色 in 角色表 for 动作 in 角色['actions']],'POLICY_DECIDED_ACTIONS')
允许={'kind':'allow'}

def 回答(原因:object)->dict:
    '没有原因就是允许'
    if 原因 is None:
        return 允许
    return {'kind':'deny','reason':原因}

def 暴露能力(提供:list,能力选择:list,种类:str)->list:
    '两边都点了名、而且不是策略自己决定的端点'
    选定={组['plugin']:set(组[种类]) for 组 in 能力选择}
    暴露=set()
    for 组 in 提供:
        主人=选定.get(组['plugin'])
        if 主人 is None:
            continue
        for 动作 in 组[种类]:
            if 动作 in 主人 and 动作 not in 策略已决动作:
                暴露.add(动作)
    return sorted(暴露)

def 声明角色(名称:str,资源:str,动作表:object)->dict:
    '一种声明绑到一种资源上'
    return {'name':名称,'resource':资源,'actions':list(动作表)}

def 读取服务中的分享(事实:dict,分享标识:str,行动者:dict)->分享或拒绝:
    '按页面报告的顺序：没有、已停、过期、未准入'
    分享=事实['share'](分享标识)
    if 分享 is None:
        return 分享或拒绝('share-not-found')
    if 分享.stopped:
        return 分享或拒绝('share-stopped')
    if 判断已过期(分享.expiresAt,当前毫秒()):
        return 分享或拒绝('share-expired')
    if 事实['viewerAdmitted'](分享标识,行动者):
        return 分享或拒绝(None,分享)
    return 分享或拒绝('viewer-not-authorized')

class 源写不可用:
    '源会话还不能被限制。调用方应准备源会话后再问一次'

def 判断分享写入拒绝(档位:object,已约束:bool)->object:
    '不是 write，或源会话还没有可用的约束层'
    if 档位!='write':
        return 'share-not-writable'
    if 已约束:
        return None
    return 源写不可用()

def 判断源写入拒绝(档位:object,已约束:bool)->object:
    '档位定不下来，或约束层不在，就不能驱动源会话'
    if 档位 is None or not 已约束:
        return 源写不可用()
    return None

def 判断孩子写入拒绝(孩子:object,动作:object,具体:bool,允许提示:object)->object:
    '具体的 prompt 才要已装上限。快照仍让作曲器留着'
    if 孩子.revokedAt is not None:
        return 'fork-source-revoked'
    if 动作!='session/prompt' or not 具体:
        return None
    决定=允许提示()
    if 决定.允许:
        return None
    return 决定.拒绝码

def 查找自己的分叉(事实:dict,查看者:dict,会话标识:str)->object:
    '这个读者经这份分享创建的孩子，撤回了也算'
    孩子=事实['forks'].查找孩子(会话标识)
    if 孩子 is None:
        return None
    if 孩子.shareId==查看者['shareId'] and 身份工具.身份键(孩子.creator)==身份工具.身份键(查看者['actor']):
        return 孩子
    return None

def 判断外来写入拒绝(事实:dict,查看者:dict,会话标识:str)->str:
    '这份分享上别人的孩子，或根本不是孩子'
    孩子=事实['forks'].查找孩子(会话标识)
    if 孩子 is not None and 孩子.shareId==查看者['shareId']:
        return 'fork-viewer-mismatch'
    return 'fork-unknown-child'

def 判断读者写入拒绝(事实:dict,查看者:dict,动作:str,会话标识:str,具体:bool)->object:
    '分派之前先读的写拒绝。允许时没有码'
    服务=读取服务中的分享(事实,查看者['shareId'],查看者['actor'])
    if 服务.拒绝码 is not None:
        return 服务.拒绝码
    档位=服务.分享.sessionMode
    if 会话标识==服务.分享.sessionId:
        return 判断源写入拒绝(档位,事实['sourceConfined'](查看者['shareId']))
    孩子=查找自己的分叉(事实,查看者,会话标识)
    if 孩子 is None:
        return 判断外来写入拒绝(事实,查看者,会话标识)
    return 判断孩子写入拒绝(孩子,动作,具体,lambda:事实['forks'].允许提示(会话标识,查看者['actor']))

def 解释拒绝(事实:dict,请求:dict)->str:
    '绑定没放行时给页面的码'
    查看者=请求['principal']
    服务=读取服务中的分享(事实,查看者['shareId'],查看者['actor'])
    if 服务.拒绝码 is not None:
        return 服务.拒绝码
    for 资源 in 请求.get('resources') or []:
        if 资源.get('kind')!='session' or 资源.get('id')==服务.分享.sessionId:
            continue
        if 请求.get('action')=='session/fork':
            return 'source-session-mismatch'
        if 请求.get('action')=='session/prompt':
            return 判断外来写入拒绝(事实,查看者,资源['id'])
    return 只读拒绝码

def 创建查看者访问策略(事实:dict)->访问策略绑定:
    '注册给 share-viewer。每次绑定都重新读分享和插件提议'
    def 绑定(查看者:dict)->list:
        #分享不在服务中就没有绑定
        服务=读取服务中的分享(事实,查看者['shareId'],查看者['actor'])
        if 服务.拒绝码 is not None:
            return []
        分享=服务.分享
        档位=分享.sessionMode
        源=分享.sessionId
        孩子表=[
            孩子 for 孩子 in 事实['forks'].列出分享(查看者['shareId'])
            if 身份工具.身份键(孩子.creator)==身份工具.身份键(查看者['actor'])
        ]
        可见={分享.sessionId}
        for 孩子 in 孩子表:
            可见.add(孩子.childSessionId)

        #源会话上的全局、读取、分叉和写入
        成员工作区=[]
        绑定表=[
            {'role':全局角色,'resource':{'kind':'global'}},
            {'role':会话读角色,'resource':{'kind':'session','id':源}},
            {'role':分叉角色,'resource':{'kind':'session','id':源},'condition':lambda 分享=分享:回答(None if 分享.allowsFork else 'fork-not-permitted')},
            {'role':源写角色,'resource':{'kind':'session','id':源},'condition':lambda 档位=档位,标识=查看者['shareId']:回答(判断源写入拒绝(档位,事实['sourceConfined'](标识)))},
        ]

        #这个读者自己的每个孩子
        for 孩子 in 孩子表:
            标识=孩子.childSessionId
            def 分叉条件(孩子:object=孩子,分享:object=分享)->dict:
                if 孩子.revokedAt is not None:
                    return 回答('fork-source-revoked')
                return 回答(None if 分享.allowsFork else 'fork-not-permitted')
            def 孩子条件(请求:object,孩子:object=孩子,查看者:dict=查看者)->dict:
                动作=请求.get('action') if isinstance(请求,dict) else None
                具体=isinstance(请求,dict) and 请求.get('args') is not None
                return 回答(判断孩子写入拒绝(孩子,动作,具体,lambda:事实['forks'].允许提示(孩子.childSessionId,查看者['actor'])))
            绑定表.append({'role':会话读角色,'resource':{'kind':'session','id':标识}})
            绑定表.append({'role':分叉角色,'resource':{'kind':'session','id':标识},'condition':分叉条件})
            绑定表.append({'role':孩子角色,'resource':{'kind':'session','id':标识},'condition':孩子条件})

        #看得见的工作区，再加上插件提议的端点
        for 工作区 in 事实['workspaces']():
            会话表=工作区.get('sessionIds') or []
            if any(标识 in 可见 for 标识 in 会话表):
                成员工作区.append(工作区['id'])
                绑定表.append({'role':工作区角色,'resource':{'kind':'workspace','id':工作区['id']}})
        提供=事实['declaredCapabilities']()
        能力选择=分享.viewerCapabilities or []
        可读=暴露能力(提供,能力选择,'readable')
        if len(可读)>0:
            绑定表.append({'role':声明角色('liveshare:viewer-readable-global','global',可读),'resource':{'kind':'global'}})
            for 标识 in [源]+[孩子.childSessionId for 孩子 in 孩子表]:
                绑定表.append({'role':声明角色('liveshare:viewer-readable-session','session',可读),'resource':{'kind':'session','id':标识}})
            for 标识 in 成员工作区:
                绑定表.append({'role':声明角色('liveshare:viewer-readable-workspace','workspace',可读),'resource':{'kind':'workspace','id':标识}})
        可写=暴露能力(提供,能力选择,'writable')
        if len(可写)>0:
            def 写条件(档位:object=档位,标识:str=查看者['shareId'])->dict:
                return 回答(判断分享写入拒绝(档位,事实['sourceConfined'](标识)))
            绑定表.append({'role':声明角色('liveshare:viewer-writable-global','global',可写),'resource':{'kind':'global'},'condition':写条件})
            绑定表.append({'role':声明角色('liveshare:viewer-writable-session','session',可写),'resource':{'kind':'session','id':源},'condition':写条件})
            for 孩子 in 孩子表:
                if 孩子.revokedAt is None:
                    绑定表.append({'role':声明角色('liveshare:viewer-writable-session','session',可写),'resource':{'kind':'session','id':孩子.childSessionId},'condition':写条件})
            for 标识 in 成员工作区:
                绑定表.append({'role':声明角色('liveshare:viewer-writable-workspace','workspace',可写),'resource':{'kind':'workspace','id':标识},'condition':写条件})
        return 绑定表

    def 解释(请求:dict)->str:
        return 解释拒绝(事实,请求)

    return 访问策略绑定(绑定,解释)
