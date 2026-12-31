'所有者登录路由、分享远程，以及网关活多久'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json,os
if 仅类型检查:
    from ....依赖.cordis import 上下文
lazy import threading
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 替换
lazy from ....liveshare协议 import 身份工具
lazy from ..所有者.所有者持久化 import 读取所有者状态,写入所有者状态
lazy from ..隧道与中继.中继地址 import 中继地址工具
lazy from ..隧道与中继.中继权威 import 创建中继权威
lazy from .所有者分享操作 import 所有者分享操作
lazy from ..所有者.所有者http路由 import 登记所有者http路由
lazy from ..隧道与中继.隧道监督 import 创建隧道监督
lazy from ..查看者.源访问 import 创建源访问,激活会话
lazy from ..分叉.分叉执行 import 安装宿主分叉执行,预检分叉孩子
lazy from ..分叉.共享工具 import 描述共享工具
lazy from .分享远程 import 分享远程
lazy from ..查看者.查看者读取 import 创建查看者读取
lazy from ..查看者.查看者访问策略 import 创建查看者访问策略,判断读者写入拒绝
lazy from ..查看者.查看者声明 import 查看者声明,获取查看者声明
lazy from ..查看者.查看者主体 import 获取分享查看者
lazy from ..查看者.查看者资源 import 读查看者资源
lazy from ..所有者.所有者凭据文件 import 所有者凭据
lazy from ..分叉.分叉注册表 import 分叉注册表
lazy from ..所有者.所有者授权 import 所有者授权
__all__=['分享宿主插件','构造已发布分享状态','激活会话']

凭据文件名='owner-credential.json'
分叉文件名='forks.json'

class 分享宿主工具:
    '分享宿主配置里的非空文本'
    @staticmethod
    def 读取非空文本(候选:object)->str|None:
        '空串当没有'
        if not isinstance(候选,str) or 候选=='':
            return None
        return 候选

class 所有者身份:
    '配置里写齐的所有者身份'
    def __init__(自身,提供方:str,租户:str,主体:str,显示名:str):
        '显示名缺席时用主体'
        自身.提供方=提供方
        自身.租户=租户
        自身.主体=主体
        自身.显示名=显示名


@数据类(frozen=True)
class 已发布分享状态:
    '中继已经准入的那份分享事实。没写的能力和到期是空'
    shareId:str
    sessionId:str
    allowsFork:object
    viewerAdmitted:bool
    stopped:bool
    sessionMode:object
    viewerCapabilities:object=None
    expiresAt:object=None

def 构造已发布分享状态(分享:object)->已发布分享状态:
    '中继已经准入。档位和到期用记录上的'
    return 已发布分享状态(
        分享.分享标识,分享.会话标识,分享.允许分叉,
        True,False,分享.会话模式,
        分享.查看者能力,
        分享.到期,
    )

def 说明错误(错误:object)->str:
    '拒绝里用消息正文'
    return str(错误)

class 分享宿主插件:
    '单树无 connection。卸下时停工人'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #读身份、允许主体和三份文件
        上下文=自身.上下文
        配置值=自身.配置值
        配置={} if 配置值 is None else 配置值
        if isinstance(配置.get('ownerIdentity'),dict):
            原文=配置['ownerIdentity']
            身份=所有者身份(原文['providerId'],原文['tenantId'],原文['subjectId'],原文['displayName'] if 'displayName' in 原文 else 原文['subjectId'])
        else:
            提供方=分享宿主工具.读取非空文本(配置.get('ownerIdentityProvider'))
            租户=分享宿主工具.读取非空文本(配置.get('ownerIdentityTenant'))
            主体=分享宿主工具.读取非空文本(配置.get('ownerIdentitySubject'))
            if 提供方 is None and 租户 is None and 主体 is None:
                身份=None
            elif 提供方 is None or 租户 is None or 主体 is None:
                raise RuntimeError('liveshare-share-host：ownerIdentity 字段需要 provider、tenant 和 subject')
            else:
                身份=所有者身份(提供方,租户,主体,分享宿主工具.读取非空文本(配置.get('ownerIdentityDisplayName')) or 主体)
        所有者上下文={}
        if 身份 is not None:
            所有者上下文={'ownerProviderId':身份.提供方,'ownerTenantId':身份.租户}
        允许主体=list(配置.get('allowedSubjectIds') or [])
        if any(主体标识=='' for 主体标识 in 允许主体):
            raise RuntimeError('liveshare-share-host：allowedSubjectIds 不能包含空的 subject')
        from .....工具.主目录路径 import 主目录路径工具
        状态文件=配置.get('ownerStateFile') or 分享宿主工具.读取非空文本(os.environ.get('LIVESHARE_OWNER_STATE_FILE')) or os.path.join(主目录路径工具.解析主目录(),'实时共享','owner-shares.json')
        if 状态文件=='':
            raise RuntimeError('liveshare-share-host：ownerStateFile 不能为空')
        状态=读取所有者状态(状态文件)
        凭据文件=配置.get('ownerCredentialFile') or 分享宿主工具.读取非空文本(os.environ.get('LIVESHARE_OWNER_CREDENTIAL_FILE')) or os.path.join(os.path.dirname(状态文件),凭据文件名)
        分叉=分叉注册表(os.path.join(os.path.dirname(状态文件),分叉文件名))
        try:
            with open(凭据文件,'r',encoding='utf-8') as 句柄:
                原文=句柄.read()
            try:
                解析=json.loads(原文)
            except ValueError:
                解析=None
            if not isinstance(解析,dict):
                已读凭据=None
            elif not isinstance(解析.get('relay'),str) or 解析['relay']=='' or not isinstance(解析.get('credential'),str) or 解析['credential']=='':
                已读凭据=None
            else:
                已读凭据=所有者凭据(
                    解析['relay'],解析['credential'],
                    解析['expiresAt'] if isinstance(解析.get('expiresAt'),str) else None,
                    解析['displayName'] if isinstance(解析.get('displayName'),str) else None,
                    解析['subjectId'] if isinstance(解析.get('subjectId'),str) else None,
                    解析['avatarUrl'] if isinstance(解析.get('avatarUrl'),str) and 解析['avatarUrl']!='' else None,
                )
        except OSError:
            已读凭据=None
        凭据盒={'值':已读凭据}
        地址盒={'覆盖':状态.中继地址,'修订':0}
        拆除盒={'值':False}
        分享表=状态.分享表
        待删除=状态.待删除
        读取盒={'值':None}
        源盒={'值':None}

        #中继权威和隧道。声明没有就现登记
        def 获取当前中继()->str|None:
            if 地址盒['覆盖'] is None:
                return None
            return 中继地址工具.规范化中继地址(地址盒['覆盖'])

        def 处理访问变更():
            远程=上下文.get('remoteAccess')
            if 远程 is not None and hasattr(远程,'invalidate'):
                远程.invalidate()

        def 持久化所有者状态():
            写入所有者状态(状态文件,地址盒['覆盖'],状态.实例标识,分享表,待删除)

        中继=创建中继权威({
            'ownerShares':分享表,'disposed':lambda:拆除盒['值'],'forks':分叉,'ownerIdentity':身份,
            'allowedSubjectIds':允许主体,'viewerRead':lambda:读取盒['值'],'accessChanged':处理访问变更,
            'scheduleShareExpiry':lambda 分享:隧道['安排分享到期'](分享),
            'reconcileSourceAccess':lambda 会话:源盒['值'].调和会话(会话),
        })
        隧道=创建隧道监督({
            'ctx':上下文,'ownerShares':分享表,'pendingRemovals':待删除,'instanceId':状态.实例标识,
            'allowedSubjectIds':允许主体,'ownerContext':所有者上下文,'ownerIdentity':身份,'relay':中继,
            'viewerRead':lambda:读取盒['值'],'accessChanged':处理访问变更,
            'reconcileSourceAccess':lambda 会话:源盒['值'].调和会话(会话),
            'disposed':lambda:拆除盒['值'],'ownerCredentialFile':凭据文件,
            'storedCredential':lambda:凭据盒['值'],'setStoredCredential':lambda 凭据:凭据盒.__setitem__('值',凭据),
            'persistOwnerState':持久化所有者状态,
        })
        声明=获取查看者声明(上下文)
        if 声明 is None:
            声明=查看者声明(上下文)

        #查看策略、源访问和读者读取
        def 获取分享事实(标识:str)->已发布分享状态|None:
            分享=分享表.get(标识)
            if 分享 is None:
                return None
            档位=中继['可驱动档位'](标识)
            事实=构造已发布分享状态(分享)
            模式=None if 档位 is None else 档位
            return 替换(事实,sessionMode=模式,allowsFork=分享.允许分叉)

        def 工作区列表()->list:
            '分享查看者能看到的工作区。注册表可能晚于本插件挂上，所以每次调用现读；没有就当作没有'
            注册表=上下文.get('workspaceRegistry')
            return [] if 注册表 is None else 注册表.list()
        事实={
            'share':获取分享事实,
            'viewerAdmitted':lambda 标识,行动者:标识 in 分享表 and 中继['查看者准入'](标识,行动者),
            'sourceConfined':lambda 标识:源盒['值'].已约束(标识),
            'forks':分叉,
            'workspaces':工作区列表,
            'declaredCapabilities':lambda:声明.列出已声明能力(),
        }
        def 挂策略(范围:上下文):
            策略=创建查看者访问策略(事实)
            范围.remoteAccess.registerPolicy('share-viewer',{'bindings':策略.绑定表,'explain':策略.解释函数})
        上下文.依赖启动(['remoteAccess'],挂策略)
        源盒['值']=创建源访问({
            'ctx':上下文,'ownerShares':分享表,'forks':分叉,'relay':中继,
            'disposed':lambda:拆除盒['值'],'accessChanged':处理访问变更,
        })
        读取盒['值']=创建查看者读取({
            'sharedSessionId':lambda 标识: None if 分享表.get(标识) is None else 分享表[标识].会话标识,
            'forks':分叉,'forkStateOf':获取分享事实,
            'viewerStillAdmitted':lambda 标识,查看者:标识 in 分享表 and 中继['查看者准入'](标识,查看者),
            'sourceConfined':lambda 标识:源盒['值'].已约束(标识),
            'refreshAdmission':lambda 标识:中继['刷新中继访问'](标识),
            'readAsset':lambda 路径,同伴:读查看者资源(上下文,路径,同伴),
            'writeRefusal':lambda 查看者,动作,会话,具体:判断读者写入拒绝(事实,查看者,动作,会话,具体),
            'accessChanged':处理访问变更,
            'prepareSource':lambda 会话:源盒['值'].准备源会话(会话,'prompt'),
            'prepareSourceForReader':lambda 标识:源盒['值'].为读者准备(标识),
            'prepareChild':lambda 孩子: (预检分叉孩子(上下文,孩子),激活会话(上下文,孩子)),
            'enforceChild':lambda 孩子,选项=None: 安装宿主分叉执行(上下文,孩子,{
                'forks':分叉,
                'describe':lambda 执行: 描述共享工具(
                    执行.工具名,
                    执行.参数,
                ),
                'write':isinstance(选项,dict) and 选项.get('write') is True,
            }),
            'debug':os.environ.get('LIVESHARE_VIEWER_DEBUG')=='1',
            'ctx':上下文,
        })

        #步前拒绝没有准入或上限的查看者轮次
        def 判断外部目标允许(会话标识:str,来源:dict)->bool:
            分享=分享表.get(来源['shareId'])
            if 分享 is None or not 中继['查看者准入'](来源['shareId'],来源['actor']):
                return False
            if 会话标识==分享.会话标识:
                return 中继['可驱动档位'](来源['shareId']) is not None
            孩子=分叉.查找孩子(会话标识)
            return 孩子 is not None and 孩子.shareId==来源['shareId'] and 身份工具.身份键(孩子.creator)==身份工具.身份键(来源['actor']) and 分叉.执行已装(会话标识)
        def 处理步前(派发对象:object,载荷:dict,下一步:可调用)->object:
            #不是进入这一步就原样交回
            决定=下一步()
            if not isinstance(决定,dict) or 决定.get('kind')!='enter':
                return 决定

            #从这一步的用户消息里找出分享查看者
            智能体=载荷['agent']
            会话=智能体.session
            孩子=分叉.查找孩子(str(会话.id))
            请求者=[]
            for 消息 in 决定.get('messages') or []:
                来源=消息.get('source') if isinstance(消息,dict) else getattr(消息,'source',None)
                if not isinstance(来源,dict) or 来源.get('kind')!='user' or 'principal' not in 来源:
                    continue
                查看者=获取分享查看者(来源['principal'])
                if 查看者 is not None:
                    请求者.append(查看者)
            分享标识集=set(一位['shareId'] for 一位 in 请求者)
            if 孩子 is not None:
                分享标识集.add(孩子.shareId)

            #刷新中继。孩子没装上限或目标不允许就拒绝
            try:
                for 标识 in 分享标识集:
                    中继['刷新中继访问'](标识)
            except Exception:
                return {'kind':'reject'}
            if 孩子 is not None and not 分叉.执行已装(孩子.childSessionId):
                return {'kind':'reject'}
            会话标识=str(会话.id)
            if any(not 判断外部目标允许(会话标识,一位) for 一位 in 请求者):
                return {'kind':'reject'}
            源盒['值'].记下查看者轮次(会话标识,载荷.get('turn'),len(请求者)>0)
            return 决定
        上下文.监听('agent/pre-step',处理步前)

        #恢复到期和源访问。有地址就重新注册
        授权=所有者授权()
        def 捕获所有者操作()->dict:
            return {'relay':获取当前中继(),'relayRevision':地址盒['修订'],'instanceKey':状态.实例标识}
        def 判断仍是这次操作(操作:dict)->bool:
            return (not 拆除盒['值']) and 操作['relayRevision']==地址盒['修订'] and 操作['relay']==获取当前中继() and 操作['instanceKey']==状态.实例标识
        for 分享 in list(分享表.values()):
            隧道['安排分享到期'](分享)
        for 分享 in list(分享表.values()):
            源盒['值'].应用(分享,None,'restore')
        if 地址盒['覆盖'] is not None:
            for 分享 in list(分享表.values()):
                隧道['发送']({'type':'add-share','share':隧道['分享规格'](分享,凭据盒['值'])})
            threading.Thread(target=隧道['调和分享标题'],daemon=True).start()
            启动中继=中继地址工具.规范化中继地址(地址盒['覆盖'])
            启动凭据=凭据盒['值']
            def 启动认领():
                try:
                    结果=隧道['认领已有分享'](启动中继,隧道['可认领凭据'](启动中继))
                    当前=凭据盒['值']
                    if not 拆除盒['值'] and 当前 is not None and 启动凭据 is not None and 当前.凭据==启动凭据.凭据:
                        隧道['事实'](启动中继)['claim']=结果
                except Exception:
                    return
            threading.Thread(target=启动认领,daemon=True).start()
            threading.Thread(target=lambda:隧道['探测凭据支持'](启动中继),daemon=True).start()
        def 获取中继状态()->dict:
            if 地址盒['覆盖'] is None:
                return {}
            return {'override':地址盒['覆盖'],'effective':地址盒['覆盖']}
        def 选择地址(覆盖:object):
            地址盒['覆盖']=覆盖
        操作=所有者分享操作({
            'ownerShares':分享表,'pendingRemovals':待删除,'allowedSubjectIds':允许主体,'forks':分叉,
            'viewerRead':读取盒['值'],'viewerDeclarations':声明,'relay':中继,'tunnel':隧道,
            'effectiveRelay':获取当前中继,'relayState':获取中继状态,'selectRelayAddress':选择地址,
            'bumpRelayRevision':lambda:地址盒.__setitem__('修订',地址盒['修订']+1),
            'storedCredential':lambda:凭据盒['值'],'persistOwnerState':持久化所有者状态,
            'applySourceAccess':lambda 分享,就绪,触发:源盒['值'].应用(分享,就绪,触发),
            'sourceConfined':lambda 标识:源盒['值'].已约束(标识),'accessChanged':处理访问变更,
            'reconcileSourceAccess':lambda 会话:源盒['值'].调和会话(会话),
        })

        #登录路由。卸下时停隧道并关掉读取
        分享远程(上下文,操作)
        登记所有者http路由({
            'webServer':上下文.webServer,'tunnel':隧道,'captureOwnerOperation':捕获所有者操作,
            'ownerOperationCurrent':判断仍是这次操作,'ownerAuthorizations':授权,'ownerCredentialFile':凭据文件,
            'storedCredential':lambda:凭据盒['值'],'setStoredCredential':lambda 凭据:凭据盒.__setitem__('值',凭据),
            'disposed':lambda:拆除盒['值'],
        })
        threading.Thread(target=lambda:隧道['冲掉待删除'](True),daemon=True).start()
        def 拆除宿主():
            拆除盒['值']=True
            隧道['拆除'](lambda:读取盒['值'].关闭())
        return 拆除宿主

default=分享宿主插件
