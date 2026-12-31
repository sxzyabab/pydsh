'各强制家族共用的升级：严格更宽阶梯、参数配对、面向模型的拒绝句，以及执行前的批准'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 沙箱升级参数非法,沙箱升级不可用,沙箱升级被拒绝,沙箱升级已取消

更宽模式={
    'read-only':('workspace-write','danger-full-access'),
    'workspace-write':('danger-full-access',),
}
升级目标=('workspace-write','danger-full-access')
升级结果=('allowed-once','rejected','cancelled','unavailable')

@数据类(frozen=True)
class 升级请求:
    '一次沙箱升级要问的目标模式、当前模式、理由与主语'
    请求模式:str
    生效模式:str
    理由:str
    主语:str

@数据类(frozen=True)
class 升级审批:
    '执行前向审批服务提问所需的通道与调用身份'
    审批方:object
    智能体:object
    调用号:object
    工具名:str

class 升级工具:
    '各强制家族共用的升级：参数配对、面向模型的拒绝句，以及执行前的批准'

    @staticmethod
    def 校验升级参数(沙箱权限:str|None,理由:str|None):
        'sandbox_permissions 与 justification 必须成对，理由必须是非空句子'
        if 沙箱权限 is not None and 理由 is None:
            raise 沙箱升级参数非法('升级非法：sandbox_permissions 需要给出理由')
        if 理由 is not None and 沙箱权限 is None:
            raise 沙箱升级参数非法('升级非法：理由只能与 sandbox_permissions 一起出现')
        if 理由 is not None and len(理由.strip())==0:
            raise 沙箱升级参数非法('理由非法：需要一句非空的话')

    @staticmethod
    def 沙箱拒绝标记(模式:str)->str:
        '面向模型的拒绝句。bash 与文件系统报的是同一句'
        return f'[sandbox: file access denied under {模式} mode]'

    @staticmethod
    def 升级提示标记(主语:str)->str:
        '拒绝时附上的同回合升级提示。主语是 command 或 operation'
        return f'[sandbox: 可以升级 —— 用 sandbox_permissions（够用的最窄更宽模式）+ justification 把这一次完全相同的 {主语} 重试一次；审批提示会询问用户]'

    @staticmethod
    def 批准升级(请求:升级请求,审批:升级审批)->str:
        '执行前解析权限。同模式直接返回，严格更宽才问这一次'
        模式=请求.请求模式
        生效模式=请求.生效模式
        理由=请求.理由
        主语=请求.主语
        if 模式==生效模式:
            return 生效模式
        可升=更宽模式[生效模式] if 生效模式 in 更宽模式 else ()
        if 模式 not in 可升:
            raise 沙箱升级参数非法(f'沙箱升级到 "{模式}" 并不严格宽于本次调用当前的 "{生效模式}" 模式')
        if 审批.审批方 is None:
            raise 沙箱升级不可用(f'沙箱升级到 "{模式}" 需要批准，但没有组合审批服务')
        if 审批.智能体 is None:
            raise 沙箱升级不可用(f'沙箱升级到 "{模式}" 需要批准，但这次调用没有可路由的智能体')
        #用户审批.请求 的契约写明请求是插件事件边界上的 dict
        结果=审批.审批方.请求({
            'agent':审批.智能体,
            'toolName':审批.工具名,
            'callId':审批.调用号,
            'reason':f'escalate sandbox to {模式}: {理由}',
            'displayReason':{
                'en':f'Allow this operation with {模式} permissions: {理由}',
                'zh':f'允许本次操作使用 {模式} 权限：{理由}',
                'ja':f'{模式} 権限でこの操作を許可します：{理由}',
                'es':f'Permitir esta operación con permisos {模式}: {理由}',
                'fr':f'Autoriser cette opération avec les permissions {模式} : {理由}',
                'de':f'Diesen Vorgang mit {模式}-Berechtigungen zulassen: {理由}',
                'ru':f'Разрешить эту операцию с правами {模式}: {理由}',
                'pt':f'Permitir esta operação com permissões {模式}: {理由}',
            },
        })
        if 结果=='allowed-once':
            return 模式
        if 结果=='rejected':
            raise 沙箱升级被拒绝(f'用户拒绝把这个 {主语} 升级到 "{模式}"；它保持拒绝，请停下来说明，不要绕过')
        if 结果=='cancelled':
            raise 沙箱升级已取消(f'升级到 "{模式}" 的批准已取消')
        if 结果=='unavailable':
            raise 沙箱升级不可用(f'沙箱升级到 "{模式}" 需要批准，但没有可用的审批通道')
        raise 沙箱升级参数非法('权限升级结果种类不认识：'+repr(结果))

