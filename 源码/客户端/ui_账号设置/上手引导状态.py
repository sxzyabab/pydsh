'桌面上手引导的进度，以及完成时写回的显示偏好'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .上手引导设置 import 上手引导进度工具
lazy from .上手引导余额 import 上手引导余额工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['桌面上手引导控制器','上手引导状态工具']

引导变了='account/onboarding-changed'#引导快照变了，本模块 发布 广播

class 上手引导状态工具:
    '账号快照上的登录状态'

    @staticmethod
    def 视图状态(快照:object)->object:
        '账号视图上的 status。还没有视图时是 None'
        视图=快照.get('view') if isinstance(快照,dict) else None
        if isinstance(视图,dict):
            return 视图.get('status')
        return None

class 桌面上手引导控制器:
    '宿主设置上的可恢复进度。完成时先写偏好，再写 done'
    def __init__(自身,上下文:上下文,进度:object,聊天:object,设开发者工具:可调用,读账号:可调用,订账号:可调用,读密钥:可调用):
        '订上进度、聊天与账号，马上推导一次'
        自身.上下文=上下文
        自身.进度=进度
        自身.聊天=聊天
        自身.设开发者工具=设开发者工具
        自身.读账号=读账号
        自身.读密钥=读密钥
        自身.快照={
            'status':'loading',
            'visible':False,
            'progress':上手引导进度工具.新进度(),
            'error':None,
            'creditFunded':False,
        }
        自身.保存中=False
        自身.完成中=False
        自身.草稿=None
        自身.已拆除=False
        自身.凭据代=0
        自身.有密钥=None
        自身.正在查密钥=False
        自身.错误=None
        自身.失败写入=None
        自身.已有额度=None
        def 推导(_值:object=None):
            '任一来源变化都重新推导'
            自身.推导()
        自身.拆除器=[
            上下文.configForms.订变化(推导),
            订账号(推导),
        ]
        自身.推导()

    def 读快照(自身)->dict:
        '当前引导快照。渲染器按 uSES 协议读'
        return 自身.快照

    def 订(自身,回调:可调用)->可调用:
        '快照变了就通知'
        def 变化(*_忽略:object):
            '广播不带载荷，转成无参回调'
            回调()
        return 自身.上下文.监听(引导变了,变化)

    def 发布(自身,下一:dict):
        '整份换掉快照并广播'
        自身.快照=下一
        自身.上下文.广播(引导变了)

    def 作废凭据(自身):
        '提供方或凭据变了就重新查。上次按密钥完成的失败写也丢掉'
        自身.凭据代+=1
        自身.正在查密钥=False
        自身.有密钥=None
        if isinstance(自身.失败写入,dict) and 自身.失败写入['next'].get('completion')=='api-key':
            自身.错误=None
            自身.失败写入=None
        自身.推导()

    def 更新(自身,变更:dict)->bool:
        '先把选择记进草稿，再写到宿主。调用方在同一条线程上等它写完'
        快照=自身.读账号()
        if 自身.完成中 or (自身.保存中 and 自身.草稿 is None) or 自身.已拆除 or 上手引导状态工具.视图状态(快照)!='credential-stored':
            return False
        当前=自身.草稿 if 自身.草稿 is not None else 自身.读进度()
        if 当前 is None or 当前.get('step')=='done':
            return False
        下一=dict(当前)
        下一.update(变更)
        自身.草稿=下一
        自身.错误=None
        自身.推导()
        if 自身.已拆除 or 上手引导状态工具.视图状态(自身.读账号())!='credential-stored':
            if 自身.草稿 is 下一:
                自身.草稿=None
            自身.推导()
            return False
        落定=自身.保存(下一,False)
        if 自身.草稿 is 下一:
            自身.草稿=None
        自身.推导()
        return 落定

    def 完成(自身,原因:str)->bool:
        '写上选择的显示和开发者工具，再标完这一次安装'
        if 自身.完成中 or 自身.已拆除 or 上手引导状态工具.视图状态(自身.读账号())!='credential-stored':
            return False
        自身.完成中=True
        自身.推导()
        try:
            return 自身.收尾完成(原因)
        finally:
            自身.完成中=False
            自身.推导()

    def 收尾完成(自身,原因:str)->bool:
        '办公完成用紧凑过程。跳过用标准过程。开发必须已经选了过程'
        if 自身.保存中 or 自身.已拆除 or 上手引导状态工具.视图状态(自身.读账号())!='credential-stored':
            return False
        当前=自身.读进度()
        if 当前 is None or 当前.get('step') in ('done','welcome'):
            return False
        办公=原因=='completed' and 当前.get('purpose')=='office'
        开发=原因=='completed' and not 办公
        if 开发 and 当前.get('process') is None:
            return False
        下一=dict(当前)
        下一['step']='done'
        下一['completion']=原因
        if 办公:
            下一['process']='compact'
        elif 原因=='skipped':
            下一['process']='standard'
        下一['usage']='detailed' if 开发 else 'compact'
        下一['developerTools']=开发
        return 自身.保存(下一,True)

    def 重试(自身)->bool:
        '重试上一次没写上的选择'
        if 自身.保存中 or 自身.完成中 or 自身.草稿 is not None or 自身.已拆除 or 上手引导状态工具.视图状态(自身.读账号())!='credential-stored':
            return False
        待写=自身.失败写入
        if 待写 is None:
            return False
        return 自身.保存(待写['next'],待写['applyPreferences'])

    def 拆除(自身):
        '卸下订阅。迟到的密钥读取不能再写进度'
        自身.已拆除=True
        自身.凭据代+=1
        for 拆 in 自身.拆除器:
            拆()

    def 读进度(自身)->dict|None:
        '把宿主还没存过的选择补成 null'
        值=自身.进度.读描述().get('value')
        if 值 is None:
            return None
        进度=dict(值)
        if 'purpose' not in 进度 or 进度['purpose'] is None:
            进度['purpose']=None
        if 'process' not in 进度 or 进度['process'] is None:
            进度['process']=None
        if 'completion' not in 进度 or 进度['completion'] is None:
            进度['completion']=None
        return 进度

    def 保存(自身,下一:dict,应用偏好:bool)->bool:
        '先写聊天偏好和开发者工具，再写引导进度。失败记下来供重试'
        账号状态=上手引导状态工具.视图状态(自身.读账号())
        自身.保存中=True
        自身.错误=None
        自身.推导()
        def 失败()->bool:
            '设置拒绝或传输失败都记成 settings'
            自身.错误='settings'
            自身.失败写入={'next':下一,'applyPreferences':应用偏好}
            自身.保存中=False
            自身.推导()
            return False
        def 成功()->bool:
            '写上了就清掉失败记录'
            自身.失败写入=None
            自身.保存中=False
            自身.推导()
            return True
        def 停下()->bool:
            '写的过程中登录状态变了就停，不算失败'
            自身.保存中=False
            自身.推导()
            return False
        def 账号已变()->bool:
            '和开始写的时候不是同一种登录状态'
            return 自身.已拆除 or 上手引导状态工具.视图状态(自身.读账号())!=账号状态
        try:
            if 应用偏好:
                if 账号已变():
                    return 停下()
                模式=下一['process']
                try:
                    接受=自身.聊天.按路径改写([
                        {'op':'set','path':['transcriptView'],'value':模式},
                        {'op':'set','path':['performanceUsage'],'value':下一['usage']},
                    ])
                except Exception:
                    return 失败()
                if 账号已变():
                    return 停下()
                #读回的视图和用量必须和刚写的一致，否则整次算失败
                已存=自身.聊天.读描述().get('value')
                if not 接受 or not isinstance(已存,dict) or 已存.get('transcriptView')!=模式 or 已存.get('performanceUsage')!=下一['usage']:
                    return 失败()
                try:
                    自身.设开发者工具(下一['developerTools'])
                except Exception:
                    return 失败()
            if 账号已变():
                return 停下()
            操作=[]
            for 字段,值 in 下一.items():
                操作.append({'op':'set','path':[字段],'value':值})
            try:
                接受=自身.进度.按路径改写(操作)
            except Exception:
                return 失败()
            已存进度=自身.读进度()
            相符=接受 and 已存进度 is not None
            if 相符:
                for 字段,值 in 下一.items():
                    if 已存进度.get(字段)!=值:
                        相符=False
                        break
            if 相符:
                return 成功()
            return 失败()
        except Exception:
            return 失败()

    def 推导(自身):
        '从宿主进度、账号和草稿算出覆盖层要显示的状态'
        if 自身.已拆除:
            return
        宿主=自身.进度.读描述()
        快照=自身.读账号()
        已登录=上手引导状态工具.视图状态(快照)=='credential-stored'
        进度=自身.草稿 if 自身.草稿 is not None else 自身.读进度()
        if 进度 is None:
            进度=上手引导进度工具.新进度()
        if not 已登录:
            自身.已有额度=None
        elif 自身.已有额度 is None and 宿主.get('status')=='ready' and 进度.get('step')=='credit':
            细节=快照.get('details') if isinstance(快照,dict) else None
            余额=细节.get('balance') if isinstance(细节,dict) else None
            自身.已有额度=上手引导余额工具.有上手引导额度(余额)
        if 已登录 and isinstance(自身.失败写入,dict) and 自身.失败写入['next'].get('completion')=='api-key':
            自身.失败写入=None
            自身.错误=None
        已完成=进度.get('step')=='done'
        不可用=宿主.get('status')=='unavailable' or (宿主.get('status')=='ready' and not 宿主.get('writable'))
        账号失败=快照.get('view') is None and 快照.get('failed')
        先前=自身.快照
        进度对象=先前['progress'] if 先前['progress']==进度 else 进度
        if 自身.完成中 or (自身.保存中 and 自身.草稿 is None):
            状态名='saving'
        elif 不可用 or 账号失败 or 自身.错误 is not None:
            状态名='error'
        elif 宿主.get('status')=='loading' or 快照.get('view') is None:
            状态名='loading'
        else:
            状态名='ready'
        下一={
            'progress':进度对象,
            'creditFunded':bool(自身.已有额度),
            'visible':not 已完成 and 已登录 and not 不可用,
            'status':状态名,
            'error':'settings' if 不可用 else 自身.错误,
        }
        if 先前!=下一:
            自身.发布(下一)
        #已登出且聊天设置就绪时，查到密钥就把引导收成 api-key 完成
        if 已完成 or 自身.保存中 or 自身.完成中 or 自身.草稿 is not None or 不可用 or 宿主.get('status')!='ready' or 自身.聊天.读描述().get('status')!='ready' or 上手引导状态工具.视图状态(快照)!='signed-out':
            return
        if 自身.有密钥 and 自身.错误 is None:
            密钥完成=dict(进度)
            密钥完成['step']='done'
            密钥完成['process']='standard'
            密钥完成['usage']='detailed'
            密钥完成['developerTools']=True
            密钥完成['completion']='api-key'
            自身.保存(密钥完成,True)
        elif 自身.有密钥 is None and not 自身.正在查密钥:
            自身.正在查密钥=True
            代=自身.凭据代
            try:
                查询=自身.读密钥()
            except Exception:
                if 自身.已拆除 or 代!=自身.凭据代:
                    return
                自身.正在查密钥=False
                自身.有密钥=False
                return
            if 自身.已拆除 or 代!=自身.凭据代:
                return
            if isinstance(查询,dict) and 'ok' in 查询:
                if not 查询['ok']:
                    自身.正在查密钥=False
                    自身.有密钥=False
                    return
                有=查询.get('value')
            else:
                有=查询
            自身.有密钥=bool(有)
            自身.正在查密钥=False
            自身.推导()
