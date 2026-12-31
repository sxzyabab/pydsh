'API 会话智能体激活与模型选择策略'
from __future__ import annotations
lazy import os
lazy from collections.abc import Callable as 可调用
lazy from threading import Event as 同步事件,Lock as 互斥锁
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....内核.智能体 import 模型选择工具,模型选择持有,模型选择 as 内核模型选择
lazy from ....会话检索.会话查询 import 会话不存在
lazy from ..异常 import 错误文案工具,远程错误,会话未找到,子智能体会话所有权,当前工作目录冲突,预设冲突
lazy from ..请求面.远程错误与并发 import 远程错误工具
lazy from .模型选择投影 import 模型选择,模型选择状态
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.智能体_默认模型 import 智能体默认模型配置
    from ....内核.会话 import 会话
    from ....会话检索.会话查询 import 会话观测

__all__=[
    '会话未找到','子智能体会话所有权','当前工作目录冲突','预设冲突',
    '会话智能体控制器',
]

class 在途解析:
    '同一会话并发解析共享的一次创建或恢复结果'
    def __init__(自身):
        '建立未完成的等待位置'
        自身._完成=同步事件()
        自身._结果=None
        自身._错误=None

    def 记录结果(自身,结果:object):
        '记下成功结果'
        自身._结果=结果

    def 记录错误(自身,错误:object):
        '记下失败原因'
        自身._错误=错误

    def 收尾(自身):
        '唤醒所有等待方'
        自身._完成.set()

    def 等待(自身)->tuple:
        '等到本次解析结束，交回结果与错误'
        自身._完成.wait()
        return 自身._结果,自身._错误

class 模型选择门面:
    '网关侧读写同一份可变选择：无选择时回落默认，命中即消费 pending'
    def __init__(自身,持有:模型选择持有,默认:智能体默认模型配置):
        '记下内核选择持有与默认模型服务'
        自身._持有=持有
        自身._默认=默认

    @property
    def 当前选择(自身)->模型选择:
        '读当前选择；内核持有为空时回落默认'
        if 自身._持有.当前 is not None:
            当前=自身._持有.当前
            return 模型选择(当前.提供方,当前.模型,当前.推理力度)
        默认=自身._默认.当前选择()
        return 模型选择(默认.提供方,默认.模型,默认.推理力度)

    @当前选择.setter
    def 当前选择(自身,值:模型选择):
        '写当前选择'
        自身._持有.设(内核模型选择(值.提供方,值.模型,值.推理力度))

    def 消费选择(自身,选择:模型选择)->bool:
        '请求头与当前选择匹配时清空 pending'
        当前=自身._持有.当前
        if 当前 is None:
            return False
        if 当前.提供方!=选择.提供方 or 当前.模型!=选择.模型 or 当前.推理力度!=选择.推理力度:
            return False
        自身._持有.设(None)
        return True

class 会话智能体控制器:
    '拥有创建、恢复与会话本地模型选择'

    def __init__(自身,上下文:上下文):
        '登记恢复、创建与选择去重表'
        自身._上下文=上下文
        自身._恢复锁=互斥锁()
        自身._恢复中={}
        自身._创建锁=互斥锁()
        自身._创建中={}
        自身._选择表={}#按id索引
        自身._图像锁表总锁=互斥锁()
        自身._图像准入锁表={}

    @staticmethod
    def 有子智能体所有者(上下文:上下文,头:dict|None,智能体:object)->bool:
        '普通会话路由是否应让给子智能体。头为会话头 dict'
        if 头 is None:
            return False
        if 'origin' in 头 and 头['origin']=='subagent':
            return True
        父标识=头['parentSession'] if 'parentSession' in 头 else None
        if 父标识 is None or 智能体 is None:
            return False
        父=上下文.agents.获取(父标识)
        if 父 is None:
            return False
        return 上下文.agents.是否被拥有(智能体.id,父)

    @staticmethod
    def 检视会话(上下文:上下文,会话标识:str,信号:object=None)->dict:
        '不修复、不恢复、不发布地检视冷会话'
        选项={'projectionMode':'none'}#不投影
        try:
            观测=上下文.sessionQuery.observeSession(会话标识,选项)
            try:
                头=观测.会话头
                if 'cwd' not in 头 or 头['cwd'] is None:
                    raise 会话未找到(f'找不到会话 "{会话标识}"')
                事件列表=观测.事件 if 观测.事件 is not None else []
                继承=观测.继承事件数
                return {'meta':头,'inheritedEventCount':继承,'events':list(事件列表)}
            finally:
                观测.关闭()
        except 会话未找到:
            raise#原样
        except 会话不存在:
            raise 会话未找到(f'找不到会话 "{会话标识}"')

    def 解析智能体(自身,会话标识:str)->dict:
        '解析或恢复普通会话'
        #活的直接返回。附着的子智能体不恢复
        活=自身._活智能体(会话标识)
        if 活 is not None:
            return 活
        附着=自身._上下文.sessions.获取(会话标识)
        if 附着 is not None and 会话智能体控制器.有子智能体所有者(自身._上下文,附着.header,None):
            return {'error':远程错误工具.子智能体所有权错误(会话标识)}
        #同一会话只跑一路恢复，其余等这一路
        with 自身._恢复锁:
            if 会话标识 in 自身._恢复中:
                条目=自身._恢复中[会话标识]
                主人=False
            else:
                条目=在途解析()
                自身._恢复中[会话标识]=条目
                主人=True
        if 主人:
            try:
                条目.记录结果(自身._恢复(会话标识))
            except BaseException as 错误:
                条目.记录错误(错误)
            finally:
                条目.收尾()
                with 自身._恢复锁:
                    if 自身._恢复中.get(会话标识) is 条目:#仍是本条目
                        自身._恢复中.pop(会话标识,None)
        结果,错误=条目.等待()
        #失败映射 not-found、所有权、写者占用。竞态里又活了则返回活的
        if 错误 is not None:
            if isinstance(错误,会话未找到):
                return {'error':远程错误('session/not-found',str(错误),{'sessionId':会话标识})}
            if isinstance(错误,子智能体会话所有权):
                return {'error':远程错误工具.子智能体所有权错误(错误.sessionId)}
            竞态=自身._活智能体(会话标识)
            if 竞态 is not None:
                return 竞态
            竞态会话=自身._上下文.sessions.获取(会话标识)
            if 竞态会话 is not None and 会话智能体控制器.有子智能体所有者(自身._上下文,竞态会话.header,None):
                return {'error':远程错误工具.子智能体所有权错误(会话标识)}
            if getattr(错误,'name',None)=='SessionAlreadyOwnedError':#按name识别写者占用
                return {'error':远程错误('session/writer-held',错误文案工具.失败说明(错误),{'sessionId':会话标识})}
            return {'error':远程错误('gateway/internal',f'恢复会话 "{会话标识}" 失败：{错误文案工具.失败说明(错误)}',{})}
        发布=自身._活智能体(会话标识)
        if 发布 is not None:
            return 发布
        return {'agent':结果}

    def 解析观测智能体(自身,观测:会话观测)->dict:
        '从已保留观测解析智能体。观测有 header'
        return 自身.解析智能体(观测.会话头['id'])

    def 确保会话(自身,会话标识:str,工作目录:str,检查持久身份:bool,预设标识:object=None)->object:
        '解析请求的身份，必要时创建或恢复一次'
        #同一会话只跑一路创建，其余等这一路
        with 自身._创建锁:
            if 会话标识 in 自身._创建中:
                条目=自身._创建中[会话标识]
                主人=False
            else:
                条目=在途解析()
                自身._创建中[会话标识]=条目
                主人=True
        if 主人:
            try:
                条目.记录结果(自身._创建或采用(会话标识,工作目录,检查持久身份,预设标识))
            except BaseException as 错误:
                条目.记录错误(错误)
            finally:
                条目.收尾()
                with 自身._创建锁:
                    if 自身._创建中.get(会话标识) is 条目:#仍是本条目
                        自身._创建中.pop(会话标识,None)
        结果,错误=条目.等待()
        if 错误 is not None:
            raise 错误
        #子智能体、预设漂移、cwd 不一致都拒绝
        智能体=结果
        if 会话智能体控制器.有子智能体所有者(自身._上下文,智能体.session.header,智能体):
            raise 子智能体会话所有权(会话标识)
        if 预设标识 is not None:
            自身._断言预设未变(会话标识,预设标识,自身.会话预设(智能体.session))
        头=智能体.session.header
        if 头['cwd']!=工作目录:
            raise 当前工作目录冲突(会话标识,工作目录,头['cwd'])
        return 智能体

    def 会话预设(自身,会话:会话)->object:
        '从投影读当前预设'
        return 自身._上下文.sessionProjections.状态(会话,'agentPreset')

    def 消费选择(自身,智能体:object,选择:模型选择)->bool:
        '匹配请求头时消费 pending 选择'
        键=id(智能体)
        if 键 not in 自身._选择表:
            return False
        return 自身._选择表[键].消费选择(选择)

    def _活智能体(自身,会话标识:str)->dict|None:
        '若已附着则返回智能体或所有权错误'
        智能体=自身._上下文.agents.获取(会话标识)
        if 智能体 is None:
            return None
        if 会话智能体控制器.有子智能体所有者(自身._上下文,智能体.session.header,智能体):
            return {'error':远程错误工具.子智能体所有权错误(会话标识)}
        return {'agent':智能体}

    def _恢复(自身,会话标识:str,观测:会话观测|None=None)->object:
        '从冷或观测恢复'
        if 观测 is not None:
            return 自身._从观测恢复(会话标识,观测)
        观测=自身._上下文.sessionQuery.observeSession(会话标识)
        try:
            return 自身._从观测恢复(会话标识,观测)
        finally:
            观测.关闭()

    def _从观测恢复(自身,会话标识:str,观测:会话观测)->object:
        '用观测恢复智能体'
        头=观测.会话头
        if 头['id']!=会话标识 or 'cwd' not in 头 or 头['cwd'] is None:
            raise 会话未找到(f'找不到会话 "{会话标识}"')
        if 会话智能体控制器.有子智能体所有者(自身._上下文,头,None):
            raise 子智能体会话所有权(会话标识)
        组合=自身.组合智能体(自身._观测预设(观测))
        句柄=自身._上下文.agents.恢复({
            'resumeSessionId':会话标识,
            'agentOptions':自身._智能体选项(),
            'setup':组合['setup'],
        })
        return 句柄.智能体

    def _创建或采用(自身,会话标识:str,工作目录:str,检查持久身份:bool,预设标识:object)->object:
        '创建新会话或采用持久身份'
        #已活直接用。冷身份先对 cwd 和预设，再恢复
        附着=自身._上下文.sessions.获取(会话标识)
        活=自身._上下文.agents.获取(会话标识)
        if 附着 is not None and 会话智能体控制器.有子智能体所有者(自身._上下文,附着.header,活):
            raise 子智能体会话所有权(会话标识)
        if 活 is not None:
            return 活
        if 检查持久身份:
            try:
                观测=自身._上下文.sessionQuery.observeSession(会话标识)
                try:
                    头=观测.会话头
                    if 会话智能体控制器.有子智能体所有者(自身._上下文,头,None):
                        raise 子智能体会话所有权(会话标识)
                    if 头['cwd']!=工作目录:
                        raise 当前工作目录冲突(会话标识,工作目录,头['cwd'])
                    存储预设=自身._观测预设(观测)
                    自身._断言预设未变(会话标识,预设标识,存储预设)
                    组合=自身.组合智能体(存储预设)
                    return 自身._上下文.agents.恢复({
                        'resumeSessionId':会话标识,'agentOptions':自身._智能体选项(),'setup':组合['setup'],
                    }).智能体
                finally:
                    观测.关闭()
            except (当前工作目录冲突,预设冲突,子智能体会话所有权):
                raise#原样
            except 会话不存在:
                pass#没有冷身份就继续创建新会话
        #没有冷身份就建目录并创建
        os.makedirs(工作目录,exist_ok=True)
        组合=自身.组合智能体(预设标识)
        元={'cwd':工作目录}
        if 'agentPreset' in 组合 and 组合['agentPreset'] is not None:
            元['agentPreset']=组合['agentPreset']
        return 自身._上下文.agents.创建({
            'sessionId':会话标识,'agentOptions':自身._智能体选项(),'meta':元,'setup':组合['setup'],
        }).智能体

    def 组合智能体(自身,预设标识:object)->dict:
        '解析预设并返回 setup'
        预设服务=自身._上下文.获取服务('agentPresets')
        if 预设服务 is None or 预设标识 is None:
            def 仅选择(_智能体上下文:上下文,智能体:object):
                '只安装选择；第二参为工厂传入的智能体'
                自身._安装选择(智能体)
            return {'setup':仅选择}
        解析标识=预设服务.解析(预设标识).标识
        def 设置(智能体上下文:上下文,智能体:object):
            '安装选择并挂载预设'
            自身._安装选择(智能体)
            预设服务.挂载(智能体上下文,解析标识)
        return {'agentPreset':解析标识,'setup':设置}

    def _智能体选项(自身)->dict:
        '当前默认模型选择'
        选择=自身._上下文.agentDefaultModel.当前选择()
        return {'provider':选择.提供方,'model':选择.模型}

    def _安装选择(自身,智能体:object):
        '在智能体上安装 selection'
        自身.选择用于(智能体)

    def 选择用于(自身,智能体:object)->模型选择门面:
        '安装或返回会话本地模型选择引用'
        键=id(智能体)
        if 键 in 自身._选择表:
            return 自身._选择表[键]
        状态=自身._上下文.sessionProjections.状态(智能体.session,'modelSelection')
        if 状态 is None:
            raise 远程错误('gateway/internal','api-session: 必需的 modelSelection 投影未注册',{})
        投影状态=模型选择状态.解析(状态)
        待定=投影状态.待定
        持有=模型选择持有(
            None if 待定 is None else 内核模型选择(待定.提供方,待定.模型,待定.推理力度),
        )
        默认=自身._上下文.agentDefaultModel
        选择=模型选择门面(持有,默认)
        自身._选择表[键]=选择
        模型选择工具.安装模型选择(智能体.ctx,持有)
        return 选择

    def 选择下次请求(自身,智能体:object,选择:模型选择):
        '提交并缓存下一次提示组装的已验证选择'
        智能体.session.追加('model/selection',选择.转字典())
        自身.选择用于(智能体).当前选择=选择

    def 串行图像准入(自身,智能体:object,操作:可调用)->object:
        '串行化同一智能体的图片准入与模型选择。操作为无参可调用，返回其结果'
        键=id(智能体)
        with 自身._图像锁表总锁:
            if 键 not in 自身._图像准入锁表:
                自身._图像准入锁表[键]=互斥锁()
            锁=自身._图像准入锁表[键]
        with 锁:
            return 操作()

    def _观测预设(自身,观测:会话观测)->object:
        '从全投影观测读 agentPreset'
        if 观测.投影 is None:
            raise 远程错误('gateway/internal','api-session: Agent activation requires a projected Session observation',{})
        值表=观测.投影['values']
        if 'agentPreset' not in 值表:#这场没有预设投影
            return None
        return 值表['agentPreset']

    def _断言预设未变(自身,会话标识:str,请求:object,已有:object):
        '显式创建时预设不得漂移'
        if 请求 is None or 请求==已有:
            return
        raise 预设冲突(会话标识,请求,已有)
