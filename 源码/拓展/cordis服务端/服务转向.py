'把运行结局、渲染失败与门面拒绝转向所属会话，并注入用户上下文'
from ...模型后端.llm import 创建用户消息
from ...基础设施.通用工具 import 紧凑json编码
from .异常 import 运行被拒绝
from .服务常量 import 格式化错误详情

__all__=['转向面']

class 转向面:
    '结局转向与用户上下文注入'

    def _宣布已结算(自身,请求标识,决议,覆盖=None):
        '广播请求已离开可作答状态'
        from .异常 import 解析决议
        决议=解析决议(决议)
        if 覆盖 is not None:
            结局=覆盖
        elif 决议['ok']:
            结局='approved'
        elif isinstance(getattr(决议,'失败',None),运行被拒绝):
            结局='rejected'
        else:
            结局='failed'
        自身.ctx.广播('cordis/request-run-resolved',{'requestId':请求标识,'outcome':结局})

    def _转向运行结局(自身,待决,结算结果):
        '把运行结局转向所属会话'
        智能体表=自身._根上下文.获取服务('agents',False)
        if 智能体表 is None:
            自身._根上下文.日志.警告('缺 agents，运行结局转向未注册')
            return
        智能体=智能体表.获取(待决['agentId'])
        if 智能体 is None:
            return
        #成功、用户拒绝、其它失败各写一段说明
        插件=自身._注册表.获取(待决['pluginId'])
        身份=f"{待决['pluginId']}/{待决['packageId']} ({待决['pluginRunId']})"
        if 结算结果['ok']:
            当前=结算结果['currentPackageId'] if 'currentPackageId' in 结算结果 else 待决['packageId']
            文本=(
                f"Cordis {待决['mode']} {身份} 已成功完成。"
                f'currentPackageId 是 {当前}。请继续使用正在运行的插件。'
            )
        elif isinstance(getattr(结算结果,'失败',None),运行被拒绝):
            文本=(
                f"用户拒绝了 Cordis {待决['mode']} {身份}。"
                '除非用户要求，不要再次请求同一激活。'
            )
        else:
            运行器状态='awaiting-approval' if 待决['requiresApproval'] else 'starting'
            当前=插件['currentPackageId'] if 插件 is not None and 'currentPackageId' in 插件 else 'none'
            下一=插件['nextPackageId'] if 插件 is not None and 'nextPackageId' in 插件 else 待决['packageId']
            文本=(
                f"Cordis {待决['mode']} {身份} 在运行器返回 {运行器状态} 之后失败："
                f"{结算结果['reason']}\n{格式化错误详情(结算结果)}\n"
                f'currentPackageId: {当前}\n'
                f'nextPackageId: {下一}\n'
                '请把失败告知用户；定义可通过 Cordis 面板管理。'
            )
        智能体.转向(创建用户消息({
            'content':[{'type':'text','text':文本}],
            'source':{'kind':'cordis-host-runner'},
        }))

    def _转向渲染失败(自身,智能体,插件,定义,运行标识,失败):
        '把客户端渲染失败转向所属会话'
        智能体.转向(创建用户消息({
            'content':[{
                'type':'text',
                'text':(
                    f"Cordis 客户端 UI {插件['pluginId']}/{定义['packageId']} ({运行标识}) "
                    f"在激活后渲染槽 \"{失败['slot']}\" 时失败。\n"
                    f'{格式化错误详情(失败)}\n'
                    f"entryAbdicated: {失败['abdicated']}\n"
                    '请把客户端渲染失败告知用户；定义可通过 Cordis 面板停止。'
                ),
            }],
            'source':{'kind':'cordis-host-runner'},
        }))

    def _转向宿主处理失败(自身,插件,运行,方法,失败):
        '把宿主 handler 失败转向所属会话'
        键='Host\u0000handler\u0000'+方法+'\u0000'+失败['message']
        if not 自身._认领运行时失败(插件,运行,键):
            return
        智能体表=自身._根上下文.获取服务('agents',False)
        if 智能体表 is None:
            自身._根上下文.日志.警告('缺 agents，宿主失败转向未注册')
            return
        智能体=智能体表.获取(插件['sessionId'])
        if 智能体 is None:
            return
        方法文=紧凑json编码(方法)
        智能体.转向(创建用户消息({
            'content':[{
                'type':'text',
                'text':(
                    f"Cordis 宿主处理函数 {插件['pluginId']}/{运行['packageId']} ({运行['pluginRunId']}) "
                    f'在客户端调用 host.call({方法文}) 时失败。\n'
                    f'{格式化错误详情(失败)}\n'
                    '插件仍在运行。请把宿主处理失败告知用户。若处理函数需要某服务，'
                    '请在返回的插件 inject 列表里声明，或用 ctx.获取服务(name) 读取并处理缺席。'
                ),
            }],
            'source':{'kind':'cordis-host-runner'},
        }))

    def _转向门面失败(自身,插件,运行,平面,失败):
        '把激活后门面拒绝转向所属会话'
        键=平面+'\u0000guard\u0000'+失败['message']
        if not 自身._认领运行时失败(插件,运行,键):
            return
        智能体表=自身._根上下文.获取服务('agents',False)
        if 智能体表 is None:
            自身._根上下文.日志.警告('缺 agents，门面失败转向未注册')
            return
        智能体=智能体表.获取(插件['sessionId'])
        if 智能体 is None:
            return
        智能体.转向(创建用户消息({
            'content':[{
                'type':'text',
                'text':(
                    f"Cordis {平面} 门面在激活后拒绝了 {插件['pluginId']}/{运行['packageId']} "
                    f"({运行['pluginRunId']}) 的运行时代码。\n{格式化错误详情(失败)}\n"
                    '插件仍在运行。请把门面拒绝告知用户；可通过 Cordis 面板停止。'
                ),
            }],
            'source':{'kind':'cordis-host-runner'},
        }))

    def _认领运行时失败(自身,插件,运行,键):
        '同一激活同一失败只转向一次'
        尝试=插件['latestRun'] if 'latestRun' in 插件 else None
        if (
            'run' not in 插件 or 插件['run'] is not 运行
            or 尝试 is None
            or 尝试['pluginRunId']!=运行['pluginRunId']
            or (尝试['status']!='running' and 尝试['status']!='waiting')
        ):
            return False
        if 键 in 运行['reportedRuntimeErrors']:
            return False
        运行['reportedRuntimeErrors'].add(键)
        return True

    def _注入用户运行结局(自身,智能体,插件标识,结算结果):
        '把面板运行结局注入下一步'
        插件=自身._属下(智能体,插件标识)
        if 结算结果['ok']:
            文本=(
                f"用户手动运行了 Cordis 插件 {插件标识}，包 {结算结果['packageId']}，"
                f"激活 {结算结果['pluginRunId']}。激活成功；currentPackageId 是 {结算结果['currentPackageId']}。"
            )
        else:
            尝试=插件['latestRun'] if 插件 is not None and 'latestRun' in 插件 else None
            片段=''
            if 尝试 is not None:
                片段=f"，包 {尝试['packageId']}，激活 {尝试['pluginRunId']}"
            当前=插件['currentPackageId'] if 插件 is not None and 'currentPackageId' in 插件 else 'none'
            下一=插件['nextPackageId'] if 插件 is not None and 'nextPackageId' in 插件 else 'none'
            文本=(
                f'用户手动运行了 Cordis 插件 {插件标识}{片段}，但失败了：'
                f"{结算结果['reason']}\n{格式化错误详情(结算结果)}\n"
                f'currentPackageId: {当前}\n'
                f'nextPackageId: {下一}'
            )
        自身._注入用户上下文(智能体,文本)

    def _注入用户上下文(自身,智能体,文本):
        '确认智能体仍在注册表后注入用户消息'
        智能体表=自身._根上下文.获取服务('agents',False)
        if 智能体表 is None:
            自身._根上下文.日志.警告('缺 agents，用户上下文注入未注册')
            return
        if 智能体表.获取(智能体.id) is not 智能体:
            return
        智能体.注入(创建用户消息({
            'content':[{'type':'text','text':文本}],
            'source':{'kind':'cordis-host-runner'},
        }))
