'各强制家族共用的升级：严格更宽阶梯、参数配对、面向模型的拒绝句，以及执行前的批准'

from .异常 import 沙箱升级参数非法,沙箱升级不可用,沙箱升级被拒绝,沙箱升级已取消

更宽模式={
    'read-only':('workspace-write','danger-full-access'),
    'workspace-write':('danger-full-access',),
}
升级目标=('workspace-write','danger-full-access')
升级结果=('allowed-once','rejected','cancelled','unavailable')

def 校验升级参数(沙箱权限,理由):
    'sandbox_permissions 与 justification 必须成对，理由必须是非空句子'
    if 沙箱权限 is not None and 理由 is None:
        raise 沙箱升级参数非法('升级非法：sandbox_permissions 需要给出理由')
    if 理由 is not None and 沙箱权限 is None:
        raise 沙箱升级参数非法('升级非法：理由只能与 sandbox_permissions 一起出现')
    if 理由 is not None and len(理由.strip())==0:
        raise 沙箱升级参数非法('理由非法：需要一句非空的话')

def 沙箱拒绝标记(模式):
    '面向模型的拒绝句。bash 与文件系统报的是同一句'
    return f'[sandbox: file access denied under {模式} mode]'

def 升级提示标记(主语):
    '拒绝时附上的同回合升级提示。主语是 command 或 operation'
    return f'[sandbox: 可以升级 —— 用 sandbox_permissions（够用的最窄更宽模式）+ justification 把这一次完全相同的 {主语} 重试一次；审批提示会询问用户]'

def 升级展示理由(模式,理由):
    '审批界面按语言展示。审计 reason 仍是英文原文，理由原文嵌进每一句'
    return {
        'en':f'Allow this operation with {模式} permissions: {理由}',
        'zh':f'允许本次操作使用 {模式} 权限：{理由}',
        'ja':f'{模式} 権限でこの操作を許可します：{理由}',
        'es':f'Permitir esta operación con permisos {模式}: {理由}',
        'fr':f'Autoriser cette opération avec les permissions {模式} : {理由}',
        'de':f'Diesen Vorgang mit {模式}-Berechtigungen zulassen: {理由}',
        'ru':f'Разрешить эту операцию с правами {模式}: {理由}',
        'pt':f'Permitir esta operação com permissões {模式}: {理由}',
    }

def 批准升级(请求,审批):
    '执行前解析权限。同模式直接返回，严格更宽才问这一次'
    模式=请求['requestedMode']
    生效模式=请求['effectiveMode']
    理由=请求['justification']
    主语=请求['subject']
    if 模式==生效模式:
        return 生效模式
    #不是严格更宽，或没有审批通道，则拒绝
    可升=更宽模式[生效模式] if 生效模式 in 更宽模式 else ()
    if 模式 not in 可升:
        raise 沙箱升级参数非法(f'沙箱升级到 "{模式}" 并不严格宽于本次调用当前的 "{生效模式}" 模式')
    if 'approver' not in 审批 or 审批['approver'] is None:
        raise 沙箱升级不可用(f'沙箱升级到 "{模式}" 需要批准，但没有组合审批服务')
    if 'agent' not in 审批 or 审批['agent'] is None:
        raise 沙箱升级不可用(f'沙箱升级到 "{模式}" 需要批准，但这次调用没有可路由的智能体')
    #问这一次。允许才换模式，其余结果抛给调用方
    请求体={
        'agent':审批['agent'],
        'toolName':审批['toolName'],
        'callId':审批['callId'],
        'reason':f'escalate sandbox to {模式}: {理由}',
        'displayReason':升级展示理由(模式,理由),
    }
    结果=审批['approver'].请求(请求体)
    if 结果=='allowed-once':
        return 模式
    if 结果=='rejected':
        raise 沙箱升级被拒绝(f'用户拒绝把这个 {主语} 升级到 "{模式}"；它保持拒绝，请停下来说明，不要绕过')
    if 结果=='cancelled':
        raise 沙箱升级已取消(f'升级到 "{模式}" 的批准已取消')
    if 结果=='unavailable':
        raise 沙箱升级不可用(f'沙箱升级到 "{模式}" 需要批准，但没有可用的审批通道')
    raise ValueError('权限升级结果种类不认识：'+repr(结果))
