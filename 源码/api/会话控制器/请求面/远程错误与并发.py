'会话控制器远程错误构造与创建失败映射'
from __future__ import annotations
lazy from ..异常 import 远程错误,错误文案工具,子智能体会话所有权,当前工作目录冲突,预设冲突

__all__=['远程错误工具']

class 远程错误工具:
    '会话控制器共用的 Remote 失败构造与映射'

    @staticmethod
    def 子智能体所有权错误(会话标识:str)->远程错误:
        '构建子智能体路由占用普通会话的失败'
        return 远程错误('session/agent-busy',f'会话 "{会话标识}" 由子智能体路由持有',{'reason':'对此子会话请使用子智能体投递'})

    @staticmethod
    def 拒绝创建(会话标识:str,错误:object):
        '把创建错误映射为 Remote 失败并抛出'
        if isinstance(错误,远程错误):
            raise 错误#原样
        if isinstance(错误,预设冲突):
            详情={'sessionId':错误.sessionId,'requestedPreset':错误.requestedPreset}
            if 错误.existingPreset is not None:
                详情['existingPreset']=错误.existingPreset
            raise 远程错误('agent-preset/conflict',str(错误),详情)
        if isinstance(错误,当前工作目录冲突):
            详情={'sessionId':错误.sessionId,'requestedCwd':错误.requestedCwd}
            if 错误.existingCwd is not None:
                详情['existingCwd']=错误.existingCwd
            raise 远程错误('session/conflict',str(错误),详情)
        if isinstance(错误,子智能体会话所有权):
            raise 远程错误工具.子智能体所有权错误(错误.sessionId)
        raise 远程错误('gateway/internal',f'创建会话 "{会话标识}" 失败：{错误文案工具.失败说明(错误)}',{})
